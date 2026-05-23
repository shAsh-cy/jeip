"""Domain models for duplicate ticket detection.

Provides schemas for reporting vector similarity matches between tickets,
supporting near-duplicate checks in the ingestion pipeline.
"""

from typing import List
from pydantic import BaseModel, Field


class DuplicateMatch(BaseModel):
    """A reference to a potentially duplicate JIRA ticket.

    Represents a single match from the vector database.
    """
    ticket_key: str = Field(..., description="Jira ticket key (e.g., PROJ-123)")
    title: str = Field(..., description="Title/summary of the duplicate ticket")
    similarity: int = Field(..., ge=0, le=100, description="Similarity score as percentage (0-100)")
    issue_type: str = Field(..., description="Type of the duplicate issue")
    created: str = Field(..., description="Formatted ISO timestamp of the creation date")


class DuplicateResult(BaseModel):
    """Response payload for duplicate search results.

    Enforces that duplicates is never None, always a list (potentially empty).
    """
    duplicates: List[DuplicateMatch] = Field(
        default_factory=list,
        description="List of detected duplicate tickets, ordered by similarity descending"
    )
