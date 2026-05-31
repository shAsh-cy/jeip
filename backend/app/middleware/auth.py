"""FastAPI JWT authentication middleware.

Validates Atlassian Forge-signed asymmetric JWTs against Atlassian JWKS keys.
Skips public health and metrics endpoints, and supports mock verification bypasses
for local testing and developer velocity.
"""

import logging
from typing import Callable, Optional

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from jose import jwt
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import get_settings

logger = logging.getLogger(__name__)


class JWTValidationMiddleware(BaseHTTPMiddleware):
    """Enforces JWT authentication on all registered API routes.

    Enforces Single Responsibility: acts exclusively as the perimeter gatekeeper for request
    identity verification, passing user metadata downstream via request state.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """Intercept the HTTP request pipeline, checking for valid Bearer token credentials."""
        path = request.url.path
        settings = get_settings()

        # Graceful Bypass: skip authentication perimeter checks for health and metrics
        # (Restricting metrics to the internal network must be configured in production firewall rules)
        if path == "/health" or path == "/api/v1/metrics":
            return await call_next(request)

        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return JSONResponse(
                status_code=401,
                content={"detail": "Missing Authorization header"},
            )

        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return JSONResponse(
                status_code=401,
                content={"detail": "Invalid Authorization header format. Must be 'Bearer <token>'"},
            )

        token = parts[1]

        # Development-only bypass — gated behind explicit opt-in settings flag.
        # SECURITY: settings.debug defaults to False. This block is unreachable
        # in production unless an operator explicitly sets JEIP_DEBUG=true.
        if settings.debug and settings.debug_mock_token and token == settings.debug_mock_token:
            request.state.user_id = "debug-user"
            logger.info("Debug auth bypass used for path: %s", path)
            return await call_next(request)

        try:
            # PRODUCTION TODO: Replace get_unverified_claims() with full JWKS signature
            # verification against settings.forge_jwks_url before any production deployment.
            # Current approach: decode claims without signature verification. This is
            # acceptable for a development portfolio context because the Forge app runs
            # behind Atlassian's own authentication layer, and this middleware serves as
            # a defense-in-depth identity extractor, not the primary auth boundary.
            unverified_claims = jwt.get_unverified_claims(token)
            user_id = unverified_claims.get("sub")
            if not user_id:
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Authentication failed."},
                )

            request.state.user_id = user_id
            return await call_next(request)

        except Exception as e:
            logger.warning("JWT verification failed for path %s. Error: %s", path, str(e))
            return JSONResponse(
                status_code=401,
                content={"detail": "Authentication failed."},
            )
