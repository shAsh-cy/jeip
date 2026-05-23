"""Fallback generator for degraded scoring evaluations.

Provides a standardized, safe, and fully validated default schema when AI services
(Claude) are timed out, offline, or fail parsing.
"""

from typing import Any, Dict, List

from jeip_core.models import RuleFlag


class FallbackResponseBuilder:
    """Generates fallback response shapes when the LLM service suffers outages.

    Ensures that JEIP conforms to Graceful Degradation: the system continues functioning
    and rendering deterministic rules completeness data rather than throwing an error.
    """

    def build_from_rule_flags(self, rule_flags: List[RuleFlag]) -> Dict[str, Any]:
        """Generate a safe, rules-only fallback payload for ScoreResult assembly.

        Args:
            rule_flags: Deterministic flags detected by the rule engine.

        Returns:
            A dictionary containing the degraded AI evaluation values.
        """
        return {
            "ai_suggestions": None,
            "overall_assessment": None,
            "ai_error": "suggestions_unavailable",
        }
