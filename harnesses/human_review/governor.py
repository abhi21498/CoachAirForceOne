"""
Human Review Governor.
Validates edited content by simulating a call to the Governance Harness.
"""

from __future__ import annotations

import random
from typing import Any, Dict, List, Tuple

from kernel.models import Modality

class HumanReviewGovernanceValidator:
    """
    Simulates the governance validation step for edited content.
    In a real system, this would send a request to the Governance Harness and wait for a response.
    For testing, we'll randomly return cleared or blocked with a configurable probability.
    """

    def __init__(self, clearance_probability: float = 0.8):
        """
        Initialize the validator.

        Args:
            clearance_probability: Probability that the content is cleared (between 0 and 1).
        """
        if not 0 <= clearance_probability <= 1:
            raise ValueError("clearance_probability must be between 0 and 1")
        self.clearance_probability = clearance_probability

    def validate(
        self,
        content: Dict[str, Any],
        modality: 'Modality',
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        Validate the content by simulating a governance check.

        Args:
            content: The content to validate (e.g., the edited content from an OutreachDraft).
            modality: The modality of the content.

        Returns:
            A tuple (is_cleared, violations) where:
                is_cleared: True if the content passes governance, False otherwise.
                violations: A list of violation dictionaries if not cleared, empty otherwise.
        """
        # Determine if we clear or block based on probability
        if random.random() < self.clearance_probability:
            # Cleared
            return True, []
        else:
            # Blocked: generate some random violations
            violations = self._generate_violations()
            return False, violations

    def _generate_violations(self) -> List[Dict[str, Any]]:
        """
        Generate a list of mock governance violations.

        Returns:
            A list of violation dictionaries.
        """
        # We'll generate 1 to 3 violations
        num_violations = random.randint(1, 3)
        violations = []
        violation_types = ["PII", "CLASSIFICATION", "TOXICITY", "RATE_LIMIT", "CONTENT_POLICY"]
        severities = ["LOW", "MEDIUM", "HIGH"]

        for _ in range(num_violations):
            v_type = random.choice(violation_types)
            severity = random.choice(severities)
            violations.append({
                "type": v_type,
                "message": f"Simulated {v_type} violation",
                "severity": severity,
            })
        return violations


# Example usage and simple test
if __name__ == "__main__":
    validator = HumanReviewGovernanceValidator(clearance_probability=0.5)
    content = {"text": "Test content", "drill_steps": None, "checklist_items": None}
    modality = "Modality.TEXT"  # This is a string, but in the real code it's an Enum. We'll adjust.

    # We need to import Modality from kernel.models
    from kernel.models import Modality
    modality_enum = Modality.TEXT

    print("Testing governance validator:")
    for i in range(5):
        is_cleared, violations = validator.validate(content, modality_enum)
        print(f"  Trial {i+1}: Cleared={is_cleared}, Violations={len(violations)}")
        if not is_cleared:
            for v in violations:
                print(f"    - {v['type']}: {v['message']} ({v['severity']})")