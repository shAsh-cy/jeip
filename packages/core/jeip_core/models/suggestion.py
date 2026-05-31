"""Domain models for AI suggestions and external LLM contracts.

This module differentiates between the raw data structures returned by the LLM
(ClaudeResponse, ClaudeFieldSuggestion) and the enriched, confidence-scored suggestions
returned by the JEIP API (AISuggestion).

Design Rationale:
- ClaudeResponse represents the exact structured payload returned by the Claude API.
  It is optimized for LLM prompting and schema enforcement (via json_mode or tool use).
- AISuggestion is the client-facing presentation model. It includes an additional
  'confidence' rating computed server-side by the JEIP engine based on rule matches,
  historical correctness, and prompt certainty.
- Separating these schemas respects the SOLID Single Responsibility and Interface
  Segregation principles, preventing LLM interface requirements from dictating public API contracts.
"""

from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, Field


class Severity(str, Enum):
    """Severity levels indicating the impact of a ticket quality issue."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Confidence(str, Enum):
    """Server-side confidence rating for AI-generated recommendations."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class AISuggestion(BaseModel):
    """Enriched, client-facing suggestion for improving a ticket field.

    Includes a server-calculated confidence rating alongside the suggested rewrite.
    """
    field: str = Field(..., description="The name of the ticket field (e.g., description)")
    severity: Severity = Field(..., description="Severity of the identified quality issue")
    confidence: Confidence = Field(..., description="Calculated confidence level of the suggestion")
    issue: str = Field(..., description="Explanation of the quality issue in the text")
    suggestion: str = Field(..., description="Actionable suggestion on how to improve it")
    rewrite: Optional[str] = Field(None, description="A concrete suggested rewrite of the field content")


class ClaudeFieldSuggestion(BaseModel):
    """Raw suggestion structure emitted by Claude for a specific field.

    Matches the exact schema defined in the Claude system prompts.
    """
    field: str = Field(..., description="The ticket field name")
    # severity is typed as str, not Severity enum, because Claude returns
    # raw strings and capitalisation varies (e.g. "High", "high", "HIGH").
    # Conversion to the Severity enum happens in prompts/parser.py after
    # validation, preventing the entire response from being rejected due
    # to a single field's capitalisation mismatch.
    severity: str = Field(..., description="Suggested severity (usually high, medium, low as raw string)")
    issue: str = Field(..., description="Description of the issue")
    suggestion: str = Field(..., description="Suggested improvement")
    rewrite: Optional[str] = Field(None, description="Suggested rewrite block")


class ClaudeResponse(BaseModel):
    """Top-level structured JSON response returned by the Claude LLM.

    Used directly as a validation contract for Anthropic API response parsing.
    """
    overall_assessment: str = Field(..., description="Overall quality assessment of the ticket")
    clarity: Optional[int] = Field(None, ge=0, le=100, description="Clarity subscore")
    actionability: Optional[int] = Field(None, ge=0, le=100, description="Actionability subscore")
    reproducibility: Optional[int] = Field(None, ge=0, le=100, description="Reproducibility subscore")
    specificity: Optional[int] = Field(None, ge=0, le=100, description="Specificity subscore")
    field_suggestions: List[ClaudeFieldSuggestion] = Field(
        default_factory=list,
        description="Structured suggestions for specific fields"
    )
