"""Custom exceptions for the JEIP core platform.

Ensures structured, domain-specific error handling across different boundary layers.
"""


class JEIPError(Exception):
    """Base exception class for all custom JEIP errors."""


class EmbeddingGenerationError(JEIPError):
    """Raised when Voyage AI embedding generation fails."""
