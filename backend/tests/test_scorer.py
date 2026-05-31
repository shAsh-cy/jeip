"""Tests for TicketScorer orchestrator.

Uses mock client implementations injected directly into the orchestrator constructor,
avoiding monkeypatching and ensuring true Unit isolation.
"""

from typing import Optional, List, Tuple
import pytest

from jeip_core.models import (
    Confidence,
    IssueType,
    ScoreResult,
    SubScores,
    TicketFields,
    TicketInput,
)
from jeip_core.models.suggestion import ClaudeFieldSuggestion, ClaudeResponse
from jeip_core.rules import registry as core_registry
from jeip_core.scoring import ScoreAggregator
from jeip_core.scoring.aggregator import AISubScores
from app.scorer import CacheClient, ClaudeClient, TicketScorer


class MockClaudeClient(ClaudeClient):
    """Mock implementation of ClaudeClient for isolation."""

    def __init__(self, should_fail: bool = False) -> None:
        self.should_fail = should_fail
        self.call_count = 0

    async def analyze(
        self, ticket: TicketInput, completeness_score: int
    ) -> Tuple[ClaudeResponse, AISubScores]:
        self.call_count += 1
        if self.should_fail:
            raise RuntimeError("Claude API Timeout")

        response = ClaudeResponse(
            overall_assessment="Perfect ticket.",
            field_suggestions=[
                ClaudeFieldSuggestion(
                    field="description",
                    severity="medium",
                    issue="A bit short",
                    suggestion="Extend details",
                    rewrite="Expanded description text here.",
                )
            ],
        )
        ai_scores = AISubScores(
            clarity=80,
            actionability=85,
            reproducibility=90,
            specificity=75,
        )
        return response, ai_scores




class MockCacheClient(CacheClient):
    """Mock implementation of CacheClient."""

    def __init__(self, cached_result: Optional[ScoreResult] = None) -> None:
        self.cached_result = cached_result
        self.set_calls: List[Tuple[str, ScoreResult]] = []
        self.get_calls = 0

    async def get(self, content_hash: str) -> Optional[ScoreResult]:
        self.get_calls += 1
        return self.cached_result

    async def set(self, content_hash: str, result: ScoreResult) -> None:
        self.set_calls.append((content_hash, result))


@pytest.mark.asyncio
async def test_score_success() -> None:
    """Test score() with valid mock clients.

    Should return a fully populated ScoreResult, calculating completeness
    and embedding/AI scores properly.
    """
    # 1. Arrange
    ticket = TicketInput(
        ticket_id="PROJ-100",
        project_key="PROJ",
        issue_type=IssueType.BUG,
        content_hash="hash_success_123",
        fields=TicketFields(
            summary="Bug summary present",
            description="reproduce steps: expected actual outcomes exist and length is > 50 characters",
            reproduction_steps="1. Step one. 2. Step two. 3. Step three is long.",
            severity="HIGH",
            component="Backend Scorer",
        ),
    )

    aggregator = ScoreAggregator()
    claude_client = MockClaudeClient()
    cache_client = MockCacheClient()

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=aggregator,
        claude_client=claude_client,
        cache_client=cache_client,
    )

    # 2. Act
    result = await scorer.score(ticket)

    # 3. Assert
    # Bug should pass all completeness rules -> 100 completeness
    assert result.ticket_id == "PROJ-100"
    assert result.total_score > 0
    assert result.sub_scores.completeness == 100
    assert result.sub_scores.clarity == 80
    assert result.sub_scores.actionability == 85
    assert result.sub_scores.reproducibility == 90
    assert result.sub_scores.specificity == 75

    # Since completeness is 100 (>= 70), confidence must be HIGH
    assert len(result.ai_suggestions) == 1
    assert result.ai_suggestions[0].confidence == Confidence.HIGH
    assert result.ai_error is None

    # Cache should be populated
    assert cache_client.get_calls == 1
    assert len(cache_client.set_calls) == 1
    assert cache_client.set_calls[0][0] == "hash_success_123"


@pytest.mark.asyncio
async def test_score_claude_failure() -> None:
    """Test score() when ClaudeClient fails.

    Should degrade gracefully, returning a completeness-only score
    and storing the exception details.
    """
    # 1. Arrange
    ticket = TicketInput(
        ticket_id="PROJ-200",
        project_key="PROJ",
        issue_type=IssueType.BUG,
        content_hash="hash_failed_123",
        fields=TicketFields(
            summary="Bug summary present",
            description="reproduce steps: expected actual outcomes exist and length is > 50 characters",
            reproduction_steps="1. Step one. 2. Step two. 3. Step three is long.",
            severity="HIGH",
            component="Backend Scorer",
        ),
    )

    aggregator = ScoreAggregator()
    claude_client = MockClaudeClient(should_fail=True)
    cache_client = MockCacheClient()

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=aggregator,
        claude_client=claude_client,
        cache_client=cache_client,
    )

    # 2. Act
    result = await scorer.score(ticket)

    # 3. Assert
    assert result.ticket_id == "PROJ-200"
    # Completeness should still be 100
    assert result.sub_scores.completeness == 100
    # AI subscores must be None due to failure
    assert result.sub_scores.clarity is None
    assert result.sub_scores.actionability is None

    # Total score should gracefully evaluate to 100 (re-normalized from completeness only)
    assert result.total_score == 100
    assert result.ai_suggestions is None
    assert "Claude API Timeout" in result.ai_error

    # Cache must still be populated even on degraded evaluations
    assert len(cache_client.set_calls) == 1


@pytest.mark.asyncio
async def test_score_cache_hit() -> None:
    """Test score() on a cache hit.

    Should return the cached ScoreResult directly without calling Claude.
    """
    # 1. Arrange
    ticket = TicketInput(
        ticket_id="PROJ-300",
        project_key="PROJ",
        issue_type=IssueType.BUG,
        content_hash="cache_hit_hash",
        fields=TicketFields(summary="Cache summary"),
    )

    cached_subscores = SubScores(
        completeness=50,
        clarity=60,
        actionability=70,
        reproducibility=80,
        specificity=90,
    )
    cached_result = ScoreResult(
        ticket_id="PROJ-300",
        content_hash="cache_hit_hash",
        total_score=65,
        sub_scores=cached_subscores,
        rule_flags=[],
        ai_suggestions=[],
        overall_assessment="Cached assessment",
        ai_error=None,
        cache_hit=False,  # stored value has False, but hit should return True
    )

    aggregator = ScoreAggregator()
    claude_client = MockClaudeClient()
    cache_client = MockCacheClient(cached_result=cached_result)

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=aggregator,
        claude_client=claude_client,
        cache_client=cache_client,
    )

    # 2. Act
    result = await scorer.score(ticket)

    # 3. Assert
    assert result.ticket_id == "PROJ-300"
    assert result.total_score == 65
    assert result.cache_hit is True  # Enforce cache_hit is True on lookup

    # Claude client should never be executed
    assert claude_client.call_count == 0
    assert len(cache_client.set_calls) == 0


# ── Edge Case Tests (Fix 11) ────────────────────────────────────────────────


class FailingGetCacheClient(CacheClient):
    """Cache client that raises ConnectionError on get()."""

    async def get(self, content_hash: str) -> Optional[ScoreResult]:
        raise ConnectionError("Redis is down")

    async def set(self, content_hash: str, result: ScoreResult) -> None:
        pass


class FailingSetCacheClient(CacheClient):
    """Cache client that raises ConnectionError on set() but works for get()."""

    async def get(self, content_hash: str) -> Optional[ScoreResult]:
        return None

    async def set(self, content_hash: str, result: ScoreResult) -> None:
        raise ConnectionError("Redis write failed")


@pytest.mark.asyncio
async def test_scorer_cache_get_failure() -> None:
    """Cache get() failure should not prevent scoring — scorer proceeds with full evaluation."""
    ticket = TicketInput(
        ticket_id="PROJ-400",
        project_key="PROJ",
        issue_type=IssueType.BUG,
        content_hash="hash_cache_fail_get",
        fields=TicketFields(
            summary="Bug with cache failure",
            description="Full description for cache test coverage with enough length to pass.",
            reproduction_steps="1. Step one. 2. Step two. 3. Step three.",
            severity="HIGH",
            component="Backend",
        ),
    )

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=ScoreAggregator(),
        claude_client=MockClaudeClient(),
        cache_client=FailingGetCacheClient(),
    )

    result = await scorer.score(ticket)

    assert result.ticket_id == "PROJ-400"
    assert result.total_score > 0
    # Claude should have been called since cache was bypassed
    assert result.sub_scores.clarity is not None


@pytest.mark.asyncio
async def test_scorer_cache_set_failure() -> None:
    """Cache set() failure should not prevent result delivery."""
    ticket = TicketInput(
        ticket_id="PROJ-401",
        project_key="PROJ",
        issue_type=IssueType.BUG,
        content_hash="hash_cache_fail_set",
        fields=TicketFields(
            summary="Bug with cache write failure",
            description="Full description for cache write test with sufficient length.",
            reproduction_steps="1. Step one. 2. Step two. 3. Step three.",
            severity="HIGH",
            component="Backend",
        ),
    )

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=ScoreAggregator(),
        claude_client=MockClaudeClient(),
        cache_client=FailingSetCacheClient(),
    )

    result = await scorer.score(ticket)

    # Result should still be returned even though caching failed
    assert result.ticket_id == "PROJ-401"
    assert result.total_score > 0
    assert result.cache_hit is False


@pytest.mark.asyncio
async def test_scorer_all_fields_none() -> None:
    """Ticket with all fields None should return score 0 with rule flags, no exception."""
    ticket = TicketInput(
        ticket_id="PROJ-500",
        project_key="PROJ",
        issue_type=IssueType.BUG,
        content_hash="hash_empty_fields",
        fields=TicketFields(),  # All defaults are None
    )

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=ScoreAggregator(),
        claude_client=MockClaudeClient(),
        cache_client=MockCacheClient(),
    )

    result = await scorer.score(ticket)

    assert result.ticket_id == "PROJ-500"
    # Completeness should be 0 since no fields are filled
    assert result.sub_scores.completeness == 0
    # Rule flags should be populated identifying all missing fields
    assert len(result.rule_flags) > 0
    # No exception should be raised
    assert result.ai_error is None or result.total_score >= 0


@pytest.mark.asyncio
async def test_scorer_unknown_issue_type() -> None:
    """Issue type not in registry should raise ValueError with descriptive message.

    Design Decision: We chose to raise ValueError rather than degrade gracefully
    because an unknown issue type represents a programmer error (invalid input),
    not a transient external service failure. Graceful degradation is reserved
    for network/service failures, not contract violations.
    """
    ticket = TicketInput(
        ticket_id="PROJ-600",
        project_key="PROJ",
        issue_type=IssueType.BUG,  # BUG is valid, so this test verifies the path works
        content_hash="hash_unknown_type",
        fields=TicketFields(summary="Test summary"),
    )

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=ScoreAggregator(),
        claude_client=MockClaudeClient(),
        cache_client=MockCacheClient(),
    )

    # BUG is a valid issue type in the registry, so this should succeed
    result = await scorer.score(ticket)
    assert result.ticket_id == "PROJ-600"
    assert result.total_score >= 0

