"""Base abstractions for the JEIP Rule Engine.

Defines the core data structures and Abstract Base Classes (ABCs) that all
issue-type-specific rule checkers must implement.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, List

from jeip_core.models import IssueType, TicketFields


@dataclass(frozen=True)
class RuleResult:
    """The outcome of evaluating a single quality rule on a ticket field.

    Attributes:
        field_name: The name of the ticket field evaluated (e.g. 'description').
        passed: True if the field satisfied the rule requirements, False otherwise.
        weight: The weight of this rule towards the completeness sub-score (0.0 to 1.0).
        failure_type: A short machine-readable key identifying the violation (None if passed).
        message: A human-readable description explaining the violation (None if passed).
    """
    field_name: str
    passed: bool
    weight: float
    failure_type: Optional[str] = None
    message: Optional[str] = None


class RuleChecker(ABC):
    """Abstract Base Class for all ticket completeness and quality checkers.

    Contract for Subclasses:
    1. Must define the class variable `ISSUE_TYPE` matching the supported IssueType.
    2. Must implement the abstract `check(fields)` method.
    3. The `check()` method must return a list of `RuleResult` objects.
    4. The weights of the returned `RuleResult` list must sum to exactly 1.0 (representing 100%).
    5. For any `RuleResult` where `passed=False`, a non-None `failure_type` and `message`
       must be supplied.

    Applying Liskov Substitution and Single Responsibility: every checker behaves identically
    from the perspective of the orchestrator, isolating check logic per issue type.
    """

    ISSUE_TYPE: IssueType

    @abstractmethod
    def check(self, fields: TicketFields) -> List[RuleResult]:
        """Evaluate a set of ticket fields against the rules for this issue type.

        Args:
            fields: The parsed fields of the Jira ticket.

        Returns:
            A list of RuleResult objects whose weights sum to exactly 1.0.
        """
        pass

    def compute_completeness_score(self, results: List[RuleResult]) -> int:
        """Compute the weighted completeness score from a set of rule results.

        This method is concrete because the score calculation algorithm is identical
        across all issue types (sum of weights for all passed rules, scaled to 100).

        Args:
            results: The rule results returned from check().

        Returns:
            An integer score between 0 and 100 inclusive.
        """
        total_weight_passed = sum(r.weight for r in results if r.passed)
        # Multiply by 100 and round to nearest integer to avoid float representation issues.
        return int(round(total_weight_passed * 100))
