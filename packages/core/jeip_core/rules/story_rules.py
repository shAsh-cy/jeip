"""Rule checker specific to User Story tickets.

Evaluates field presence and structural rules required for high-quality, implementable user stories.
"""

from typing import List

from jeip_core.models import IssueType, TicketFields
from jeip_core.rules.base import RuleChecker, RuleResult


class StoryRuleChecker(RuleChecker):
    """Completeness checker for User Story tickets.

    Enforces that a user story has clear requirements (summary, description,
    acceptance criteria, story points estimation, and assignee).
    """

    ISSUE_TYPE = IssueType.STORY

    def check(self, fields: TicketFields) -> List[RuleResult]:
        """Perform completeness checks for story tickets.

        Delegates check implementation to private methods to satisfy SRP and keep
        the main orchestrating method clean and readable.
        """
        return [
            self._check_summary(fields),
            self._check_description(fields),
            self._check_acceptance_criteria(fields),
            self._check_story_points(fields),
            self._check_assignee(fields),
        ]

    def _check_summary(self, fields: TicketFields) -> RuleResult:
        """Verify summary is present and non-empty (weight: 15%)."""
        summary = (fields.summary or "").strip()
        passed = len(summary) > 0
        return RuleResult(
            field_name="summary",
            passed=passed,
            weight=0.15,
            failure_type="missing_summary" if not passed else None,
            message="User Story must have a summary." if not passed else None,
        )

    def _check_description(self, fields: TicketFields) -> RuleResult:
        """Verify description is present and longer than 40 characters (weight: 25%)."""
        description = (fields.description or "").strip()
        passed = len(description) > 40
        return RuleResult(
            field_name="description",
            passed=passed,
            weight=0.25,
            failure_type="invalid_description" if not passed else None,
            message="User Story description must be present and exceed 40 characters." if not passed else None,
        )

    def _check_acceptance_criteria(self, fields: TicketFields) -> RuleResult:
        """Verify acceptance criteria is present and longer than 20 characters (weight: 30%)."""
        criteria = (fields.acceptance_criteria or "").strip()
        passed = len(criteria) > 20
        return RuleResult(
            field_name="acceptance_criteria",
            passed=passed,
            weight=0.30,
            failure_type="invalid_acceptance_criteria" if not passed else None,
            message="User Story must define acceptance criteria exceeding 20 characters." if not passed else None,
        )

    def _check_story_points(self, fields: TicketFields) -> RuleResult:
        """Verify story points are estimated (weight: 15%)."""
        points = (fields.story_points or "").strip()
        passed = len(points) > 0
        return RuleResult(
            field_name="story_points",
            passed=passed,
            weight=0.15,
            failure_type="missing_story_points" if not passed else None,
            message="User Story must have a story points estimate." if not passed else None,
        )

    def _check_assignee(self, fields: TicketFields) -> RuleResult:
        """Verify assignee is set (weight: 15%)."""
        assignee = (fields.assignee or "").strip()
        passed = len(assignee) > 0
        return RuleResult(
            field_name="assignee",
            passed=passed,
            weight=0.15,
            failure_type="missing_assignee" if not passed else None,
            message="User Story must be assigned to an engineer." if not passed else None,
        )
