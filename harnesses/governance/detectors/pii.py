"""PII Detector using regex patterns (Presidio-like functionality)."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Set

from harnesses.governance.engine import BaseDetector, Violation, ViolationSeverity, PolicyDomain, ValidationTarget


# PII patterns for military/aviation context
PII_PATTERNS = {
    "PERSON": {
        "patterns": [
            r"\b[A-Z][a-z]+ [A-Z][a-z]+\b",  # Full names
            r"\b(?:Lt|Capt|Maj|Col|Gen|Sgt|SSgt|TSgt|MSgt|SMSgt|CMSgt|SMSgt|1st Lt|2d Lt|Col|Brig Gen|Maj Gen|Lt Gen|Gen)\.?\s+[A-Z][a-z]+\b",  # Rank + name
        ],
        "mode": "BLOCK",  # BLOCK, QUARANTINE, REDACT
        "severity": ViolationSeverity.CRITICAL,
    },
    "EMAIL": {
        "patterns": [
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
            r"\b[A-Za-z0-9._%+-]+@(?:af|army|navy|marines|dod|mil|gov)\.(?:mil|gov)\b",  # Military emails
        ],
        "mode": "BLOCK",
        "severity": ViolationSeverity.CRITICAL,
    },
    "PHONE": {
        "patterns": [
            r"\b(?:\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b",
            r"\bDSN\s+\d{3}[-.\s]?\d{4}\b",  # DSN numbers
        ],
        "mode": "BLOCK",
        "severity": ViolationSeverity.WARNING,
    },
    "SSN": {
        "patterns": [
            r"\b\d{3}-\d{2}-\d{4}\b",
            r"\b\d{9}\b",
        ],
        "mode": "BLOCK",
        "severity": ViolationSeverity.CRITICAL,
    },
    "DOB": {
        "patterns": [
            r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        ],
        "mode": "QUARANTINE",
        "severity": ViolationSeverity.WARNING,
    },
    "LOCATION": {
        "patterns": [
            r"\b(?:AFB|Base|Fort|Camp|Station|NAS|NAF|JB|JBSA)\s+[A-Z][a-z]+\b",  # Military bases
            r"\b[A-Z]{2,3}-\d{4}\b",  # Installation codes
        ],
        "mode": "QUARANTINE",
        "severity": ViolationSeverity.INFO,
    },
    "CREDIT_CARD": {
        "patterns": [
            r"\b(?:\d{4}[-\s]?){3}\d{4}\b",
        ],
        "mode": "BLOCK",
        "severity": ViolationSeverity.CRITICAL,
    },
    "IP_ADDRESS": {
        "patterns": [
            r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
        ],
        "mode": "QUARANTINE",
        "severity": ViolationSeverity.INFO,
    },
    "CALLSIGN": {
        "patterns": [
            r"\b[A-Z]{2,4}\d{1,3}\b",  # Aircraft callsigns
            r"\b(?:MOOSE|VIPER|EAGLE|FALCON|RAPTOR|HAWK|TALON)\d{1,2}\b",
        ],
        "mode": "QUARANTINE",
        "severity": ViolationSeverity.INFO,
    },
    "CLEARANCE_CODE": {
        "patterns": [
            r"\b(?:TS|SCI|SAP|CI|SI|TK|GN|HCS)\s*(?:/|\\|-)\s*(?:NOFORN|ORCON|PROPIN|REL|EYES)\b",
        ],
        "mode": "BLOCK",
        "severity": ViolationSeverity.CRITICAL,
    },
}


DEFAULT_MODES = {
    "BLOCK": ViolationSeverity.CRITICAL,
    "QUARANTINE": ViolationSeverity.WARNING,
    "REDACT": ViolationSeverity.INFO,
}


class PIIDetector(BaseDetector):
    """
    Detects PII in content using regex patterns.
    
    In production, this would use Microsoft Presidio for NER-based detection.
    Supports three modes per entity type:
    - BLOCK: Fail validation (critical severity)
    - QUARANTINE: Allow but flag for review (warning severity)
    - REDACT: Auto-redact in output (info severity)
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(
            policy_id="PII_DETECTOR",
            domain=PolicyDomain.PII,
            config=config,
        )
        # Merge provided entities with defaults
        default_entities = PII_PATTERNS.copy()
        provided_entities = self.config.get("entities", {})
        self.entity_configs = default_entities.copy()
        for entity_type, entity_config in provided_entities.items():
            if entity_type in self.entity_configs:
                self.entity_configs[entity_type].update(entity_config)
            else:
                self.entity_configs[entity_type] = entity_config
        self._compile_patterns()

    def _compile_patterns(self) -> None:
        """Compile regex patterns for all entity types."""
        self._patterns = {}
        for entity_type, config in self.entity_configs.items():
            self._patterns[entity_type] = []
            for pattern_str in config.get("patterns", []):
                self._patterns[entity_type].append(
                    re.compile(pattern_str, re.IGNORECASE)
                )

    def reload_config(self, config: Dict[str, Any]) -> None:
        """Hot-reload configuration."""
        self.config = config
        # Merge provided entities with defaults
        default_entities = PII_PATTERNS.copy()
        provided_entities = config.get("entities", {})
        self.entity_configs = default_entities.copy()
        for entity_type, entity_config in provided_entities.items():
            if entity_type in self.entity_configs:
                self.entity_configs[entity_type].update(entity_config)
            else:
                self.entity_configs[entity_type] = entity_config
        self._compile_patterns()

    def set_entity_mode(self, entity_type: str, mode: str) -> None:
        """Set detection mode for an entity type."""
        if entity_type in self.entity_configs:
            self.entity_configs[entity_type]["mode"] = mode.upper()

    def check(self, target: ValidationTarget) -> List[Violation]:
        """Scan target content for PII."""
        violations = []
        content = target.content
        
        if not content or not isinstance(content, str):
            return violations

        for entity_type, patterns in self._patterns.items():
            config = self.entity_configs.get(entity_type, {})
            mode = config.get("mode", "BLOCK").upper()
            
            # Determine severity based on mode (mode takes precedence over default severity)
            if mode == "BLOCK":
                severity = ViolationSeverity.CRITICAL
            elif mode == "QUARANTINE":
                severity = ViolationSeverity.WARNING
            else:  # REDACT
                severity = ViolationSeverity.INFO

            for pattern in patterns:
                for match in pattern.finditer(content):
                    matched_text = match.group()
                    
                    violations.append(self._create_violation(
                        rule_id=f"PII_{entity_type}",
                        severity=severity,
                        description=f"Detected {entity_type}: '{matched_text}'",
                        matched_text=matched_text,
                        location=f"char:{match.start()}-{match.end()}",
                        metadata={
                            "entity_type": entity_type,
                            "mode": mode,
                            "match_start": match.start(),
                            "match_end": match.end(),
                        },
                    ))

        return violations

    def get_entity_types(self) -> List[str]:
        """Get list of configured entity types."""
        return list(self.entity_configs.keys())

    def get_entity_config(self, entity_type: str) -> Optional[Dict[str, Any]]:
        """Get configuration for an entity type."""
        return self.entity_configs.get(entity_type)