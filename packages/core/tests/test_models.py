"""Unit tests for Pydantic domain models in jeip_core.

Validates boundary constraints, serialization behaviors, and safety defaults
to ensure robust contracts between the API, services, and external interfaces.
"""

import pytest
from pydantic import ValidationError

from jeip_core.models import (
    DuplicateResult,
    IssueType,
    ScoreResult,
    SubScores,
)


def test_subscores_validation_bounds() -> None:
    """SubScores must enforce boundary constraints of 0 to 100 for all fields."""
    # Valid values
    valid_scores = SubScores(
        completeness=85,
        clarity=90,
        actionability=75,
        reproducibility=50,
        specificity=100,
    )
    assert valid_scores.completeness == 85
    assert valid_scores.clarity == 90

    # Underflow boundary (completeness < 0)
    with pytest.raises(ValidationError) as exc_info:
        SubScores(
            completeness=-1,
            clarity=50,
            actionability=50,
            reproducibility=50,
            specificity=50,
        )
    assert "greater than or equal to 0" in str(exc_info.value)

    # Overflow boundary (clarity > 100)
    with pytest.raises(ValidationError) as exc_info:
        SubScores(
            completeness=50,
            clarity=101,
            actionability=50,
            reproducibility=50,
            specificity=50,
        )
    assert "less than or equal to 100" in str(exc_info.value)

    # Nullability check (clarity/actionability/etc can be None, but completeness cannot)
    valid_with_nones = SubScores(
        completeness=50,
        clarity=None,
        actionability=None,
        reproducibility=None,
        specificity=None,
    )
    assert valid_with_nones.clarity is None

    with pytest.raises(ValidationError):
        SubScores(
            completeness=None,  # type: ignore[arg-type]
            clarity=50,
        )


def test_issue_type_serialization() -> None:
    """IssueType enum values must serialize cleanly to standard JSON strings."""
    assert IssueType.BUG.value == "BUG"
    assert IssueType.STORY.value == "STORY"
    assert IssueType.TASK.value == "TASK"
    assert IssueType.EPIC.value == "EPIC"

    # Enforce that the string representation matches the serialization
    assert str(IssueType.BUG) == "BUG"


def test_duplicate_result_never_none() -> None:
    """DuplicateResult.duplicates should default to an empty list, never None."""
    result = DuplicateResult()
    assert result.duplicates == []
    assert isinstance(result.duplicates, list)

    # Rejects None explicitly
    with pytest.raises(ValidationError):
        DuplicateResult(duplicates=None)  # type: ignore[arg-type]


def test_score_result_nullable_ai_suggestions() -> None:
    """ScoreResult must validate correctly when ai_suggestions is None or omitted.

    This ensures graceful degradation when LLM services are offline/unavailable.
    """
    sub_scores = SubScores(
        completeness=80,
        clarity=None,
        actionability=None,
        reproducibility=None,
        specificity=None,
    )

    score_result = ScoreResult(
        ticket_id="PROJ-123",
        content_hash="hashabc123",
        total_score=80,
        sub_scores=sub_scores,
        rule_flags=[],
        ai_suggestions=None,
        overall_assessment=None,
        ai_error="Claude Service Timeout",
        cache_hit=False,
    )

    assert score_result.ai_suggestions is None
    assert score_result.ai_error == "Claude Service Timeout"
