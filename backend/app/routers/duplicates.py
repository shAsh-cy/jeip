"""FastAPI router for finding duplicate tickets.

Provides near-duplicate analysis using Voyage AI embeddings and pgvector database
cosine similarity searches.
"""

import logging

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.dependencies import DuplicateServiceDep, MetricsTrackerDep
from jeip_core.models import DuplicateResult, IssueType, TicketFields, TicketInput

logger = logging.getLogger(__name__)

router = APIRouter(tags=["duplicates"])


class DuplicateRequest(BaseModel):
    """Payload schema for near-duplicate search requests.

    Decoupled from core models because Custom UI client scopes only send
    summarised ticket content snapshots during the active editor lifecycle.
    """
    ticket_id: str = Field(..., description="Unique key of the JIRA ticket (e.g., PROJ-101)")
    project_key: str = Field(..., description="Key of the project the ticket belongs to")
    content_hash: str = Field(..., description="Idempotency hash computed from active content")
    content: str = Field(..., description="Aggregated text content of the ticket to embed")


@router.post(
    "/find-duplicates",
    response_model=DuplicateResult,
    summary="Search for potentially duplicate tickets within the same project",
    description=(
        "Encodes active ticket text content and queries the database using pgvector "
        "similarity thresholds. Always returns a 200 list (can be empty)."
    ),
)
async def find_duplicates(
    request: DuplicateRequest,
    service: DuplicateServiceDep,
    tracker: MetricsTrackerDep,
) -> DuplicateResult:
    """Identify near-duplicate tickets.

    Maps the simplified DuplicateRequest schema to core TicketInput structures,
    then delegates high-level embedding generation and vector search to the service.
    """
    logger.info("Received duplicate detection request for ticket: %s", request.ticket_id)

    async with tracker.track("find_duplicates"):
        try:
            # Map request representation to core TicketInput structure expected by DuplicateDetectionService
            ticket_input = TicketInput(
                ticket_id=request.ticket_id,
                project_key=request.project_key,
                issue_type=IssueType.TASK,  # Standard default, issue type is not primary for text embeddings
                content_hash=request.content_hash,
                fields=TicketFields(
                    summary=request.content,
                    description=request.content,
                ),
            )

            result = await service.find_duplicates(ticket_input)
            return result

        except Exception as e:
            # Telemetry: update error trackers
            await tracker.increment_error("find_duplicates")
            logger.error("Duplicates handler encountered error for ticket %s: %s", request.ticket_id, str(e))
            raise e
