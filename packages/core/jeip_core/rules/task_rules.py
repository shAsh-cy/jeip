"""Rule checker specific to Technical Task tickets.

Evaluates field presence and structural rules required for well-formed technical tasks.
"""

from typing import List

from jeip_core.models import IssueType, TicketFields
from jeip_core.rules.base import RuleChecker, RuleResult


class TaskRuleChecker(RuleChecker):
    """Completeness checker for Technical Task tickets.

    Enforces that a task contains clear scope (summary, description, component,
    and a designated assignee).
    """

    ISSUE_TYPE = IssueType.TASK

    def check(self, fields: TicketFields) -> List[RuleResult]:
        """Perform completeness checks for task tickets.

        Delegates check implementation to private methods to satisfy SRP and keep
        the main orchestrating method clean and readable.
        """
        return [
            self._check_summary(fields),
            self._check_description(fields),
            self._check_component(fields),
            self._check_assignee(fields),
        ]

    def _check_summary(self, fields: TicketFields) -> RuleResult:
        """Verify summary is present and non-empty (weight: 20%)."""
        summary = (fields.summary or "").strip()
        passed = len(summary) > 0
        return RuleResult(
            field_name="summary",
            passed=passed,
            weight=0.20,
            failure_type="missing_summary" if not passed else None,
            message="Task must have a summary." if not passed else None,
        )

    def _check_description(self, fields: TicketFields) -> RuleResult:
        """Verify description is present and longer than 30 characters (weight: 30%)."""
        description = (fields.description or "").strip()
        passed = len(description) > 30
        return RuleResult(
            field_name="description",
            passed=passed,
            weight=0.30,
            failure_type="invalid_description" if not passed else None,
            message="Task description must be present and exceed 30 characters." if not passed else None,
        )

    def _check_component(self, fields: TicketFields) -> RuleResult:
        """Verify component is specified (weight: 20%)."""
        component = (fields.component or "").strip()
        passed = len(component) > 0
        return RuleResult(
            field_name="component",
            passed=passed,
            weight=0.20,
            failure_type="missing_component" if not passed else None,
            message="Task must specify a target component." if not passed else None,
        )

    def _check_assignee(self, fields: TicketFields) -> RuleResult:
        """Verify assignee is set (weight: 30%)."""
        assignee = (fields.assignee or "").strip()
        passed = len(assignee) > 0
        return RuleResult(
            field_name="assignee",
            passed=passed,
            weight=0.30,
            failure_type="missing_assignee" if not passed else None,
            message="Task must be assigned to an owner." if not passed else None,
        )
