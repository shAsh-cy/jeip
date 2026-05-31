"""Cache TTL configurations.

This module houses time-to-live (TTL) configurations for the JEIP cache layer.

Architectural Rationale for 10-Minute TTL (600 Seconds):
- **API Quota Preservation**: 10 minutes is long enough to cover typical user interaction cycles
  (e.g., refreshing a page, reviewing a ticket repeatedly in a planning meeting) without
  repeatedly burning Anthropic Claude Haiku token quotas on unchanged content.
- **Data Freshness / Consistency**: It is short enough to ensure that if a ticket is significantly
  edited, stale scoring records will naturally expire and be re-calculated, preventing long-term
  inconsistencies without forcing complex, multi-system database invalidation triggers.
"""

# Default TTL — override via settings.score_cache_ttl_seconds in production.
SCORE_CACHE_TTL_SECONDS = 600
