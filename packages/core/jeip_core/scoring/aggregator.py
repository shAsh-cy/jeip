"""Scoring aggregator for JEIP.

Provides pure computational logic to merge completeness rule results with AI-driven
quality sub-scores into a final, weighted composite score. Supports dynamic weight
re-normalization to facilitate graceful degradation if AI-driven scores are missing.
"""

from dataclasses import dataclass
from typing import Optional, List

from jeip_core.models import SubScores
from jeip_core.rules import RuleResult
from jeip_core.scoring.weights import WEIGHTS as DEFAULT_WEIGHTS


@dataclass
class AISubScores:
    """Raw, integer-validated sub-scores returned from the AI analysis layer.

    Values are constrained between 0 and 100 inclusive.
    """
    clarity: int
    actionability: int
    reproducibility: int
    specificity: int

    def __post_init__(self) -> None:
        """Validate that all scores sit within the standard 0-100 percentage range."""
        for field in ("clarity", "actionability", "reproducibility", "specificity"):
            val = getattr(self, field)
            if val is None:
                raise ValueError(f"{field} must be provided as an integer, got None")
            if not (0 <= val <= 100):
                raise ValueError(f"{field} must be between 0 and 100, got {val}")


class ScoreAggregator:
    """Aggregates individual completeness rule results and AI metrics into SubScores.

    Maintains scoring weights as internal state, injected at construction to respect
    the Open/Closed Principle and ease integration testing.
    """

    def __init__(self, weights: Optional[dict[str, float]] = None) -> None:
        """Initialise the aggregator with custom or default platform weights.

        Args:
            weights: Dictionary mapping sub-score keys to their decimal weights.
        """
        self._weights = weights or DEFAULT_WEIGHTS

    def aggregate(
        self,
        rule_results: List[RuleResult],
        ai_sub_scores: Optional[AISubScores],
    ) -> SubScores:
        """Combine deterministic rule results and AI sub-scores into a SubScores domain model.

        Completeness is always calculated from rule results. Other sub-scores are populated
        from AI data if available, otherwise defaulting to None (graceful degradation).

        Args:
            rule_results: List of RuleResult objects returned from rule checking.
            ai_sub_scores: Optional AISubScores dataclass containing Claude metrics.

        Returns:
            A populated SubScores Pydantic model.
        """
        # Calculate completeness score: sum of passed rule weights * 100
        total_weight_passed = sum(r.weight for r in rule_results if r.passed)
        completeness = int(round(total_weight_passed * 100))

        if ai_sub_scores is None:
            return SubScores(
                completeness=completeness,
                clarity=None,
                actionability=None,
                reproducibility=None,
                specificity=None,
            )

        return SubScores(
            completeness=completeness,
            clarity=ai_sub_scores.clarity,
            actionability=ai_sub_scores.actionability,
            reproducibility=ai_sub_scores.reproducibility,
            specificity=ai_sub_scores.specificity,
        )

    def compute_total(self, sub_scores: SubScores) -> int:
        """Compute the final weighted composite score from active sub-scores.

        Design Rationale for Graceful Degradation:
        - If AI-driven sub-scores are unavailable (None), we dynamically re-normalize
          the weights of all non-None sub-scores.
        - For example, if only 'completeness' is available, it receives 100% of the weight
          (completeness_score * 0.35 / 0.35 = completeness_score), keeping the total
          in the [0, 100] range.
        - This prevents AI service failures from poisoning or zeroing out the entire ticket score,
          falling back to a robust, deterministic completeness assessment.

        Args:
            sub_scores: The SubScores containing active and optional metrics.

        Returns:
            An integer composite score between 0 and 100.
        """
        weighted_sum = 0.0
        total_active_weight = 0.0

        for key, weight in self._weights.items():
            value = getattr(sub_scores, key)
            if value is not None:
                weighted_sum += value * weight
                total_active_weight += weight

        # If no active weights are found, default to a score of 0
        if total_active_weight == 0.0:
            return 0

        # Re-normalize score back to a 0-100 scale
        return int(round(weighted_sum / total_active_weight))
