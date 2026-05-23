"""FastAPI router registrations.

This package exposes API routers for ticket scoring, duplicate detection,
analytics reporting, and platform metrics, keeping main.py focused on routing
assembly and global middle-wares.
"""

from app.routers.analytics import router as analytics_router
from app.routers.duplicates import router as duplicates_router
from app.routers.metrics import router as metrics_router
from app.routers.scoring import router as scoring_router

__all__ = [
    "analytics_router",
    "duplicates_router",
    "metrics_router",
    "scoring_router",
]
