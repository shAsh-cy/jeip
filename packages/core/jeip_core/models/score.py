"""Domain models for ticket scoring results.

Defines Pydantic models for structured ticket evaluation metrics, rule failures,
and the final score result. Validates score boundaries (0-100) at runtime.
"""

from typing import Optional, List
from pydantic import BaseModel, Field

from jeip_core.models.suggestion import Severity, AISuggestion


class RuleFlag(BaseModel):
    """A specific rule violation flagged during deterministic evaluation.

    Encapsulates what field was affected, how severe it is, and a helpful error message.
    """
    field: str = Field(..., description="The ticket field name that triggered the flag")
    severity: Severity = Field(..., description="Severity level of the rule violation")
    message: str = Field(..., description="Description of the rule violation and how to fix it")


class SubScores(BaseModel):
    """Categorized quality dimensions of a ticket.

    Completeness is deterministic (derived from rule checks). Clarity, Actionability,
    Reproducibility, and Specificity are evaluated via LLM analysis and are nullable
    to facilitate graceful degradation if the AI service fails.
    """
    completeness: int = Field(..., ge=0, le=100, description="Completeness score based on required fields")
    clarity: Optional[int] = Field(None, ge=0, le=100, description="Clarity score based on readability")
    actionability: Optional[int] = Field(None, ge=0, le=100, description="Actionability of instructions")
    reproducibility: Optional[int] = Field(None, ge=0, le=100, description="Reproducibility of steps")
    specificity: Optional[int] = Field(None, ge=0, le=100, description="Specificity of technical context")


class ScoreResult(BaseModel):
    """Complete evaluation report for a given ticket content snapshot."""
    ticket_id: str = Field(..., description="Unique key of the JIRA ticket")
    content_hash: str = Field(..., description="Content hash of the evaluated ticket fields")
    total_score: int = Field(..., ge=0, le=100, description="Weighted composite score")
    sub_scores: SubScores = Field(..., description="Categorized sub-scores")
    rule_flags: List[RuleFlag] = Field(default_factory=list, description="List of rule failures")
    ai_suggestions: Optional[List[AISuggestion]] = Field(None, description="Detailed rewrite suggestions from AI")
    overall_assessment: Optional[str] = Field(None, description="High-level text summary of the ticket's quality")
    ai_error: Optional[str] = Field(None, description="Details of any AI service failure during evaluation")
    cache_hit: bool = Field(..., description="Whether this result was retrieved from Redis cache")
