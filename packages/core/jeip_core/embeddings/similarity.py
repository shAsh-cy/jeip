"""pgvector similarity searcher and DB persistence layer.

Executes high-performance cosine similarity queries over ticket embeddings and enforces
idempotency rules when writing new vector data.
"""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from jeip_core.models import DuplicateMatch
from jeip_core.models.orm import TicketEmbedding, ScoreRecord


class SimilaritySearcher:
    """Handles high-performance vector search operations and database persistence.

    Enforces Single Responsibility: solely manages database connections, ORM
    interactions, and SQL similarity math.
    """

    def __init__(self, session: AsyncSession) -> None:
        """Initialise with an active async database session.

        Args:
            session: An active SQLAlchemy AsyncSession instance.
        """
        self.session = session

    async def get_by_hash(self, content_hash: str) -> Optional[List[float]]:
        """Retrieve the vector embedding for a ticket by its content_hash if it exists.

        Args:
            content_hash: The unique idempotency content hash.

        Returns:
            The raw float list representing the embedding, or None if not found.
        """
        stmt = select(TicketEmbedding.embedding).where(TicketEmbedding.content_hash == content_hash)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def store(
        self,
        ticket_id: str,
        project_key: str,
        content_hash: str,
        embedding: List[float],
    ) -> None:
        """Store a ticket's embedding vector in the database idempotently.

        Checking content_hash uniqueness before committing prevents database unique-constraint
        violations and saves PostgreSQL index re-evaluation cycles.

        Args:
            ticket_id: Unique key of the target ticket.
            project_key: Project identifier.
            content_hash: The idempotency hash.
            embedding: Raw float vector list.
        """
        # Idempotency Check: check if content_hash already exists
        existing_embedding = await self.get_by_hash(content_hash)
        if existing_embedding is not None:
            return

        new_record = TicketEmbedding(
            ticket_id=ticket_id,
            project_key=project_key,
            content_hash=content_hash,
            embedding=embedding,
        )
        self.session.add(new_record)
        await self.session.flush()

    async def find_similar(
        self,
        embedding: List[float],
        project_key: str,
        exclude_ticket_id: str,
        threshold: float,
        limit: int = 5,
    ) -> List[DuplicateMatch]:
        """Perform a pgvector cosine similarity search over existing ticket embeddings.

        Query Logic:
        - pgvector <=> operator computes Cosine Distance (1 - Cosine Similarity).
        - Direct distance check ensures index usage for maximum performance.
        - Joins with ScoreRecord to fetch additional meta context (issue_type, created_at)
          for final UI rendering.

        Args:
            embedding: The search query embedding vector.
            project_key: Restrict search within this project only.
            exclude_ticket_id: Exclude this specific ticket (avoid self-matching).
            threshold: Minimum similarity percentage threshold (0.0 to 100.0).
            limit: Maximum ranked matches to return.

        Returns:
            A list of ranked DuplicateMatch domain objects.
        """
        # distance = (1 - cosine_similarity). <=> operator computes this.
        distance_col = TicketEmbedding.embedding.cosine_distance(embedding).label("distance")

        # Compile the select query, outer joining with ScoreRecord to pull meta details
        stmt = (
            select(
                TicketEmbedding.ticket_id,
                ScoreRecord.issue_type,
                ScoreRecord.created_at,
                distance_col,
            )
            .outerjoin(ScoreRecord, TicketEmbedding.ticket_id == ScoreRecord.ticket_id)
            .where(TicketEmbedding.project_key == project_key)
            .where(TicketEmbedding.ticket_id != exclude_ticket_id)
            .order_by("distance")
            .limit(limit * 2)  # Over-fetch slightly to allow threshold pruning
        )

        result = await self.session.execute(stmt)
        matches = []

        for row in result.all():
            ticket_id, issue_type, created_at, distance = row
            # Calculate cosine similarity percentage (0-100)
            similarity = int(round((1.0 - distance) * 100))

            if similarity >= threshold:
                matches.append(
                    DuplicateMatch(
                        ticket_key=ticket_id,
                        title=f"Ticket {ticket_id}",
                        similarity=similarity,
                        issue_type=issue_type or "Unknown",
                        created=created_at.isoformat() if created_at else "Unknown",
                    )
                )

        # Slice results to respect the requested limit constraint
        return matches[:limit]
