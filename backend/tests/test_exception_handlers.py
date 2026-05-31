"""Tests for global exception handlers.

Validates that validation errors return structured 422 responses and that
unhandled exceptions return sanitised 500 responses without stack trace leakage.
"""

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from app.config import get_settings
from app.dependencies import get_analytics_service, get_scorer, get_duplicate_service
from app.main import create_app
from jeip_core.models import AnalyticsResult, ScoreDistribution


class ErrorAnalyticsService:
    """Stub analytics service that raises an unhandled exception."""

    async def get_project_analytics(self, project_key: str) -> AnalyticsResult:
        raise RuntimeError("Unexpected database connection failure")


@pytest.fixture(autouse=True)
def clear_settings_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    """Clear settings LRU cache and set env vars for middleware to pick up."""
    get_settings.cache_clear()
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://x:x@localhost:5433/x")
    monkeypatch.setenv("REDIS_URL", "redis://localhost:6379/0")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "mock")
    monkeypatch.setenv("VOYAGE_API_KEY", "mock")
    monkeypatch.setenv("JEIP_DEBUG", "true")
    monkeypatch.setenv("JEIP_DEBUG_MOCK_TOKEN", "test-token")
    yield
    get_settings.cache_clear()


def _make_test_app(analytics_service: object = None) -> FastAPI:
    """Create test app with configurable analytics service."""
    app = create_app()
    app.dependency_overrides[get_scorer] = lambda: None
    app.dependency_overrides[get_duplicate_service] = lambda: None
    if analytics_service:
        app.dependency_overrides[get_analytics_service] = lambda: analytics_service
    return app


@pytest.mark.asyncio
async def test_malformed_json_returns_422() -> None:
    """POST with invalid JSON body should return 422 with structured error detail."""
    app = _make_test_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.post(
            "/api/v1/score-ticket",
            json={},  # Missing required fields
            headers={"Authorization": "Bearer test-token"},
        )
    assert resp.status_code == 422
    data = resp.json()
    assert "detail" in data
    assert "errors" in data


@pytest.mark.asyncio
async def test_unhandled_exception_returns_500_no_trace() -> None:
    """Unhandled exceptions should return 500 with generic message, no stack trace."""
    app = _make_test_app(analytics_service=ErrorAnalyticsService())
    transport = ASGITransport(app=app, raise_app_exceptions=False)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get(
            "/api/v1/analytics/project/PROJ",
            headers={"Authorization": "Bearer test-token"},
        )
    assert resp.status_code == 500
    data = resp.json()
    # Must contain a generic message, NOT the actual exception text
    assert "detail" in data
    assert "database connection" not in data["detail"].lower()
    assert "traceback" not in str(data).lower()
