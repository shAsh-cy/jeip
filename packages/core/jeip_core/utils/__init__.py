"""JEIP Platform Utilities.

Re-exports custom exception classes for platform-wide usage.
"""

from jeip_core.utils.exceptions import EmbeddingGenerationError, JEIPError

__all__ = [
    "JEIPError",
    "EmbeddingGenerationError",
]
