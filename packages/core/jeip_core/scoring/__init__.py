"""JEIP Scoring Utilities.

Re-exports scoring constants, weights, confidence calculators, and aggregators.
"""

from jeip_core.scoring.aggregator import AISubScores, ScoreAggregator
from jeip_core.scoring.confidence import (
    HIGH_CONFIDENCE_THRESHOLD,
    LOW_CONFIDENCE_THRESHOLD,
    derive_confidence,
)
from jeip_core.scoring.weights import (
    ACTIONABILITY_WEIGHT,
    CLARITY_WEIGHT,
    COMPLETENESS_WEIGHT,
    REPRODUCIBILITY_WEIGHT,
    SPECIFICITY_WEIGHT,
    WEIGHTS,
)

__all__ = [
    # Aggregation
    "AISubScores",
    "ScoreAggregator",
    # Weights constants
    "COMPLETENESS_WEIGHT",
    "CLARITY_WEIGHT",
    "ACTIONABILITY_WEIGHT",
    "REPRODUCIBILITY_WEIGHT",
    "SPECIFICITY_WEIGHT",
    "WEIGHTS",
    # Confidence derivation
    "LOW_CONFIDENCE_THRESHOLD",
    "HIGH_CONFIDENCE_THRESHOLD",
    "derive_confidence",
]
