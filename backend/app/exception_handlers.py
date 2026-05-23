"""Global exception handlers for the FastAPI application.

Defines sanitised boundaries to prevent trace leakage while retaining full
system tracebacks inside the server-side logs.
"""

import logging
from typing import Any, Dict

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


async def validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    """Handle request validation errors (Pydantic / body parsing issues).

    Returns a structured 422 error detailing what fields failed validation constraints.
    """
    logger.warning(
        "Request validation failed for path: %s. Details: %s",
        request.url.path,
        exc.errors(),
    )
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Request validation failed.",
            "errors": exc.errors(),
        },
    )


async def global_exception_handler(
    request: Request,
    exc: Exception,
) -> JSONResponse:
    """Handle unhandled server-side exceptions.

    Graceful Degradation / Privacy:
    - Never leak internal stack trace details or SQL queries to the public client.
    - Always log full tracebacks on the server side for debugging and monitoring.
    """
    logger.error(
        "Unhandled server exception occurred during request to: %s. Error: %s",
        request.url.path,
        str(exc),
        exc_info=True,  # Captures full traceback in logs
    )
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred. Please contact an administrator.",
        },
    )
