"""Classification Enforcer - Enforces classification boundaries and markings."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set

from harnesses.governance.engine import BaseDetector, Violation, ViolationSeverity, PolicyDomain, ValidationTarget
from harnesses.governance.fetcher import TargetType


# Classification levels hierarchy
CLASSIFICATION_LEVELS = {
    "UNCLASSIFIED": 0,
    "CUI": 1,           # Controlled Unclassified Information
    "FOUO": 2,          # For Official Use Only
    "SECRET": 3,
    "TOP_SECRET": 4,
    "TS_SCI": 5,        # Top Secret / Sensitive Compartmented Information
}


# Classification banner patterns
BANNER_PATTERNS = {
    "TOP_SECRET": r"(?i)^\s*TOP\s*SECRET\s*(?://.*)?$",
    "SECRET": r"(?i)^\s*SECRET\s*(?://.*)?$",
    "CONFIDENTIAL": r"(?i)^\s*CONFIDENTIAL\s*(?://.*)?$",
    "CUI": r"(?i)^\s*CUI\s*(?://.*)?$",
    "FOUO": r"(?i)^\s*FOUO\s*(?://.*)?$",
    "UNCLASSIFIED": r"(?i)^\s*UNCLASSIFIED\s*(?://.*)?$",
}

# Classification portion markings
PORTION_MARKINGS = {
    "(TS)", "(S)", "(C)", "(U)", "(CUI)", "(FOUO)", "(TS//SI)", "(TS//TK)", "(TS//HCS)",
}


# SIPR network indicator patterns
SIPR_INDICATORS = [
    r"\.smil\.mil\b",
    r"\.sip\w*\.mil\b",
    r"SIPR",
    r"SIPRNET",
]


class ClassificationEnforcer(BaseDetector):
    """
    Enforces classification boundaries and markings.
    
    Rules:
    - Content marked TS/SCI on SIPR deployment → BLOCK
    - Cross-label data flow (UNCLASS → SECRET without downgrader) → BLOCK
    - Missing classification banner → QUARANTINE (add auto-banner if possible)
    - Over-classification (SECRET data marked UNCLASS) → WARN + QUARANTINE
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(
            policy_id="CLASSIFICATION_ENFORCER",
            domain=PolicyDomain.CLASSIFICATION,
            config=config,
        )
        self.deployment_env = self.config.get("deployment_env", "UNCLASS")  # UNCLASS, SIPR, JWICS
        self.auto_banner = self.config.get("auto_add_banner", True)
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """Compile classification detection patterns."""
        self._banner_patterns = {}
        for level, pattern in BANNER_PATTERNS.items():
            self._banner_patterns[level] = re.compile(pattern, re.MULTILINE)

        self._portion_pattern = re.compile(
            r"\((" + "|".join(re.escape(m) for m in PORTION_MARKINGS) + r")\)",
            re.IGNORECASE
        )

    def reload_config(self, config: Dict[str, Any]) -> None:
        """Hot-reload configuration."""
        self.config = config
        self.deployment_env = config.get("deployment_env", "UNCLASS")
        self.auto_banner = config.get("auto_add_banner", True)
        self._compile_patterns()

    def _detect_classification(self, content: str) -> Optional[str]:
        """Detect the classification level from content."""
        # Check for banner at start
        for level, pattern in self._banner_patterns.items():
            if pattern.search(content[:500]):  # Check first 500 chars
                return level
        
        # Check for portion markings
        matches = self._portion_pattern.findall(content)
        if matches:
            # Return highest classification found
            max_level = "UNCLASSIFIED"
            max_value = 0
            for mark in matches:
                mark_upper = mark.upper()
                for level, value in CLASSIFICATION_LEVELS.items():
                    if level in mark_upper and value > max_value:
                        max_value = value
                        max_level = level
            return max_level
        
        return None

    def _is_on_sip(self, content: str) -> bool:
        """Check if content references SIPR network."""
        for indicator in SIPR_INDICATORS:
            if re.search(indicator, content, re.IGNORECASE):
                return True
        return False

    def check(self, target: ValidationTarget) -> List[Violation]:
        """Enforce classification rules."""
        violations = []
        content = target.content
        
        if not content or not isinstance(content, str):
            return violations

        detected_class = self._detect_classification(content)
        is_sip = self._is_on_sip(content)

        # Rule 1: TS/SCI content on SIPR deployment
        if detected_class in ("TOP_SECRET", "TS_SCI") and self.deployment_env == "SIPR":
            violations.append(self._create_violation(
                rule_id="TS_SCI_ON_SIPR",
                severity=ViolationSeverity.CRITICAL,
                description=f"Content classified {detected_class} found in SIPR deployment",
                matched_text=f"[Classification: {detected_class}]",
                location="classification_banner",
                metadata={
                    "detected_classification": detected_class,
                    "deployment_env": self.deployment_env,
                    "action_required": "MOVE_TO_JWICS",
                },
            ))

        # Rule 2: Cross-label data flow without downgrader
        # Check if content appears to be higher classification than declared
        if detected_class:
            content_level = CLASSIFICATION_LEVELS.get(detected_class, 0)
            
            # Check for over-classification indicators (SECRET content marked UNCLASS)
            if detected_class == "UNCLASSIFIED":
                # Look for classified keywords that shouldn't be in UNCLASS
                classified_keywords = [
                    "TOP SECRET", "SECRET", "SCI", "SAP", "COMPARTMENTED",
                    "TS//", "TK//", "HCS//", "SI//", "GN//",
                ]
                for keyword in classified_keywords:
                    if re.search(keyword, content, re.IGNORECASE):
                        violations.append(self._create_violation(
                            rule_id="OVER_CLASSIFICATION",
                            severity=ViolationSeverity.WARNING,
                            description=f"Possible over-classification: '{keyword}' found in UNCLASSIFIED content",
                            matched_text=keyword,
                            location="content_scan",
                            metadata={
                                "keyword": keyword,
                                "detected_classification": detected_class,
                                "action": "REVIEW_CLASSIFICATION",
                            },
                        ))

        # Rule 3: Missing classification banner
        if not detected_class and target.target_type in (TargetType.OUTREACH_DRAFT, TargetType.CONVERSATION_DELIVERY):
            severity = ViolationSeverity.WARNING
            violations.append(self._create_violation(
                rule_id="MISSING_BANNER",
                severity=severity,
                description="Content missing classification banner",
                matched_text="[NO BANNER]",
                location="document_start",
                metadata={
                    "auto_banner_enabled": self.auto_banner,
                    "suggested_banner": "UNCLASSIFIED//FOR OFFICIAL USE ONLY",
                    "action": "ADD_BANNER",
                },
            ))

        # Rule 4: Cross-label flow detection (simplified)
        # If target comes from a higher classification source but marked lower
        source_class = target.metadata.get("classification")
        if source_class and detected_class:
            source_level = CLASSIFICATION_LEVELS.get(source_class.upper(), 0)
            detected_level = CLASSIFICATION_LEVELS.get(detected_class.upper(), 0)
            
            if detected_level < source_level:
                violations.append(self._create_violation(
                    rule_id="DOWNGRADE_WITHOUT_AUTH",
                    severity=ViolationSeverity.CRITICAL,
                    description=f"Content downgraded from {source_class} to {detected_class} without authorization",
                    matched_text=f"[Source: {source_class} -> Detected: {detected_class}]",
                    location="classification_flow",
                    metadata={
                        "source_classification": source_class,
                        "detected_classification": detected_class,
                        "requires": "DOWNGRADE_AUTHORITY",
                    },
                ))

        return violations

    def get_detected_classification(self, content: str) -> Optional[str]:
        """Public method to detect classification from content."""
        return self._detect_classification(content)

    def suggest_banner(self, content: str) -> str:
        """Suggest appropriate classification banner for content."""
        detected = self._detect_classification(content)
        if detected:
            return detected
        return "UNCLASSIFIED//FOR OFFICIAL USE ONLY"