"""Domain models for platform quality analytics.

These models define the contracts for project-level reporting, including score
distributions, time-series weekly trends, and aggregate rule failure rates.
"""

from typing import List
from pydantic import BaseModel, Field


class ScoreDistribution(BaseModel):
    """Frequency of tickets falling within specific score ranges."""
    range_0_20: int = Field(default=0, ge=0, description="Tickets scoring 0-20")
    range_21_40: int = Field(default=0, ge=0, description="Tickets scoring 21-40")
    range_41_60: int = Field(default=0, ge=0, description="Tickets scoring 41-60")
    range_61_80: int = Field(default=0, ge=0, description="Tickets scoring 61-80")
    range_81_100: int = Field(default=0, ge=0, description="Tickets scoring 81-100")


class WeeklyTrendPoint(BaseModel):
    """A single data point representing a week's average quality score."""
    week_start: str = Field(..., description="Start date of the week in ISO format (YYYY-MM-DD)")
    average_score: float = Field(..., ge=0.0, le=100.0, description="Average composite score for the week")
    ticket_count: int = Field(..., ge=0, description="Number of tickets evaluated in this week")


class CommonFailure(BaseModel):
    """Aggregate metric representing a frequently occurring rule failure."""
    field_name: str = Field(..., description="The ticket field name where the failure occurred")
    failure_type: str = Field(..., description="The type/rule code of the failure")
    count: int = Field(..., ge=0, description="Number of times this failure occurred")
    percentage: float = Field(..., ge=0.0, le=100.0, description="Percentage of evaluated tickets with this failure")


class AnalyticsResult(BaseModel):
    """Aggregated quality metrics for the engineering team dashboard."""
    project_key: str = Field(..., description="Jira project key this analytics report covers")
    total_tickets_evaluated: int = Field(..., ge=0, description="Total number of evaluated tickets")
    average_score: float = Field(..., ge=0.0, le=100.0, description="Average composite quality score")
    score_distribution: ScoreDistribution = Field(..., description="Distribution of ticket quality tiers")
    weekly_trend: List[WeeklyTrendPoint] = Field(default_factory=list, description="Weekly score history points")
    common_failures: List[CommonFailure] = Field(default_factory=list, description="Top occurring rule violations")
