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
from app.scorer import CacheClient, ClaudeClient, EmbeddingClient, TicketScorer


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


class MockEmbeddingClient(EmbeddingClient):
    """Mock implementation of EmbeddingClient."""

    async def get_embedding(self, text: str) -> List[float]:
        return [0.1] * 1024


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
    embedding_client = MockEmbeddingClient()
    cache_client = MockCacheClient()

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=aggregator,
        claude_client=claude_client,
        embedding_client=embedding_client,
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
    embedding_client = MockEmbeddingClient()
    cache_client = MockCacheClient()

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=aggregator,
        claude_client=claude_client,
        embedding_client=embedding_client,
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
    embedding_client = MockEmbeddingClient()
    cache_client = MockCacheClient(cached_result=cached_result)

    scorer = TicketScorer(
        registry=core_registry,
        aggregator=aggregator,
        claude_client=claude_client,
        embedding_client=embedding_client,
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
