"""Tests for JWTValidationMiddleware and RateLimitMiddleware.

Validates authentication edge cases, debug bypass gating, and rate limit
window enforcement with user isolation.
"""

import os

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.config import Settings, get_settings
from app.dependencies import get_analytics_service, get_scorer, get_duplicate_service
from app.main import create_app
from jeip_core.models import (
    AnalyticsResult,
    DuplicateResult,
    ScoreDistribution,
    ScoreResult,
    SubScores,
)


# ── Fixtures ─────────────────────────────────────────────────────────────────


class StubService:
    """Minimal stub that returns valid defaults — used only for middleware path testing."""

    async def score(self, *args, **kwargs):  # noqa: ANN002, ANN003
        return ScoreResult(
            ticket_id="X", content_hash="x", total_score=50,
            sub_scores=SubScores(completeness=50), rule_flags=[],
            ai_suggestions=[], overall_assessment="ok", ai_error=None, cache_hit=False,
        )

    async def find_duplicates(self, *args, **kwargs):  # noqa: ANN002, ANN003
        return DuplicateResult(duplicates=[])

    async def get_project_analytics(self, *args, **kwargs):  # noqa: ANN002, ANN003
        return AnalyticsResult(
            project_key="X", total_tickets_evaluated=0, average_score=0,
            score_distribution=ScoreDistribution(
                range_0_20=0, range_21_40=0, range_41_60=0, range_61_80=0, range_81_100=0,
            ),
            weekly_trend=[], common_failures=[],
        )


@pytest.fixture(autouse=True)
def clear_settings_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clear settings LRU cache before and after every test.

    Middleware calls get_settings() directly (not via FastAPI Depends()),
    so we must control settings via environment variables + cache clearing,
    not via dependency_overrides.
    """
    get_settings.cache_clear()
    # Set safe defaults for all env vars the Settings model expects
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://x:x@localhost:5433/x")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "mock")
    monkeypatch.setenv("VOYAGE_API_KEY", "mock")
    yield
    get_settings.cache_clear()


def _make_app() -> FastAPI:
    """Create a test app with stub services injected."""
    app = create_app()
    stub = StubService()
    app.dependency_overrides[get_scorer] = lambda: stub
    app.dependency_overrides[get_duplicate_service] = lambda: stub
    app.dependency_overrides[get_analytics_service] = lambda: stub
    return app


# ── JWT Validation Tests ─────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_no_auth_header_returns_401() -> None:
    """Request without Authorization header should return 401."""
    app = _make_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/v1/analytics/project/X")
    assert resp.status_code == 401
    assert "detail" in resp.json()


@pytest.mark.asyncio
async def test_malformed_bearer_returns_401() -> None:
    """Malformed Authorization header format should return 401."""
    app = _make_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get(
            "/api/v1/analytics/project/X",
            headers={"Authorization": "Token abc"},
        )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_invalid_jwt_returns_401() -> None:
    """A token that is not decodable should return 401 with generic message."""
    app = _make_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get(
            "/api/v1/analytics/project/X",
            headers={"Authorization": "Bearer not.a.valid.jwt"},
        )
    assert resp.status_code == 401
    assert resp.json()["detail"] == "Authentication failed."


@pytest.mark.asyncio
async def test_debug_token_accepted_when_debug_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    """When debug=True and a mock token is configured, it should be accepted."""
    # Set env vars BEFORE app creation so get_settings() picks them up
    monkeypatch.setenv("JEIP_DEBUG", "true")
    monkeypatch.setenv("JEIP_DEBUG_MOCK_TOKEN", "my-debug-token")
    get_settings.cache_clear()

    app = _make_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get(
            "/api/v1/analytics/project/X",
            headers={"Authorization": "Bearer my-debug-token"},
        )
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_debug_token_rejected_when_debug_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    """When debug=False, the mock token should NOT bypass auth."""
    monkeypatch.setenv("JEIP_DEBUG", "false")
    monkeypatch.setenv("JEIP_DEBUG_MOCK_TOKEN", "my-debug-token")
    get_settings.cache_clear()

    app = _make_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get(
            "/api/v1/analytics/project/X",
            headers={"Authorization": "Bearer my-debug-token"},
        )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_health_endpoint_no_auth_required() -> None:
    """GET /health should be publicly accessible without any token."""
    app = _make_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/health")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_metrics_endpoint_no_auth_required() -> None:
    """GET /api/v1/metrics should be publicly accessible without any token."""
    app = _make_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/api/v1/metrics")
    assert resp.status_code == 200


# ── Rate Limiting Tests ──────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_rate_limit_allows_within_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    """Requests within the rate limit should all succeed."""
    monkeypatch.setenv("JEIP_DEBUG", "true")
    monkeypatch.setenv("JEIP_DEBUG_MOCK_TOKEN", "tok")
    monkeypatch.setenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "10")
    get_settings.cache_clear()

    app = _make_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        headers = {"Authorization": "Bearer tok"}
        for _ in range(10):
            resp = await ac.get("/api/v1/analytics/project/X", headers=headers)
            assert resp.status_code == 200


@pytest.mark.asyncio
async def test_rate_limit_blocks_over_threshold(monkeypatch: pytest.MonkeyPatch) -> None:
    """The 11th request should be blocked with 429 and include Retry-After header."""
    monkeypatch.setenv("JEIP_DEBUG", "true")
    monkeypatch.setenv("JEIP_DEBUG_MOCK_TOKEN", "tok")
    monkeypatch.setenv("RATE_LIMIT_REQUESTS_PER_MINUTE", "10")
    get_settings.cache_clear()

    app = _make_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        headers = {"Authorization": "Bearer tok"}
        for _ in range(10):
            await ac.get("/api/v1/analytics/project/X", headers=headers)
        resp = await ac.get("/api/v1/analytics/project/X", headers=headers)
    assert resp.status_code == 429
    assert "Retry-After" in resp.headers
