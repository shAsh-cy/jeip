"""JEIP Embedding and Similarity Search Package.

Re-exports VoyageEmbeddingClient and SimilaritySearcher.
"""

from jeip_core.embeddings.client import VoyageEmbeddingClient
from jeip_core.embeddings.similarity import SimilaritySearcher

__all__ = [
    "VoyageEmbeddingClient",
    "SimilaritySearcher",
]
