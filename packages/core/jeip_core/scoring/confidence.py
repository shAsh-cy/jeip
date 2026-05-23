"""Confidence derivation logic for AI quality suggestions.

Derives the overall suggestion confidence level strictly based on the completeness
sub-score of the ticket (since sparse context yields lower suggestion certainty).
"""

from jeip_core.models import Confidence

# Standard thresholds for confidence derivation
# Completeness >= 70: HIGH confidence
# Completeness < 40: LOW confidence
# 40 <= Completeness < 70: MEDIUM confidence
LOW_CONFIDENCE_THRESHOLD = 40
HIGH_CONFIDENCE_THRESHOLD = 70


def derive_confidence(completeness_sub_score: int) -> Confidence:
    """Derive recommendation confidence from a ticket's completeness score.

    This is a pure, stateless function.

    Args:
        completeness_sub_score: Computed completeness integer score (0-100).

    Returns:
        The matching Confidence enum (LOW, MEDIUM, or HIGH).
    """
    if completeness_sub_score < LOW_CONFIDENCE_THRESHOLD:
        return Confidence.LOW
    elif completeness_sub_score >= HIGH_CONFIDENCE_THRESHOLD:
        return Confidence.HIGH
    return Confidence.MEDIUM
