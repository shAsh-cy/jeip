"""Anthropic Claude API client integration layer.

Sends compiled prompting payloads asynchronously to Anthropic and decodes
structured responses into domain-valid schemas.
"""

import logging
from typing import Optional, Tuple

from anthropic import AsyncAnthropic

from jeip_core.models import ClaudeResponse, TicketInput
from jeip_core.prompts.builder import ClaudePayloadBuilder
from jeip_core.prompts.parser import ClaudeResponseParser
from jeip_core.scoring.aggregator import AISubScores

logger = logging.getLogger(__name__)


class ClaudeClient:
    """Async execution driver for the Anthropic Claude API.

    Fulfills the orchestrator's ClaudeClient interface contract, executing
    network transactions and safe deserialization boundaries.
    """

    def __init__(
        self,
        api_key: str,
        model_name: str = "claude-haiku-4-5-20251001",
    ) -> None:
        """Initialise the client with necessary credentials and swapable models.

        Args:
            api_key: Anthropic authentication API key.
            model_name: Target model identifier to execute.
        """
        self.api_key = api_key
        self.model_name = model_name
        self.parser = ClaudeResponseParser()
        self.client = AsyncAnthropic(api_key=api_key)

    async def call(self, payload: dict, ticket_id: Optional[str] = None) -> Optional[ClaudeResponse]:
        """Send message payload directly to the Anthropic API asynchronously.

        This method encapsulates network boundaries and ensures errors do not bubble up.

        Args:
            payload: Pre-compiled message and instruction dictionary.
            ticket_id: Optional identifier for logging context.

        Returns:
            A validated ClaudeResponse, or None if network or parsing failed.
        """
        try:
            response = await self.client.messages.create(
                model=self.model_name,
                system=payload["system"],
                messages=payload["messages"],
                max_tokens=payload["max_tokens"],
                temperature=payload["temperature"],
            )

            if not response.content:
                logger.error("Claude API returned empty message content for ticket %s", ticket_id or "UNKNOWN")
                return None

            text_content = response.content[0].text
            return self.parser.parse(text_content)

        except Exception as e:
            logger.error(
                "Claude API request failed for ticket %s. Error type: %s. Detail: %s",
                ticket_id or "UNKNOWN",
                type(e).__name__,
                str(e),
            )
            return None

    async def analyze(
        self,
        ticket: TicketInput,
        completeness_score: int,
    ) -> Tuple[ClaudeResponse, AISubScores]:
        """Fulfills the abstract TicketScorer scoring orchestration contract.

        Generates prompt payloads, invokes Anthropic API, and maps parsed values into
        clean Pydantic & Dataclass domain models.

        Args:
            ticket: The TicketInput schema payload.
            completeness_score: Computed completeness score from rules.

        Returns:
            A tuple of (ClaudeResponse, AISubScores).

        Raises:
            RuntimeError: If the API call or parsing fails to produce a valid assessment.
        """
        builder = ClaudePayloadBuilder()
        payload = builder.build(ticket, {"completeness": completeness_score})

        response = await self.call(payload, ticket_id=ticket.ticket_id)
        if response is None:
            raise RuntimeError(
                f"Anthropic Claude client failed to return a valid JSON assessment for ticket {ticket.ticket_id}."
            )

        # Construct sub-scores with safe fallback default values if optional fields are missing
        ai_scores = AISubScores(
            clarity=response.clarity if response.clarity is not None else 75,
            actionability=response.actionability if response.actionability is not None else 75,
            reproducibility=response.reproducibility if response.reproducibility is not None else 75,
            specificity=response.specificity if response.specificity is not None else 75,
        )
        return response, ai_scores
