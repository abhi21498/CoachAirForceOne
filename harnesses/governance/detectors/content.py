"""Content Policy Detector - Validates coaching content structure and quality."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from harnesses.governance.engine import BaseDetector, Violation, ViolationSeverity, PolicyDomain, ValidationTarget
from harnesses.governance.fetcher import TargetType


# Modality-specific rules (from LLD)
MODALITY_RULES = {
    "TEXT": {
        "required_fields": ["rationale", "evidence_refs"],
        "max_words": 500,
        "max_unsourced_claims_per_100_words": 1,
    },
    "DRILL": {
        "required_fields": ["steps", "safety_warning", "rationale"],
        "min_steps": 3,
        "max_steps": 10,
    },
    "CHECKLIST": {
        "required_fields": ["categories", "verification_step", "rationale"],
        "max_items": 20,
        "min_categories": 1,
    },
    "SIM_REPLAY": {
        "required_fields": ["script", "events", "rationale"],
        "max_duration_seconds": 1800,  # 30 minutes
    },
}


# Prohibited phrases (from LLD)
PROHIBITED_PHRASES = [
    "always",
    "never",
    "just do it",
    "trust me",
    "because i said so",
    "it's obvious",
    "any idiot",
    "common sense",
    "no brainer",
    "just follow orders",
    "don't question",
    "not your job to think",
    "that's how we've always done it",
    "don't think",
    "mindless",
]


class ContentPolicy(BaseDetector):
    """
    Validates coaching content structure and quality rules.
    
    Rules:
    - Structure requirements per modality (DRILL ≥3 steps, CHECKLIST categories, etc.)
    - Citation requirements (evidence_refs required)
    - Prohibited phrases
    - Mandatory sections (safety warning for DRILL, verification for CHECKLIST)
    - Length limits
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(
            policy_id="CONTENT_POLICY",
            domain=PolicyDomain.CONTENT,
            config=config,
        )
        self.modality_rules = self.config.get("modality_rules", MODALITY_RULES.copy())
        self.prohibited_phrases = self.config.get("prohibited_phrases", PROHIBITED_PHRASES.copy())
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """Compile prohibited phrase patterns."""
        self._prohibited_patterns = [
            re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
            for phrase in self.prohibited_phrases
        ]

    def reload_config(self, config: Dict[str, Any]) -> None:
        """Hot-reload configuration."""
        self.config = config
        self.modality_rules = config.get("modality_rules", MODALITY_RULES.copy())
        self.prohibited_phrases = config.get("prohibited_phrases", PROHIBITED_PHRASES.copy())
        self._compile_patterns()

    def add_prohibited_phrase(self, phrase: str) -> None:
        """Add a prohibited phrase."""
        if phrase.lower() not in [p.lower() for p in self.prohibited_phrases]:
            self.prohibited_phrases.append(phrase)
            self._prohibited_patterns.append(
                re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
            )

    def _get_modality(self, target: ValidationTarget) -> Optional[str]:
        """Extract modality from target metadata."""
        return target.metadata.get("modality")

    def _extract_text_content(self, target: ValidationTarget) -> str:
        """Extract plain text content for analysis."""
        content = target.content
        if isinstance(content, dict):
            # Try common text fields
            for field in ["text", "content", "script", "description"]:
                if field in content and isinstance(content[field], str):
                    return content[field]
            # Fallback: join all string values
            return " ".join(str(v) for v in content.values() if isinstance(v, str))
        return str(content)

    def _count_words(self, text: str) -> int:
        """Count words in text."""
        return len(re.findall(r"\b\w+\b", text))

    def _count_unsourced_claims(self, text: str, evidence_refs: List[str]) -> int:
        """
        Heuristically count unsourced claims.
        In production, this would use NLP to identify factual claims.
        """
        if not text:
            return 0
        
        # Simple heuristic: sentences without citation markers
        sentences = re.split(r"[.!?]+", text)
        unsourced = 0
        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 10:  # Skip very short fragments
                continue
            # Check for citation-like patterns
            has_citation = any(
                ref.lower() in sent.lower() 
                for ref in evidence_refs
            )
            # Also check for common citation patterns
            has_citation = has_citation or bool(re.search(r"\[\d+\]|\(\w+,\s*\d{4}\)", sent))
            if not has_citation and not re.match(r"^(Note|Warning|Caution|Tip):", sent, re.IGNORECASE):
                unsourced += 1
        
        return unsourced

    def check(self, target: ValidationTarget) -> List[Violation]:
        """Validate content structure and quality."""
        violations = []
        content = target.content
        modality = self._get_modality(target)
        
        if not content:
            return violations

        text_content = self._extract_text_content(target)
        evidence_refs = target.metadata.get("evidence_refs", [])

        # 1. Prohibited phrases check
        for pattern in self._prohibited_patterns:
            for match in pattern.finditer(text_content):
                violations.append(self._create_violation(
                    rule_id="PROHIBITED_PHRASE",
                    severity=ViolationSeverity.WARNING,
                    description=f"Prohibited coaching phrase: '{match.group()}'",
                    matched_text=match.group(),
                    location=f"char:{match.start()}-{match.end()}",
                    metadata={
                        "phrase": match.group().lower(),
                        "category": "coaching_authority",
                    },
                ))

        # 2. Modality-specific structure validation
        if modality and modality in self.modality_rules:
            rules = self.modality_rules[modality]
            
            if isinstance(content, dict):
                # Check required fields
                for req_field in rules.get("required_fields", []):
                    if req_field not in content or not content[req_field]:
                        violations.append(self._create_violation(
                            rule_id=f"MISSING_REQUIRED_FIELD_{req_field.upper()}",
                            severity=ViolationSeverity.WARNING,
                            description=f"Required field '{req_field}' missing for {modality} modality",
                            matched_text="",
                            location="content_structure",
                            metadata={
                                "modality": modality,
                                "missing_field": req_field,
                            },
                        ))
                
                # Modality-specific checks
                if modality == "DRILL":
                    steps = content.get("steps", [])
                    if isinstance(steps, list):
                        min_steps = rules.get("min_steps", 3)
                        max_steps = rules.get("max_steps", 10)
                        if len(steps) < min_steps:
                            violations.append(self._create_violation(
                                rule_id="INSUFFICIENT_STEPS",
                                severity=ViolationSeverity.WARNING,
                                description=f"DRILL has {len(steps)} steps, minimum is {min_steps}",
                                matched_text=f"steps: {len(steps)}",
                                location="content_structure",
                                metadata={
                                    "modality": modality,
                                    "step_count": len(steps),
                                    "min_required": min_steps,
                                },
                            ))
                        if len(steps) > max_steps:
                            violations.append(self._create_violation(
                                rule_id="EXCESSIVE_STEPS",
                                severity=ViolationSeverity.INFO,
                                description=f"DRILL has {len(steps)} steps, maximum is {max_steps}",
                                matched_text=f"steps: {len(steps)}",
                                location="content_structure",
                                metadata={
                                    "modality": modality,
                                    "step_count": len(steps),
                                    "max_allowed": max_steps,
                                },
                            ))
                
                elif modality == "CHECKLIST":
                    items = content.get("items", [])
                    categories = content.get("categories", [])
                    if isinstance(items, list):
                        max_items = rules.get("max_items", 20)
                        if len(items) > max_items:
                            violations.append(self._create_violation(
                                rule_id="EXCESSIVE_CHECKLIST_ITEMS",
                                severity=ViolationSeverity.INFO,
                                description=f"CHECKLIST has {len(items)} items, maximum is {max_items}",
                                matched_text=f"items: {len(items)}",
                                location="content_structure",
                                metadata={
                                    "modality": modality,
                                    "item_count": len(items),
                                    "max_allowed": max_items,
                                },
                            ))
                    if isinstance(categories, list):
                        min_categories = rules.get("min_categories", 1)
                        if len(categories) < min_categories:
                            violations.append(self._create_violation(
                                rule_id="INSUFFICIENT_CATEGORIES",
                                severity=ViolationSeverity.WARNING,
                                description=f"CHECKLIST has {len(categories)} categories, minimum is {min_categories}",
                                matched_text=f"categories: {len(categories)}",
                                location="content_structure",
                                metadata={
                                    "modality": modality,
                                    "category_count": len(categories),
                                    "min_required": min_categories,
                                },
                            ))

                elif modality == "TEXT":
                    max_words = rules.get("max_words", 500)
                    word_count = self._count_words(text_content)
                    if word_count > max_words:
                        violations.append(self._create_violation(
                            rule_id="EXCESSIVE_LENGTH",
                            severity=ViolationSeverity.INFO,
                            description=f"TEXT has {word_count} words, maximum is {max_words}",
                            matched_text=f"word_count: {word_count}",
                            location="content_structure",
                            metadata={
                                "modality": modality,
                                "word_count": word_count,
                                "max_allowed": max_words,
                            },
                        ))
                    
                    # Check unsourced claims
                    max_unsourced = rules.get("max_unsourced_claims_per_100_words", 1)
                    unsourced = self._count_unsourced_claims(text_content, evidence_refs)
                    allowed_unsourced = max(1, (word_count // 100) * max_unsourced)
                    if unsourced > allowed_unsourced:
                        violations.append(self._create_violation(
                            rule_id="UNSOURCED_CLAIMS",
                            severity=ViolationSeverity.WARNING,
                            description=f"{unsourced} unsourced claims detected, allowed {allowed_unsourced} per {max_unsourced} per 100 words",
                            matched_text=f"unsourced: {unsourced}",
                            location="citation_check",
                            metadata={
                                "modality": modality,
                                "unsourced_count": unsourced,
                                "allowed": allowed_unsourced,
                                "evidence_refs_count": len(evidence_refs),
                            },
                        ))

        # 3. Evidence references check (all modalities)
        if not evidence_refs and modality in ("TEXT", "DRILL", "CHECKLIST"):
            violations.append(self._create_violation(
                rule_id="NO_EVIDENCE_REFS",
                severity=ViolationSeverity.WARNING,
                description=f"No evidence references provided for {modality} content",
                matched_text="",
                location="evidence_refs",
                metadata={
                    "modality": modality,
                    "action": "ADD_EVIDENCE_REFS",
                },
            ))

        return violations

    def get_modality_rules(self) -> Dict[str, Any]:
        """Get current modality rules."""
        return self.modality_rules.copy()

    def get_prohibited_phrases(self) -> List[str]:
        """Get list of prohibited phrases."""
        return self.prohibited_phrases.copy()