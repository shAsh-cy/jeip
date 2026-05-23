"""Public domain models for the Jira Engineering Intelligence Platform (JEIP).

This module re-exports all Pydantic schemas and enums used as contracts
between the presentation (FastAPI/Custom UI), services, and data layers.
"""

from jeip_core.models.analytics import (
    AnalyticsResult,
    CommonFailure,
    ScoreDistribution,
    WeeklyTrendPoint,
)
from jeip_core.models.duplicate import DuplicateMatch, DuplicateResult
from jeip_core.models.score import RuleFlag, ScoreResult, SubScores
from jeip_core.models.suggestion import (
    AISuggestion,
    ClaudeFieldSuggestion,
    ClaudeResponse,
    Confidence,
    Severity,
)
from jeip_core.models.ticket import IssueType, TicketFields, TicketInput

__all__ = [
    # Tickets
    "IssueType",
    "TicketFields",
    "TicketInput",
    # Scores
    "Severity",
    "RuleFlag",
    "SubScores",
    "ScoreResult",
    # Suggestions
    "Confidence",
    "AISuggestion",
    "ClaudeFieldSuggestion",
    "ClaudeResponse",
    # Duplicates
    "DuplicateMatch",
    "DuplicateResult",
    # Analytics
    "ScoreDistribution",
    "WeeklyTrendPoint",
    "CommonFailure",
    "AnalyticsResult",
]
