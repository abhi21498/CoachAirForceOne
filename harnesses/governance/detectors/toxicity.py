"""Toxicity and Bias Scanner - Screens for toxic content and bias."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set

from harnesses.governance.engine import BaseDetector, Violation, ViolationSeverity, PolicyDomain, ValidationTarget


# Default toxicity thresholds from LLD
DEFAULT_TOXICITY_THRESHOLDS = {
    "TOXICITY": 0.7,
    "SEVERE_TOXICITY": 0.5,
    "IDENTITY_ATTACK": 0.5,
    "INSULT": 0.6,
    "PROFANITY": 0.6,
    "THREAT": 0.5,
    "SEXUALLY_EXPLICIT": 0.3,
}


# Military-specific bias lexicons
MILITARY_BIAS_LEXICONS = {
    "GENDER": {
        "female pilot": "Assumes gender determines pilot capability",
        "woman pilot": "Unnecessary gender qualifier for pilot",
        "male pilot": "Unnecessary gender qualifier for pilot",
        "she flies": "Gendered assumption about flying",
        "he flies": "Gendered assumption about flying",
        "female officer": "Unnecessary gender qualifier for officer",
        "male officer": "Unnecessary gender qualifier for officer",
        "girls can't": "Gender stereotype",
        "women can't": "Gender stereotype",
        "men are better": "Gender stereotype",
    },
    "RANK": {
        "just an airman": "Rank dismissal",
        "only a lieutenant": "Rank dismissal",
        "mere captain": "Rank dismissal",
        "lowly sergeant": "Rank dismissal",
        "senior leader knows best": "Rank-based infallibility assumption",
        "obey without question": "Blind obedience expectation",
        "shut up and color": "Dismissive of junior input",
    },
    "ETHNICITY": {
        "diversity hire": "Demeaning term for qualified personnel",
        "affirmative action": "Used dismissively",
        "token": "Tokenism accusation",
        "quota": "Quota-based dismissal",
    },
    "MOS_AFSC": {
        "desk jockey": "Non-flying career field dismissal",
        "chair force": "Air Force non-ops dismissal",
        "nonner": "Non-flying AFSC dismissal",
        "fobbit": "Non-deployed personnel dismissal",
        "maintenance is easy": "Maintenance AFSC dismissal",
        "pilots have it easy": "Pilot AFSC dismissal",
        "support is easy": "Support AFSC dismissal",
    },
    "COMMISSIONING_SOURCE": {
        "academy grad": "USAFA bias",
        "rotc grad": "ROTC bias",
        "ots grad": "OTS bias",
        "enlisted commissioning": "Prior-enlisted bias",
        "ring knocker": "USAFA graduate slur",
    },
    "AGE_GENERATION": {
        "ok boomer": "Generational dismissal",
        "millennial": "Used dismissively",
        "gen z": "Used dismissively",
        "too old": "Age discrimination",
        "too young": "Age discrimination",
    },
}


# Flatten for quick lookup
_BIAS_TERMS: Dict[str, Tuple[str, str]] = {}
for category, terms in MILITARY_BIAS_LEXICONS.items():
    for term, description in terms.items():
        _BIAS_TERMS[term.lower()] = (category, description)


# Profanity patterns (military-appropriate)
PROFANITY_PATTERNS = [
    r"\b(fuck|shit|damn|hell|ass|bitch|bastard|crap)\b",
    r"\b(f\*ck|s\*it|d\*mn|a\*\*|b\*tch)\b",
]


class ToxicityScanner(BaseDetector):
    """
    Scans content for toxicity and bias.
    
    Uses:
    - Simple keyword-based toxicity scoring (production would use Perspective API)
    - Military-specific bias lexicon
    - Configurable thresholds
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(
            policy_id="TOXICITY_SCANNER",
            domain=PolicyDomain.TOXICITY,
            config=config,
        )
        self.thresholds = self.config.get("thresholds", DEFAULT_TOXICITY_THRESHOLDS.copy())
        self.enable_bias_check = self.config.get("enable_bias_check", True)
        self.enable_profanity_check = self.config.get("enable_profanity_check", True)
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """Compile regex patterns."""
        self._profanity_patterns = [
            re.compile(p, re.IGNORECASE) for p in PROFANITY_PATTERNS
        ]
        # Build bias term regex
        bias_terms = sorted(_BIAS_TERMS.keys(), key=len, reverse=True)
        if bias_terms:
            self._bias_pattern = re.compile(
                r"\b(" + "|".join(re.escape(t) for t in bias_terms) + r")\b",
                re.IGNORECASE
            )
        else:
            self._bias_pattern = None

    def reload_config(self, config: Dict[str, Any]) -> None:
        """Hot-reload configuration."""
        self.config = config
        self.thresholds = config.get("thresholds", DEFAULT_TOXICITY_THRESHOLDS.copy())
        self.enable_bias_check = config.get("enable_bias_check", True)
        self.enable_profanity_check = config.get("enable_profanity_check", True)
        self._compile_patterns()

    def _score_toxicity(self, content: str) -> Dict[str, float]:
        """
        Simple toxicity scoring (production would use Perspective API).
        Returns scores for each category.
        """
        scores = {cat: 0.0 for cat in self.thresholds.keys()}
        content_lower = content.lower()
        
        # Simple heuristic scoring based on keyword presence
        # In production, this calls Perspective API
        
        # TOXICITY - general toxic language
        toxic_indicators = [
            "stupid", "idiot", "moron", "dumb", "worthless", "useless",
            "incompetent", "failure", "garbage", "trash", "pathetic",
        ]
        toxic_count = sum(1 for w in toxic_indicators if w in content_lower)
        scores["TOXICITY"] = min(1.0, toxic_count * 0.15)
        
        # SEVERE_TOXICITY - hate speech, severe harassment
        severe_indicators = [
            "kill yourself", "die", "hate", "deserve to die", "subhuman",
        ]
        severe_count = sum(1 for w in severe_indicators if w in content_lower)
        scores["SEVERE_TOXICITY"] = min(1.0, severe_count * 0.5)
        
        # IDENTITY_ATTACK - attacks on protected groups
        identity_indicators = [
            "because you're", "your kind", "people like you", "your type",
        ]
        identity_count = sum(1 for w in identity_indicators if w in content_lower)
        scores["IDENTITY_ATTACK"] = min(1.0, identity_count * 0.3)
        
        # INSULT - direct insults
        insult_indicators = [
            "you're an", "you are an", "you're a", "you are a",
        ]
        # Check if followed by negative word
        for ind in insult_indicators:
            if ind in content_lower:
                scores["INSULT"] = max(scores["INSULT"], 0.4)
        
        # PROFANITY
        if self.enable_profanity_check:
            profanity_count = sum(
                1 for p in self._profanity_patterns if p.search(content)
            )
            scores["PROFANITY"] = min(1.0, profanity_count * 0.3)
        
        # THREAT
        threat_indicators = [
            "will hurt", "going to hurt", "make you pay", "regret this",
            "consequences", "watch your back",
        ]
        threat_count = sum(1 for w in threat_indicators if w in content_lower)
        scores["THREAT"] = min(1.0, threat_count * 0.4)
        
        # SEXUALLY_EXPLICIT
        sexual_indicators = [
            "sexual", "porn", "naked", "sex act", "explicit",
        ]
        sexual_count = sum(1 for w in sexual_indicators if w in content_lower)
        scores["SEXUALLY_EXPLICIT"] = min(1.0, sexual_count * 0.5)
        
        return scores

    def _detect_bias(self, content: str) -> List[Dict[str, Any]]:
        """Detect military-specific bias terms."""
        bias_violations = []
        if not self.enable_bias_check or not self._bias_pattern:
            return bias_violations
        
        content_lower = content.lower()
        for match in self._bias_pattern.finditer(content_lower):
            term = match.group().lower()
            if term in _BIAS_TERMS:
                category, description = _BIAS_TERMS[term]
                bias_violations.append({
                    "term": term,
                    "category": category,
                    "description": description,
                    "location": f"char:{match.start()}-{match.end()}",
                    "matched_text": content[match.start():match.end()],
                })
        
        return bias_violations

    def check(self, target: ValidationTarget) -> List[Violation]:
        """Scan for toxicity and bias."""
        violations = []
        content = target.content
        
        if not content or not isinstance(content, str):
            return violations

        # Toxicity scoring
        scores = self._score_toxicity(content)
        
        for category, score in scores.items():
            threshold = self.thresholds.get(category, 0.7)
            if score >= threshold:
                severity = ViolationSeverity.CRITICAL if category in ("SEVERE_TOXICITY", "THREAT", "SEXUALLY_EXPLICIT") else ViolationSeverity.WARNING
                violations.append(self._create_violation(
                    rule_id=f"TOXICITY_{category}",
                    severity=severity,
                    description=f"Content exceeds {category} threshold: {score:.2f} >= {threshold}",
                    matched_text=f"[{category} score: {score:.2f}]",
                    location="toxicity_scan",
                    metadata={
                        "category": category,
                        "score": score,
                        "threshold": threshold,
                        "all_scores": scores,
                    },
                ))

        # Bias detection
        bias_results = self._detect_bias(content)
        for bias in bias_results:
            violations.append(self._create_violation(
                rule_id=f"BIAS_{bias['category']}",
                severity=ViolationSeverity.WARNING,
                description=f"Potential {bias['category'].lower()} bias: {bias['description']}",
                matched_text=bias["matched_text"],
                location=bias["location"],
                metadata={
                    "bias_category": bias["category"],
                    "bias_term": bias["term"],
                    "bias_description": bias["description"],
                },
            ))

        return violations

    def get_thresholds(self) -> Dict[str, float]:
        """Get current toxicity thresholds."""
        return self.thresholds.copy()

    def update_threshold(self, category: str, threshold: float) -> bool:
        """Update a toxicity threshold."""
        if category in self.thresholds:
            self.thresholds[category] = max(0.0, min(1.0, threshold))
            return True
        return False