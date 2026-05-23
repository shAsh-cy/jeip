"""Defensive response parser for Claude API responses.

Parses raw JSON strings returned by the LLM and validates them against the
strict ClaudeResponse domain model contract.
"""

import json
import logging
from typing import Optional

from jeip_core.models import ClaudeResponse

logger = logging.getLogger(__name__)


class ClaudeResponseParser:
    """Safe, non-raising parser for structured JSON output from Claude.

    Applying SOLID Single Responsibility: this class is solely responsible
    for converting raw text payloads into validated Pydantic model contracts.
    """

    def parse(self, raw_response: str) -> Optional[ClaudeResponse]:
        """Safely parse a JSON string into a validated ClaudeResponse object.

        This method will NEVER raise an exception. Instead, it catches all parsing
        and schema validation issues, logs the raw telemetry, and returns None.

        Args:
            raw_response: The raw text response returned by Claude.

        Returns:
            A validated ClaudeResponse instance, or None if parsing/validation failed.
        """
        if not raw_response or not raw_response.strip():
            logger.warning("Received empty raw response from Claude.")
            return None

        # Clean potential markdown fences occasionally injected by the LLM despite system instructions
        cleaned_response = raw_response.strip()
        if cleaned_response.startswith("```json"):
            cleaned_response = cleaned_response[7:]
        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response[3:]
        if cleaned_response.endswith("```"):
            cleaned_response = cleaned_response[:-3]
        cleaned_response = cleaned_response.strip()

        try:
            parsed_dict = json.loads(cleaned_response)
        except json.JSONDecodeError as e:
            logger.error(
                "JSON decode failed for Claude response. Error: %s. Raw response: %s",
                str(e),
                raw_response,
            )
            return None

        try:
            validated_model = ClaudeResponse.model_validate(parsed_dict)
            return validated_model
        except Exception as e:
            logger.error(
                "Schema validation failed for Claude response. Error: %s. Cleaned JSON: %s",
                str(e),
                cleaned_response,
            )
            return None

    def is_valid(self, response: ClaudeResponse) -> bool:
        """Verify if a validated response contains actionable improvement suggestions.

        Args:
            response: A validated ClaudeResponse model.

        Returns:
            True if the response contains one or more suggestions, False otherwise.
        """
        return len(response.field_suggestions) > 0
