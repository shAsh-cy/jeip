"""FastAPI router for Jira ticket scoring.

Provides thin handlers for ticket quality scoring, delegating the rules engine
orchestration and LLM calls to the underlying jeip_core package and Scorer service.
"""

import logging

from fastapi import APIRouter

from app.dependencies import MetricsTrackerDep, ScorerDep
from jeip_core.models import ScoreResult, TicketInput

logger = logging.getLogger(__name__)

router = APIRouter(tags=["scoring"])


@router.post(
    "/score-ticket",
    response_model=ScoreResult,
    summary="Evaluate quality scores and AI recommendations for a Jira ticket",
    description=(
        "Executes deterministic completeness rules and invokes asynchronous LLM critique "
        "to compute a composite quality score between 0 and 100. Yields cached outputs "
        "if content has not changed."
    ),
)
async def score_ticket(
    ticket: TicketInput,
    scorer: ScorerDep,
    tracker: MetricsTrackerDep,
) -> ScoreResult:
    """Evaluate and score a ticket snapshot.

    Satisfies SRP by acting purely as an orchestration boundary:
    1. Tracks execution duration and counts using the in-memory MetricsTracker.
    2. Invokes TicketScorer.score() to coordinate the scoring steps.
    3. Leverages global exception handlers to clean up internal server failures.
    """
    logger.info("Received scoring request for ticket: %s", ticket.ticket_id)

    async with tracker.track("score_ticket"):
        try:
            result = await scorer.score(ticket)

            # Record caching telemetry based on execution flow
            if result.cache_hit:
                await tracker.increment_cache_hit()
            else:
                await tracker.increment_cache_miss()

            return result

        except Exception as e:
            # Telemetry: increment error counters before raising to global middleware sanitiser
            await tracker.increment_error("score_ticket")
            logger.error("Scoring handler encountered error for ticket %s: %s", ticket.ticket_id, str(e))
            raise e
