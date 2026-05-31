"""Integration tests for FastAPI route handlers and security middleware.

Uses httpx.AsyncClient to execute requests against the FastAPI app stack,
validating JWT authentication perimeters, rate-limiting, and Pydantic schemas.
"""

from typing import Dict, List, Tuple
import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.config import Settings, get_settings
from app.dependencies import (
    get_analytics_service,
    get_duplicate_service,
    get_scorer,
)
from app.main import create_app
from app.scorer import TicketScorer
from app.embeddings import DuplicateDetectionService
from jeip_core.models import (
    AISuggestion,
    AnalyticsResult,
    Confidence,
    DuplicateMatch,
    DuplicateResult,
    IssueType,
    RuleFlag,
    ScoreResult,
    Severity,
    SubScores,
    TicketFields,
    TicketInput,
)

# ── Setup Environment for Route Testing ──────────────────────────────────────


@pytest.fixture(autouse=True)
def setup_rate_limiting_env(monkeypatch) -> None:
    """Set env vars and clear config cache for route test isolation.

    Middleware calls get_settings() directly (not via FastAPI Depends()),
    so we must control settings via environment variables + cache clearing.
    """
    monkeypatch.setenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "2")
    monkeypatch.setenv("JEIP_DEBUG", "true")
    monkeypatch.setenv("JEIP_DEBUG_MOCK_TOKEN", "test-mock-jwt-token")
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://jeip:jeip_local@localhost:5433/jeip_db")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "mock")
    monkeypatch.setenv("VOYAGE_API_KEY", "mock")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


# ── Mock Services for Route Isolation ────────────────────────────────────────


class StubTicketScorer:
    """Stub scorer to prevent external AI calls and Redis connections in tests."""

    async def score(self, ticket: TicketInput) -> ScoreResult:
        return ScoreResult(
            ticket_id=ticket.ticket_id,
            content_hash=ticket.content_hash,
            total_score=85,
            sub_scores=SubScores(
                completeness=90,
                clarity=80,
                actionability=85,
                reproducibility=None,
                specificity=None,
            ),
            rule_flags=[
                RuleFlag(
                    field="description",
                    severity=Severity.LOW,
                    message="Minor style warning",
                )
            ],
            ai_suggestions=[
                AISuggestion(
                    field="description",
                    severity=Severity.MEDIUM,
                    confidence=Confidence.HIGH,
                    issue="A bit short",
                    suggestion="Add concrete examples",
                    rewrite="Example description",
                )
            ],
            overall_assessment="Stub assessment.",
            ai_error=None,
            cache_hit=False,
        )


class StubDuplicateService:
    """Stub duplicate detection service to avoid database session requirements."""

    async def find_duplicates(self, ticket: TicketInput) -> DuplicateResult:
        if ticket.ticket_id == "EMPTY-101":
            return DuplicateResult(duplicates=[])

        return DuplicateResult(
            duplicates=[
                DuplicateMatch(
                    ticket_key="PROJ-999",
                    title="Stub Duplicate Match",
                    similarity=85,
                    issue_type="BUG",
                    created="2026-05-24T00:00:00",
                )
            ]
        )


class StubAnalyticsService:
    """Stub analytics service to prevent database query requirements in route tests."""

    async def get_project_analytics(self, project_key: str) -> AnalyticsResult:
        from jeip_core.models import ScoreDistribution, WeeklyTrendPoint, CommonFailure
        return AnalyticsResult(
            project_key=project_key,
            total_tickets_evaluated=10,
            average_score=75.0,
            score_distribution=ScoreDistribution(
                range_0_20=0, range_21_40=1, range_41_60=2, range_61_80=5, range_81_100=2
            ),
            weekly_trend=[
                WeeklyTrendPoint(week_start="2026-05-18", average_score=75.0, ticket_count=10)
            ],
            common_failures=[
                CommonFailure(field_name="description", failure_type="MISSING_DESCRIPTION", count=2, percentage=20.0)
            ]
        )


# ── Test Setup Fixtures ──────────────────────────────────────────────────────


@pytest.fixture
def test_app() -> FastAPI:
    """Create a configured test application instance with overridden dependencies."""
    app = create_app()

    # Define test configuration settings
    test_settings = Settings(
        database_url="postgresql+asyncpg://jeip:jeip_local@localhost:5433/jeip_db",
        redis_url="redis://localhost:6379/0",
        anthropic_api_key="mock",
        voyage_api_key="mock",
        rate_limit_requests_per_minute=2,  # Low limit specifically for rate-limit tests
        debug=True,  # Enable mock auth bypass for test suite
        debug_mock_token="test-mock-jwt-token",
    )

    # Register dependency overrides
    app.dependency_overrides[get_settings] = lambda: test_settings
    app.dependency_overrides[get_scorer] = lambda: StubTicketScorer()
    app.dependency_overrides[get_duplicate_service] = lambda: StubDuplicateService()
    app.dependency_overrides[get_analytics_service] = lambda: StubAnalyticsService()

    return app


@pytest_asyncio.fixture
async def client(test_app: FastAPI) -> AsyncClient:
    """Yield an HTTPX async client bound to the test application."""
    transport = ASGITransport(app=test_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# ── Routing & Security Tests ────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_health_check_unauthenticated(client: AsyncClient) -> None:
    """Verify that the health check endpoint is publicly accessible without token."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_metrics_endpoint_unauthenticated(client: AsyncClient) -> None:
    """Verify metrics GET is public and returns correctly structured telemetry JSON."""
    response = await client.get("/api/v1/metrics")
    assert response.status_code == 200
    data = response.json()
    assert "total_requests" in data
    assert "cache_hit_rate" in data
    assert "operations" in data


@pytest.mark.asyncio
async def test_protected_routes_require_authentication(client: AsyncClient) -> None:
    """Ensure non-public routes return 401 Unauthorized if the auth header is missing."""
    response = await client.post("/api/v1/score-ticket", json={})
    assert response.status_code == 401
    assert "Missing Authorization header" in response.json()["detail"]


@pytest.mark.asyncio
async def test_protected_routes_validate_header_format(client: AsyncClient) -> None:
    """Ensure routes reject invalid Authorization header formats with 401."""
    headers = {"Authorization": "invalid-format-token"}
    response = await client.post("/api/v1/score-ticket", json={}, headers=headers)
    assert response.status_code == 401
    assert "Must be 'Bearer <token>'" in response.json()["detail"]


@pytest.mark.asyncio
async def test_score_ticket_success(client: AsyncClient) -> None:
    """Verify scoring POST runs cleanly with valid bypass credentials."""
    headers = {"Authorization": "Bearer test-mock-jwt-token"}
    payload = {
        "ticket_id": "PROJ-101",
        "project_key": "PROJ",
        "issue_type": "BUG",
        "content_hash": "abc_hash_123",
        "fields": {
            "summary": "Database connectivity loss",
            "description": "Connection pool exhausted under heavy API loads",
        },
    }

    response = await client.post("/api/v1/score-ticket", json=payload, headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert data["ticket_id"] == "PROJ-101"
    assert data["total_score"] == 85
    assert data["sub_scores"]["completeness"] == 90
    assert len(data["rule_flags"]) == 1
    assert len(data["ai_suggestions"]) == 1


@pytest.mark.asyncio
async def test_score_ticket_validation_error(client: AsyncClient) -> None:
    """Verify Pydantic validation errors return structured 422 HTTP responses."""
    headers = {"Authorization": "Bearer test-mock-jwt-token"}
    # Send empty payload to trigger Pydantic / FastAPI schema validation failure
    response = await client.post("/api/v1/score-ticket", json={}, headers=headers)
    assert response.status_code == 422
    data = response.json()
    assert "Request validation failed." in data["detail"]
    assert "errors" in data


@pytest.mark.asyncio
async def test_find_duplicates_success(client: AsyncClient) -> None:
    """Verify duplicate checking POST maps payload correctly and returns 200 matches."""
    headers = {"Authorization": "Bearer test-mock-jwt-token"}
    payload = {
        "ticket_id": "PROJ-202",
        "project_key": "PROJ",
        "content_hash": "xyz_hash_789",
        "content": "Full ticket contents to build vector embeddings for search.",
    }

    response = await client.post("/api/v1/find-duplicates", json=payload, headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert "duplicates" in data
    assert len(data["duplicates"]) == 1
    assert data["duplicates"][0]["ticket_key"] == "PROJ-999"


@pytest.mark.asyncio
async def test_find_duplicates_empty_graceful(client: AsyncClient) -> None:
    """Verify empty duplicate lookups return 200 with an empty list (never 404 or 500)."""
    headers = {"Authorization": "Bearer test-mock-jwt-token"}
    payload = {
        "ticket_id": "EMPTY-101",
        "project_key": "PROJ",
        "content_hash": "empty_hash",
        "content": "No matches for this text.",
    }

    response = await client.post("/api/v1/find-duplicates", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["duplicates"] == []


@pytest.mark.asyncio
async def test_get_project_analytics(client: AsyncClient) -> None:
    """Verify GET analytics returns structured Pydantic report payloads."""
    headers = {"Authorization": "Bearer test-mock-jwt-token"}
    response = await client.get("/api/v1/analytics/project/PROJ", headers=headers)
    assert response.status_code == 200

    data = response.json()
    assert data["project_key"] == "PROJ"
    assert data["total_tickets_evaluated"] > 0
    assert "score_distribution" in data
    assert len(data["weekly_trend"]) > 0


@pytest.mark.asyncio
async def test_rate_limiting_enforced(client: AsyncClient) -> None:
    """Verify that clients are rate limited (429) when exceeding limits."""
    headers = {"Authorization": "Bearer test-mock-jwt-token"}

    # Test settings allow 2 requests per minute.
    # Request 1: succeeds
    response1 = await client.get("/api/v1/analytics/project/PROJ", headers=headers)
    assert response1.status_code == 200

    # Request 2: succeeds
    response2 = await client.get("/api/v1/analytics/project/PROJ", headers=headers)
    assert response2.status_code == 200

    # Request 3: fails with 429
    response3 = await client.get("/api/v1/analytics/project/PROJ", headers=headers)
    assert response3.status_code == 429

    data = response3.json()
    assert "Too many requests" in data["detail"]
    assert "retry_after" in data
    assert "Retry-After" in response3.headers
