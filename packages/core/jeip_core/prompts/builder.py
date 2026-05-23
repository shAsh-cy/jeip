"""Builder for Claude API payloads.

Constructs structured system and user messages containing ticket context and target
schemas, instructing the LLM to return strict, well-formed JSON.
"""

from typing import Dict, Any

from jeip_core.models import TicketInput


class ClaudePayloadBuilder:
    """Encapsulates prompting templates and payload construction for the Claude API.

    Maintains prompt definitions as class constants to satisfy the SOLID Single Responsibility
    and Open/Closed principles, making prompts easy to review, test, and version.
    """

    # Structured system instructions directing Claude to act as a strict JSON validator.
    SYSTEM_PROMPT = """You are a senior technical QA engineer and code reviewer performing structured ticket quality analysis for the Jira Engineering Intelligence Platform (JEIP).

Your task is to analyze the user-provided Jira ticket fields and return a structured assessment.

Evaluation Criteria:
- **Clarity**: Is the description easy to understand? Is the formatting readable? Are expectations clear?
- **Actionability**: Can an engineer immediately start working on this ticket, or are there blocking questions/unclear details?
- **Reproducibility**: For Bugs, are the steps clear enough to replicate? For Stories, are acceptance criteria clear?
- **Specificity**: Are technical details (endpoints, databases, components, severity context) explicitly defined?

CRITICAL RESTRICTIONS:
1. **JSON ONLY**: You must output ONLY a valid JSON object matching the target schema.
2. **NO MARKDOWN FENCING**: Do NOT wrap the JSON inside ```json or any other formatting blocks.
3. **NO PREAMBLE/EXPLANATION**: Return only the JSON object. Do not include introductory text, conversational remarks, or markdown.
4. **RIGOROUS ASSESSMENT**: Evaluate the *quality* and *meaning* of the content, not just its simple presence. If a field contains low-quality or placeholder words, score it appropriately low.

Target JSON Schema:
{
  "overall_assessment": "A comprehensive high-level text summary of the ticket quality, highlighting main improvements needed (string).",
  "clarity": 80, // An integer score from 0 to 100 representing readability.
  "actionability": 75, // An integer score from 0 to 100 representing whether steps/goals are concrete.
  "reproducibility": 90, // An integer score from 0 to 100 (for Bug/Story steps).
  "specificity": 70, // An integer score from 0 to 100 representing technical detail depth.
  "field_suggestions": [
    {
      "field": "description", // The name of the field needing improvement (string).
      "severity": "HIGH", // Priority level: "HIGH", "MEDIUM", or "LOW" (string).
      "issue": "A detailed explanation of the quality issue found in this field (string).",
      "suggestion": "Concrete, actionable instruction on how to fix this issue (string).",
      "rewrite": "A suggested complete rewrite or template addition for the field content (optional, string or null)."
    }
  ]
}
"""

    # Template for formatting the user message context.
    USER_MESSAGE_TEMPLATE = """Please analyze the following Jira ticket context and return your structured JSON assessment.

[Ticket Meta]
ID: {ticket_id}
Project Key: {project_key}
Issue Type: {issue_type}
Content Hash: {content_hash}

[Completeness Scores (Rule Engine Results)]
{completeness_scores_formatted}

[Ticket Fields]
Summary: {summary}
Description: {description}
Reproduction Steps: {reproduction_steps}
Severity: {severity}
Component: {component}
Acceptance Criteria: {acceptance_criteria}
Story Points: {story_points}
Assignee: {assignee}
"""

    def build(self, ticket: TicketInput, completeness_scores: Dict[str, int]) -> Dict[str, Any]:
        """Construct a complete payload dictionary ready for the Anthropic Claude messages API.

        Args:
            ticket: The TicketInput containing all fields.
            completeness_scores: A mapping of completeness metrics from the rule engine.

        Returns:
            A dictionary containing the message payload (system, messages list, max_tokens, etc.).
        """
        # Format completeness scores nicely as context for Claude
        scores_lines = []
        for key, val in completeness_scores.items():
            scores_lines.append(f"- {key.capitalize()}: {val}/100")
        scores_formatted = "\n".join(scores_lines)

        user_content = self.USER_MESSAGE_TEMPLATE.format(
            ticket_id=ticket.ticket_id,
            project_key=ticket.project_key,
            issue_type=ticket.issue_type.value,
            content_hash=ticket.content_hash,
            completeness_scores_formatted=scores_formatted,
            summary=ticket.fields.summary or "[Not Specified]",
            description=ticket.fields.description or "[Not Specified]",
            reproduction_steps=ticket.fields.reproduction_steps or "[Not Specified]",
            severity=ticket.fields.severity or "[Not Specified]",
            component=ticket.fields.component or "[Not Specified]",
            acceptance_criteria=ticket.fields.acceptance_criteria or "[Not Specified]",
            story_points=ticket.fields.story_points or "[Not Specified]",
            assignee=ticket.fields.assignee or "[Not Specified]",
        )

        return {
            "system": self.SYSTEM_PROMPT,
            "messages": [
                {
                    "role": "user",
                    "content": user_content,
                }
            ],
            "max_tokens": 4000,
            "temperature": 0.1,  # Low temperature to guarantee structured compliance and deterministic scoring.
        }
