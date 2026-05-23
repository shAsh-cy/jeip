"""Unit tests for the Claude prompting, parsing, and fallback layers.

Ensures payload structures are correct, parsers degrade defensively on bad data,
and fallback builders yield robust fallback dictionaries.
"""

from jeip_core.models import TicketFields, TicketInput, IssueType, RuleFlag, Severity
from jeip_core.prompts import (
    ClaudePayloadBuilder,
    ClaudeResponseParser,
    FallbackResponseBuilder,
)


def test_parser_valid_json() -> None:
    """ClaudeResponseParser must parse and validate well-formed schema JSON."""
    raw = """
    {
        "overall_assessment": "High quality bug report.",
        "clarity": 90,
        "actionability": 85,
        "reproducibility": 100,
        "specificity": 80,
        "field_suggestions": [
            {
                "field": "reproduction_steps",
                "severity": "LOW",
                "issue": "Looks clear but could add OS info.",
                "suggestion": "Specify Windows or macOS.",
                "rewrite": "1. Open on Windows."
            }
        ]
    }
    """
    parser = ClaudeResponseParser()
    response = parser.parse(raw)

    assert response is not None
    assert response.overall_assessment == "High quality bug report."
    assert response.clarity == 90
    assert len(response.field_suggestions) == 1
    assert response.field_suggestions[0].field == "reproduction_steps"
    assert response.field_suggestions[0].severity == "LOW"
    assert parser.is_valid(response) is True


def test_parser_malformed_json() -> None:
    """ClaudeResponseParser must return None on raw syntax failures (no crash)."""
    raw = "{ malformed JSON "
    parser = ClaudeResponseParser()
    response = parser.parse(raw)

    assert response is None  # Caught and resolved to None cleanly


def test_parser_wrong_schema() -> None:
    """ClaudeResponseParser must return None when JSON is valid but does not match ClaudeResponse contract."""
    raw = '{"wrong_key": "some value", "another_key": 123}'
    parser = ClaudeResponseParser()
    response = parser.parse(raw)

    assert response is None


def test_payload_builder_message_structure() -> None:
    """ClaudePayloadBuilder must output system prompt and user message context."""
    ticket = TicketInput(
        ticket_id="PROJ-123",
        project_key="PROJ",
        issue_type=IssueType.BUG,
        content_hash="hashabc",
        fields=TicketFields(
            summary="Bug summary",
            description="Detailed description with expected and actual outcomes",
        ),
    )

    builder = ClaudePayloadBuilder()
    payload = builder.build(ticket, {"completeness": 85})

    assert isinstance(payload, dict)
    # Check that system key contains the system prompt instructions
    assert "system" in payload
    assert "JEIP" in payload["system"]
    assert "JSON ONLY" in payload["system"]

    # Check user messages list
    assert "messages" in payload
    assert len(payload["messages"]) == 1
    assert payload["messages"][0]["role"] == "user"
    assert "PROJ-123" in payload["messages"][0]["content"]
    assert "85/100" in payload["messages"][0]["content"]


def test_fallback_builder_yields_valid_non_null() -> None:
    """FallbackResponseBuilder must compile a robust non-null fallback dictionary."""
    flags = [
        RuleFlag(field="summary", severity=Severity.HIGH, message="Missing summary")
    ]
    builder = FallbackResponseBuilder()
    fallback = builder.build_from_rule_flags(flags)

    assert isinstance(fallback, dict)
    assert fallback["ai_suggestions"] is None
    assert fallback["overall_assessment"] is None
    assert fallback["ai_error"] == "suggestions_unavailable"
