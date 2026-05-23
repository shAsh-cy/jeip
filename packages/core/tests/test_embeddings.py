"""Unit and integration tests for the JEIP embedding and similarity search layer.

Verifies database idempotency constraints, pgvector similarity filtering,
deterministic text preparation, and mock client integrations.
"""

from unittest.mock import AsyncMock, patch
import pytest
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from jeip_core.embeddings import SimilaritySearcher, VoyageEmbeddingClient
from jeip_core.models import TicketFields, DuplicateMatch
from jeip_core.models.orm import TicketEmbedding
from jeip_core.utils.exceptions import EmbeddingGenerationError


def test_prepare_text_consistency() -> None:
    """VoyageEmbeddingClient.prepare_text() must yield consistent outputs for same inputs."""
    client = VoyageEmbeddingClient(api_key="mock_key")

    fields_1 = TicketFields(
        summary="Database pool exhaustion",
        description="Fails under load.",
        acceptance_criteria="Given when then.",
    )
    fields_2 = TicketFields(
        summary="Database pool exhaustion",
        description="Fails under load.",
        acceptance_criteria="Given when then.",
    )

    # Output must be identical and deterministic
    assert client.prepare_text(fields_1) == client.prepare_text(fields_2)
    assert "Summary: Database pool" in client.prepare_text(fields_1)
    assert "Acceptance Criteria:" in client.prepare_text(fields_1)


@pytest.mark.asyncio
async def test_voyage_client_generate_mock() -> None:
    """VoyageEmbeddingClient must execute successfully using a mock API response."""
    client = VoyageEmbeddingClient(api_key="mock_key")

    mock_response = AsyncMock()
    mock_response.embeddings = [[0.05] * 1024]

    with patch.object(client._client, "embed", return_value=mock_response) as mock_embed:
        embedding = await client.generate("test ticket string")

        assert embedding == [0.05] * 1024
        mock_embed.assert_called_once_with(["test ticket string"], model="voyage-3-lite")


@pytest.mark.asyncio
async def test_voyage_client_generate_failure() -> None:
    """VoyageEmbeddingClient must raise EmbeddingGenerationError on API failure."""
    client = VoyageEmbeddingClient(api_key="mock_key")

    with patch.object(client._client, "embed", side_effect=Exception("API limit exceeded")):
        with pytest.raises(EmbeddingGenerationError) as exc_info:
            await client.generate("test ticket string")

        assert "Voyage AI API request failed" in str(exc_info.value)


@pytest.mark.asyncio
async def test_similarity_searcher_store_idempotent(db_session: AsyncSession) -> None:
    """SimilaritySearcher.store() must enforce idempotency at the database layer."""
    searcher = SimilaritySearcher(db_session)
    embedding = [0.1] * 1024
    content_hash = "unique_hash_idempotency_store_test"

    # Act: execute store twice with the same content_hash
    await searcher.store(
        ticket_id="PROJ-901",
        project_key="PROJ",
        content_hash=content_hash,
        embedding=embedding,
    )
    await searcher.store(
        ticket_id="PROJ-901",
        project_key="PROJ",
        content_hash=content_hash,
        embedding=embedding,
    )

    # Assert: query db directly to count records with this content_hash
    stmt = select(func.count(TicketEmbedding.id)).where(TicketEmbedding.content_hash == content_hash)
    result = await db_session.execute(stmt)
    count = result.scalar()

    assert count == 1


@pytest.mark.asyncio
async def test_similarity_searcher_find_similar_no_results(db_session: AsyncSession) -> None:
    """SimilaritySearcher.find_similar() must filter results below threshold and exclude self."""
    searcher = SimilaritySearcher(db_session)
    embedding = [0.8] * 1024

    # Execute search with extremely high threshold (99%), expecting empty list
    results = await searcher.find_similar(
        embedding=embedding,
        project_key="PROJ",
        exclude_ticket_id="PROJ-901",
        threshold=99.0,
        limit=5,
    )

    assert results == []
