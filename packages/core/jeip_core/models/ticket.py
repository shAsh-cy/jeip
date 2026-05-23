"""Domain models for Jira tickets.

This module provides the Pydantic data structures representing ticket data
exchanged across various layers of the platform (FastAPI routes, scoring, rules).
It applies the Interface Segregation Principle to decouple presentation/validation
from storage (ORM) concerns.
"""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class IssueType(str, Enum):
    """Supported Jira issue types.

    Using str as a mixin so that the Enum inherits string behaviors and serializes
    cleanly to standard JSON strings.
    """
    BUG = "BUG"
    STORY = "STORY"
    TASK = "TASK"
    EPIC = "EPIC"

    def __str__(self) -> str:
        return self.value


class TicketFields(BaseModel):
    """Individual field values parsed from a Jira ticket.

    All fields are Optional[str] with None defaults to support partial tickets,
    sparse payloads, or custom fields that might not be filled out in Jira.
    """
    summary: Optional[str] = None
    description: Optional[str] = None
    reproduction_steps: Optional[str] = None
    severity: Optional[str] = None
    component: Optional[str] = None
    acceptance_criteria: Optional[str] = None
    story_points: Optional[str] = None
    assignee: Optional[str] = None


class TicketInput(BaseModel):
    """Consolidated input payload for ticket analysis.

    Represents the schema validated at the API boundary before score calculation.
    """
    ticket_id: str = Field(..., description="Unique key of the JIRA ticket (e.g., PROJ-101)")
    project_key: str = Field(..., description="Key of the project the ticket belongs to")
    issue_type: IssueType = Field(..., description="The type of Jira issue")
    content_hash: str = Field(..., description="Idempotency content hash computed from the fields")
    fields: TicketFields = Field(..., description="Parsed field key-value mappings")
