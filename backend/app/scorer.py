"""Ticket scoring orchestration layer.

Coordinates the rule engine, semantic cache checks, and asynchronous external
AI recommendations to compile a unified, graceful, and highly defensible
ScoreResult.
"""

import logging
from abc import ABC, abstractmethod
from typing import Optional, List, Tuple

from jeip_core.models import (
    AISuggestion,
    Confidence,
    IssueType,
    RuleFlag,
    ScoreResult,
    Severity,
    SubScores,
    TicketFields,
    TicketInput,
)
from jeip_core.models.suggestion import ClaudeResponse
from jeip_core.rules import RuleChecker, RuleCheckerRegistry, RuleResult
from jeip_core.scoring import ScoreAggregator, derive_confidence
from jeip_core.scoring.aggregator import AISubScores

logger = logging.getLogger(__name__)


class ClaudeClient(ABC):
    """Abstract interface for the Anthropic Claude LLM client.

    Guarantees that the scoring orchestrator depends on interfaces rather than
    concrete API calls (Dependency Inversion).
    """

    @abstractmethod
    async def analyze(
        self,
        ticket: TicketInput,
        completeness_score: int,
    ) -> Tuple[ClaudeResponse, AISubScores]:
        """Call Claude asynchronously and return structured critique and quality metrics.

        Args:
            ticket: The TicketInput payload containing ticket summary and descriptions.
            completeness_score: The completeness score computed by the rule engine.

        Returns:
            A tuple of (ClaudeResponse, AISubScores).
        """
        pass


class EmbeddingClient(ABC):
    """Abstract interface for generating Voyage AI semantic embeddings."""

    @abstractmethod
    async def get_embedding(self, text: str) -> List[float]:
        """Compute the semantic embedding vector for duplicate ticket detection.

        Args:
            text: Text content to embed.

        Returns:
            A list of floats representing the embedding vector.
        """
        pass


class CacheClient(ABC):
    """Abstract interface for semantic/idempotency caching (Redis)."""

    @abstractmethod
    async def get(self, content_hash: str) -> Optional[ScoreResult]:
        """Retrieve a cached ScoreResult by content_hash.

        Args:
            content_hash: The idempotency hash of the ticket contents.

        Returns:
            The cached ScoreResult if hit, otherwise None.
        """
        pass

    @abstractmethod
    async def set(self, content_hash: str, result: ScoreResult) -> None:
        """Cache a ScoreResult indexed by content_hash.

        Args:
            content_hash: The idempotency hash of the ticket contents.
            result: The completed ScoreResult to cache.
        """
        pass


class TicketScorer:
    """The central orchestrator of the JEIP ticket analysis lifecycle.

    Maintains zero internal business logic; instead, it orchestrates the rule engine,
    Claude client, score aggregator, and caching boundary layers.
    """

    def __init__(
        self,
        registry: RuleCheckerRegistry,
        aggregator: ScoreAggregator,
        claude_client: ClaudeClient,
        cache_client: CacheClient,
    ) -> None:
        """Initialise the scorer with concrete or mocked dependencies.

        EmbeddingClient was removed from this constructor because the scorer
        does not generate embeddings — that responsibility belongs to the
        DuplicateDetectionService (Single Responsibility Principle).

        Args:
            registry: The registry mapping IssueTypes to RuleCheckers.
            aggregator: The score aggregator executing composite math.
            claude_client: Asynchronous LLM client.
            cache_client: Asynchronous caching client.
        """
        self.registry = registry
        self.aggregator = aggregator
        self.claude_client = claude_client
        self.cache_client = cache_client

    async def score(self, ticket: TicketInput) -> ScoreResult:
        """Evaluate a ticket through the unified quality engine.

        Reads like a clean, procedural list of operations, delegating details
        to distinct private methods to respect SRP.

        Args:
            ticket: The raw ticket input to evaluate.

        Returns:
            The complete validation and quality evaluation result.
        """
        # Step 1: Check cache by content_hash
        cached_result = await self._check_cache(ticket.content_hash)
        if cached_result is not None:
            return cached_result

        # Step 2: Retrieve the appropriate issue type RuleChecker
        checker = self._get_checker(ticket.issue_type)

        # Step 3: Run completeness checks synchronously
        rule_results = self._run_rules(checker, ticket.fields)

        # Step 4: Compute completeness sub-score
        completeness_score = self._compute_completeness(checker, rule_results)

        # Step 5: Derive confidence levels
        confidence = self._derive_confidence(completeness_score)

        # Step 6 & 7: Call Claude asynchronously and parse with fallback
        claude_data, ai_error = await self._call_claude_safe(ticket, completeness_score)

        # Step 8: Aggregate sub-scores
        ai_sub_scores = claude_data[1] if claude_data else None
        sub_scores = self._aggregate_scores(rule_results, ai_sub_scores)

        # Step 9: Compute composite total score
        total_score = self._compute_total(sub_scores)

        # Step 10: Assemble suggestions and RuleFlags
        rule_flags = self._assemble_rule_flags(rule_results)
        claude_response = claude_data[0] if claude_data else None
        ai_suggestions = self._assemble_suggestions(claude_response, confidence)

        # Step 11: Assemble result and cache it
        score_result = self._assemble_result(
            ticket=ticket,
            total_score=total_score,
            sub_scores=sub_scores,
            rule_flags=rule_flags,
            ai_suggestions=ai_suggestions,
            ai_error=ai_error,
            cache_hit=False,
        )

        await self._cache_result(ticket.content_hash, score_result)
        return score_result

    # ── Private Orchestration Delegations ──────────────────────────────────────

    async def _check_cache(self, content_hash: str) -> Optional[ScoreResult]:
        """Query cache layer, updating cache_hit Context if found."""
        try:
            cached = await self.cache_client.get(content_hash)
            if cached is not None:
                # Update copy to represent a cache hit on retrieve
                return ScoreResult(
                    ticket_id=cached.ticket_id,
                    content_hash=cached.content_hash,
                    total_score=cached.total_score,
                    sub_scores=cached.sub_scores,
                    rule_flags=cached.rule_flags,
                    ai_suggestions=cached.ai_suggestions,
                    overall_assessment=cached.overall_assessment,
                    ai_error=cached.ai_error,
                    cache_hit=True,
                )
        except Exception as e:
            logger.warning("Cache lookup failed for hash %s: %s", content_hash, str(e))
        return None

    def _get_checker(self, issue_type: IssueType) -> RuleChecker:
        """Fetch the registered RuleChecker for this issue type."""
        return self.registry.get(issue_type)

    def _run_rules(self, checker: RuleChecker, fields: TicketFields) -> List[RuleResult]:
        """Execute completeness rule validations synchronously."""
        return checker.check(fields)

    def _compute_completeness(self, checker: RuleChecker, rule_results: List[RuleResult]) -> int:
        """Compute the weighted completeness sub-score."""
        return checker.compute_completeness_score(rule_results)

    def _derive_confidence(self, completeness_score: int) -> Confidence:
        """Calculate LLM recommendation confidence from completeness context."""
        return derive_confidence(completeness_score)

    async def _call_claude_safe(
        self,
        ticket: TicketInput,
        completeness_score: int,
    ) -> Tuple[Optional[Tuple[ClaudeResponse, AISubScores]], Optional[str]]:
        """Interact with Claude asynchronously, isolating exceptions to protect runtime.

        Graceful Degradation Design:
        - If Claude times out or raises an API exception, we return None with the error details.
        - The score aggregation layer receives None for AI sub-scores and falls back to
          completeness-only scoring rather than throwing an internal 500 error to users.
        """
        try:
            response, sub_scores = await self.claude_client.analyze(ticket, completeness_score)
            return (response, sub_scores), None
        except Exception as e:
            return None, f"AI analysis degraded: {str(e)}"

    def _aggregate_scores(
        self,
        rule_results: List[RuleResult],
        ai_sub_scores: Optional[AISubScores],
    ) -> SubScores:
        """Compile completeness rules and AI metrics into SubScores."""
        return self.aggregator.aggregate(rule_results, ai_sub_scores)

    def _compute_total(self, sub_scores: SubScores) -> int:
        """Calculate final composite score."""
        return self.aggregator.compute_total(sub_scores)

    def _assemble_rule_flags(self, rule_results: List[RuleResult]) -> List[RuleFlag]:
        """Convert failed rule checks into descriptive RuleFlags for UI rendering."""
        flags = []
        for r in rule_results:
            if not r.passed:
                severity = Severity.MEDIUM
                if r.weight >= 0.25:
                    severity = Severity.HIGH
                elif r.weight <= 0.10:
                    severity = Severity.LOW

                flags.append(
                    RuleFlag(
                        field=r.field_name,
                        severity=severity,
                        message=r.message or f"Rule violation detected in {r.field_name}",
                    )
                )
        return flags

    def _assemble_suggestions(
        self,
        response: Optional[ClaudeResponse],
        confidence: Confidence,
    ) -> Optional[List[AISuggestion]]:
        """Map raw Claude suggestions to public client AISuggestions with confidence."""
        if response is None:
            return None

        suggestions = []
        for sug in response.field_suggestions:
            # Map raw severity strings safely to our strict Severity enum
            try:
                severity = Severity(sug.severity.upper())
            except ValueError:
                severity = Severity.MEDIUM

            suggestions.append(
                AISuggestion(
                    field=sug.field,
                    severity=severity,
                    confidence=confidence,
                    issue=sug.issue,
                    suggestion=sug.suggestion,
                    rewrite=sug.rewrite,
                )
            )
        return suggestions

    def _assemble_result(
        self,
        ticket: TicketInput,
        total_score: int,
        sub_scores: SubScores,
        rule_flags: List[RuleFlag],
        ai_suggestions: Optional[List[AISuggestion]],
        ai_error: Optional[str],
        cache_hit: bool,
    ) -> ScoreResult:
        """Build the final immutable ScoreResult schema."""
        return ScoreResult(
            ticket_id=ticket.ticket_id,
            content_hash=ticket.content_hash,
            total_score=total_score,
            sub_scores=sub_scores,
            rule_flags=rule_flags,
            ai_suggestions=ai_suggestions,
            overall_assessment="Ticket review completed successfully." if ai_error is None else "Ticket completeness reviewed; AI suggestions degraded.",
            ai_error=ai_error,
            cache_hit=cache_hit,
        )

    async def _cache_result(self, content_hash: str, result: ScoreResult) -> None:
        """Cache score outputs to save API quota and speed up repeated page visits."""
        try:
            await self.cache_client.set(content_hash, result)
        except Exception as e:
            logger.warning("Cache write failed for hash %s: %s", content_hash, str(e))
