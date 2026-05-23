"""Rule checker specific to Bug tickets.

Evaluates field presence and structural rules required for high-quality, actionable bug reports.
"""

from typing import List

from jeip_core.models import IssueType, TicketFields
from jeip_core.rules.base import RuleChecker, RuleResult


class BugRuleChecker(RuleChecker):
    """Completeness checker for Bug tickets.

    Enforces that a bug report has sufficient context (reproduction steps, severity,
    component, long description, and expected vs actual outcomes).
    """

    ISSUE_TYPE = IssueType.BUG

    def check(self, fields: TicketFields) -> List[RuleResult]:
        """Perform completeness checks for bug tickets.

        Delegates check implementation to private methods to satisfy SRP and keep
        the main orchestrating method clean and readable.
        """
        return [
            self._check_summary(fields),
            self._check_description(fields),
            self._check_reproduction_steps(fields),
            self._check_severity(fields),
            self._check_component(fields),
            self._check_expected_actual(fields),
        ]

    def _check_summary(self, fields: TicketFields) -> RuleResult:
        """Verify summary is present and non-empty (weight: 10%)."""
        summary = (fields.summary or "").strip()
        passed = len(summary) > 0
        return RuleResult(
            field_name="summary",
            passed=passed,
            weight=0.10,
            failure_type="missing_summary" if not passed else None,
            message="Bug ticket must have a summary." if not passed else None,
        )

    def _check_description(self, fields: TicketFields) -> RuleResult:
        """Verify description is present and longer than 50 characters (weight: 20%)."""
        description = (fields.description or "").strip()
        passed = len(description) > 50
        return RuleResult(
            field_name="description",
            passed=passed,
            weight=0.20,
            failure_type="invalid_description" if not passed else None,
            message="Bug description must be present and exceed 50 characters." if not passed else None,
        )

    def _check_reproduction_steps(self, fields: TicketFields) -> RuleResult:
        """Verify reproduction steps are present and longer than 30 characters (weight: 25%)."""
        steps = (fields.reproduction_steps or "").strip()
        passed = len(steps) > 30
        return RuleResult(
            field_name="reproduction_steps",
            passed=passed,
            weight=0.25,
            failure_type="invalid_reproduction_steps" if not passed else None,
            message="Reproduction steps must be present and exceed 30 characters." if not passed else None,
        )

    def _check_severity(self, fields: TicketFields) -> RuleResult:
        """Verify severity is specified (weight: 20%)."""
        severity = (fields.severity or "").strip()
        passed = len(severity) > 0
        return RuleResult(
            field_name="severity",
            passed=passed,
            weight=0.20,
            failure_type="missing_severity" if not passed else None,
            message="Bug ticket must specify a severity level." if not passed else None,
        )

    def _check_component(self, fields: TicketFields) -> RuleResult:
        """Verify component is specified (weight: 15%)."""
        component = (fields.component or "").strip()
        passed = len(component) > 0
        return RuleResult(
            field_name="component",
            passed=passed,
            weight=0.15,
            failure_type="missing_component" if not passed else None,
            message="Bug ticket must specify a target component." if not passed else None,
        )

    def _check_expected_actual(self, fields: TicketFields) -> RuleResult:
        """Verify description contains language identifying expected vs actual behavior (weight: 10%)."""
        desc = (fields.description or "").lower()
        passed = "expected" in desc and "actual" in desc
        return RuleResult(
            field_name="description",
            passed=passed,
            weight=0.10,
            failure_type="missing_expected_actual" if not passed else None,
            message="Bug description should explicitly outline both 'expected' and 'actual' outcomes." if not passed else None,
        )
