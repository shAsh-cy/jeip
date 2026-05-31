"""Evaluation framework for JEIP benchmark testing.

Provides production-grade classes for loading golden benchmark datasets
and orchestrating quality evaluation runs. These classes are domain logic
that belongs in jeip_core, not in the backend application layer.
"""

import csv
import hashlib
from typing import List

from jeip_core.models import (
    IssueType,
    ScoreResult,
    TicketFields,
    TicketInput,
)


class BenchmarkLoader:
    """Loads benchmark tickets from tickets.csv and returns typed TicketInput models.

    Acts as a repository layer loading external dataset resources.
    """

    @staticmethod
    def load_from_csv(file_path: str) -> List[TicketInput]:
        """Parse the ticket CSV dataset, compute deterministic hashes, and return models.

        Args:
            file_path: Absolute or relative file path to the tickets.csv file.

        Returns:
            A list of constructed TicketInput objects enriched with expected score bounds.
        """
        tickets = []
        with open(file_path, mode="r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Construct TicketFields
                fields_data = {
                    "summary": row.get("summary") or None,
                    "description": row.get("description") or None,
                    "reproduction_steps": row.get("reproduction_steps") or None,
                    "severity": row.get("severity") or None,
                    "component": row.get("component") or None,
                    "acceptance_criteria": row.get("acceptance_criteria") or None,
                    "story_points": row.get("story_points") or None,
                    "assignee": row.get("assignee") or None,
                }

                ticket_id = row["ticket_id"]
                # Deduce project key cleanly from ticket ID (e.g. GOOD-BUG-001 -> GOOD)
                project_key = ticket_id.split("-")[0] if "-" in ticket_id else "PROJ"

                # Compute deterministic content hash for idempotency and cache matching
                text_to_hash = ""
                for k in sorted(fields_data.keys()):
                    v = fields_data[k]
                    if v is not None:
                        text_to_hash += f"{k}:{v}|"
                content_hash = hashlib.sha256(text_to_hash.encode("utf-8")).hexdigest()

                fields = TicketFields(**fields_data)
                ticket = TicketInput(
                    ticket_id=ticket_id,
                    project_key=project_key,
                    issue_type=IssueType(row["issue_type"].upper()),
                    content_hash=content_hash,
                    fields=fields,
                )

                # Dynamic enrichment of the domain models with benchmark metadata
                ticket.__dict__["expected_score_min"] = int(row["expected_score_min"])
                ticket.__dict__["expected_score_max"] = int(row["expected_score_max"])
                ticket.__dict__["category"] = row["category"]

                tickets.append(ticket)
        return tickets


class ScoringEvaluator:
    """Orchestrates quality evaluation runs across groups of benchmark tickets."""

    def __init__(self, scorer: object) -> None:
        """Initialise with a fully configured TicketScorer engine.

        Args:
            scorer: The scoring orchestrator concretion (typed as object to avoid
                    circular imports with the backend app layer).
        """
        self.scorer = scorer

    async def evaluate_batch(self, tickets: List[TicketInput]) -> List[ScoreResult]:
        """Evaluate a batch of tickets, tracking outcomes against their expectations.

        Args:
            tickets: List of input tickets.

        Returns:
            A list of scored and annotated ScoreResult models.
        """
        results = []
        for ticket in tickets:
            res = await self.scorer.score(ticket)
            # Propagate expected score metadata for assertions and reports
            res.__dict__["expected_score_min"] = getattr(ticket, "expected_score_min", 0)
            res.__dict__["expected_score_max"] = getattr(ticket, "expected_score_max", 100)
            res.__dict__["category"] = getattr(ticket, "category", "")
            results.append(res)
        return results
