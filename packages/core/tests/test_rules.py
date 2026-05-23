"""Unit tests for the JEIP Rule Engine and Scoring sub-system.

Verifies completeness algorithms, private rule validations, OCP registry expansion,
and confidence score boundary conditions.
"""

import pytest

from jeip_core.models import Confidence, IssueType, TicketFields
from jeip_core.rules import (
    BugRuleChecker,
    EpicRuleChecker,
    StoryRuleChecker,
    TaskRuleChecker,
    RuleChecker,
    RuleResult,
    registry,
)
from jeip_core.rules.registry import RuleCheckerRegistry
from jeip_core.scoring.confidence import (
    HIGH_CONFIDENCE_THRESHOLD,
    LOW_CONFIDENCE_THRESHOLD,
    derive_confidence,
)


def test_bug_rule_checker_well_formed() -> None:
    """Test BugRuleChecker with a complete well-formed ticket.

    Should pass all rules and yield a completeness score of 100.
    """
    fields = TicketFields(
        summary="Database connection pool exhausted under load",
        description=(
            "Steps to reproduce: 1. Start heavy traffic simulation. "
            "2. Monitor postgres logs. 3. Observe connection errors. "
            "Expected: Connections are recycled. Actual: Connections leak."
        ),
        reproduction_steps=(
            "1. Run load generator tool. "
            "2. Inspect pool stats via pg_stat_activity."
        ),
        severity="HIGH",
        component="Database",
    )
    checker = BugRuleChecker()
    results = checker.check(fields)

    assert len(results) == 6
    assert all(r.passed for r in results)
    assert sum(r.weight for r in results) == 1.0

    score = checker.compute_completeness_score(results)
    assert score == 100


def test_bug_rule_checker_all_null() -> None:
    """Test BugRuleChecker with all null/empty fields.

    Should fail all rules and yield a completeness score of 0.
    """
    fields = TicketFields(
        summary=None,
        description=None,
        reproduction_steps=None,
        severity=None,
        component=None,
    )
    checker = BugRuleChecker()
    results = checker.check(fields)

    assert len(results) == 6
    assert all(not r.passed for r in results)
    assert all(r.failure_type is not None for r in results)
    assert all(r.message is not None for r in results)

    score = checker.compute_completeness_score(results)
    assert score == 0


def test_bug_rule_checker_sparse_partial() -> None:
    """Test BugRuleChecker with fields present but one-word values.

    Some rules will fail length thresholds, yielding a partial score.
    """
    fields = TicketFields(
        summary="Crash",
        description="Broken",  # Fails length (> 50) and expected/actual checks
        reproduction_steps="Click",  # Fails length (> 30)
        severity="HIGH",  # Passes
        component="UI API",  # Passes
    )
    checker = BugRuleChecker()
    results = checker.check(fields)

    # summary (passed, 0.10)
    # severity (passed, 0.20)
    # component (passed, 0.15)
    # description (failed, weight 0.20)
    # reproduction_steps (failed, weight 0.25)
    # expected_actual (failed, weight 0.10)
    # Total expected score: 10 + 20 + 15 = 45
    score = checker.compute_completeness_score(results)
    assert score == 45


def test_registry_open_closed_principle() -> None:
    """Test that adding a new IssueType and checker requires zero changes to existing files.

    Demonstrates compliance with the Open/Closed Principle.
    """
    # Define a new mock issue type and rule checker locally
    class MockNewTypeChecker(RuleChecker):
        ISSUE_TYPE = "MOCK_NEW_TYPE"  # type: ignore

        def check(self, fields: TicketFields) -> list[RuleResult]:
            return [
                RuleResult(field_name="summary", passed=True, weight=1.0)
            ]

    # Create a fresh registry instance to prove runtime extensibility without file changes
    custom_registry = RuleCheckerRegistry()
    custom_registry._checkers["MOCK_NEW_TYPE"] = MockNewTypeChecker()  # type: ignore

    # Verify retrieval
    retrieved_checker = custom_registry.get("MOCK_NEW_TYPE")  # type: ignore
    assert retrieved_checker.ISSUE_TYPE == "MOCK_NEW_TYPE"
    assert isinstance(retrieved_checker, MockNewTypeChecker)

    # Verify existing checkers are untouched and still function inside the registry
    bug_checker = custom_registry.get(IssueType.BUG)
    assert isinstance(bug_checker, BugRuleChecker)


def test_derive_confidence_boundaries() -> None:
    """Test derive_confidence at all three threshold boundaries.

    LOW < 40
    MEDIUM [40, 70)
    HIGH >= 70
    """
    # 1. Under LOW threshold boundary
    assert derive_confidence(0) == Confidence.LOW
    assert derive_confidence(LOW_CONFIDENCE_THRESHOLD - 1) == Confidence.LOW

    # 2. At exact LOW threshold boundary (medium starts)
    assert derive_confidence(LOW_CONFIDENCE_THRESHOLD) == Confidence.MEDIUM
    assert derive_confidence(55) == Confidence.MEDIUM
    assert derive_confidence(HIGH_CONFIDENCE_THRESHOLD - 1) == Confidence.MEDIUM

    # 3. At exact HIGH threshold boundary (high starts)
    assert derive_confidence(HIGH_CONFIDENCE_THRESHOLD) == Confidence.HIGH
    assert derive_confidence(100) == Confidence.HIGH
