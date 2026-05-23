"""Voyage AI embedding client integration layer.

Provides asynchronous vector embedding generation and deterministic text preparation
for duplicate ticket detection using pgvector.
"""

import voyageai

from jeip_core.models import TicketFields
from jeip_core.utils.exceptions import EmbeddingGenerationError


class VoyageEmbeddingClient:
    """Async execution client for generating Voyage AI text embeddings.

    Applying SOLID Single Responsibility: solely responsible for converting ticket
    fields to canonical representations and invoking the external Voyage API.
    """

    def __init__(self, api_key: str, model_name: str = "voyage-3-lite") -> None:
        """Initialise the embedding client with swapable API credentials and model versions.

        Args:
            api_key: The Voyage AI authentication key.
            model_name: The Voyage model identifier (default: voyage-3-lite).
        """
        self.api_key = api_key
        self.model_name = model_name
        self._client = voyageai.AsyncClient(api_key=api_key)

    async def generate(self, text: str) -> list[float]:
        """Request a high-dimensional vector embedding for a block of text asynchronously.

        Args:
            text: The prepared ticket text to embed.

        Returns:
            A list of floats representing the embedding vector.

        Raises:
            EmbeddingGenerationError: If the Voyage API call fails or times out.
        """
        try:
            # Voyage AI expects a list of text blocks. We pass a single text block in a list.
            response = await self._client.embed([text], model=self.model_name)
            if not response.embeddings:
                raise ValueError("Voyage AI API returned an empty embeddings list.")
            return response.embeddings[0]
        except Exception as e:
            raise EmbeddingGenerationError(f"Voyage AI API request failed: {str(e)}") from e

    async def get_embedding(self, text: str) -> list[float]:
        """Conforms to the abstract backend.app.scorer.EmbeddingClient interface.

        Args:
            text: Context text to embed.

        Returns:
            A list of floats representing the embedding vector.
        """
        return await self.generate(text)

    def prepare_text(self, fields: TicketFields) -> str:
        """Concatenate primary ticket fields into a deterministic, canonical text string.

        This format is the single source of truth for both storing embeddings
        and performing vector similarity lookups, ensuring identical vector mappings.

        Args:
            fields: Parsed ticket field context.

        Returns:
            A cleaned canonical text representation.
        """
        parts = []
        if fields.summary:
            parts.append(f"Summary: {fields.summary.strip()}")
        if fields.description:
            parts.append(f"Description: {fields.description.strip()}")
        if fields.acceptance_criteria:
            parts.append(f"Acceptance Criteria: {fields.acceptance_criteria.strip()}")

        # Join fields with a distinct, standard separator
        return "\n\n---\n\n".join(parts)
