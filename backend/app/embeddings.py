"""Backend duplicate detection service.

Orchestrates the lifecycle of preparing canonical ticket text, querying or generating
vector embeddings, storing vectors idempotently, and running pgvector similarity searches.
"""

import logging

from jeip_core.embeddings import SimilaritySearcher, VoyageEmbeddingClient
from jeip_core.models import DuplicateResult, TicketInput

logger = logging.getLogger(__name__)


class DuplicateDetectionService:
    """Orchestrates duplicate detection using Voyage AI and pgvector search.

    Satisfies Single Responsibility: solely coordinates high-level vector creation
    and similarity retrieval workflows, delegating specific sub-tasks to clients.
    """

    def __init__(
        self,
        client: VoyageEmbeddingClient,
        searcher: SimilaritySearcher,
    ) -> None:
        """Initialise the service with concrete or mocked clients.

        Args:
            client: The Voyage embedding client.
            searcher: Similarity search and database persistence client.
        """
        self.client = client
        self.searcher = searcher

    async def find_duplicates(self, ticket: TicketInput) -> DuplicateResult:
        """Analyze a ticket and find potentially duplicate tickets within the same project.

        Graceful Degradation Design:
        - If Voyage AI is offline or the database connection is interrupted,
          we catch the exception, log the telemetry, and return a DuplicateResult
          with an empty list. This ensures the ingestion pipeline continues running.

        Args:
            ticket: The TicketInput payload to analyze.

        Returns:
            A DuplicateResult object (always contains a list, never null/None).
        """
        try:
            # 1. Prepare deterministic, canonical text representation of ticket fields
            text = self.client.prepare_text(ticket.fields)

            # 2. Check if the embedding vector already exists in the database
            embedding = await self.searcher.get_by_hash(ticket.content_hash)

            # 3. If not cached in DB, generate embedding via Voyage AI
            if embedding is None:
                embedding = await self.client.generate(text)

                # 4. Persist the vector embedding idempotently
                await self.searcher.store(
                    ticket_id=ticket.ticket_id,
                    project_key=ticket.project_key,
                    content_hash=ticket.content_hash,
                    embedding=embedding,
                )

            # 5. Execute pgvector cosine similarity search (default threshold: 70.0%, limit: 5)
            duplicates = await self.searcher.find_similar(
                embedding=embedding,
                project_key=ticket.project_key,
                exclude_ticket_id=ticket.ticket_id,
                threshold=70.0,
                limit=5,
            )

            # 6. Return standard list
            return DuplicateResult(duplicates=duplicates)

        except Exception as e:
            logger.error(
                "Duplicate detection workflow failed for ticket %s. Gracefully degrading. Error: %s",
                ticket.ticket_id,
                str(e),
            )
            # Gracefully degrade: return empty list on any failure
            return DuplicateResult(duplicates=[])
