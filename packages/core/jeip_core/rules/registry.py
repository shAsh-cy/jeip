"""Registry for rule checker instances.

Maps IssueTypes to their corresponding concrete RuleChecker implementations.
Provides single-point instantiation to satisfy the Dependency Inversion Principle.
"""

from jeip_core.models import IssueType
from jeip_core.rules.base import RuleChecker
from jeip_core.rules.bug_rules import BugRuleChecker
from jeip_core.rules.story_rules import StoryRuleChecker
from jeip_core.rules.task_rules import TaskRuleChecker
from jeip_core.rules.epic_rules import EpicRuleChecker


class RuleCheckerRegistry:
    """Registry mapping IssueType to corresponding RuleChecker instances.

    Guarantees that checkers are initialized once and loaded programmatically,
    supporting standard enums and robust error propagation.
    """

    def __init__(self) -> None:
        """Initialise the registry, pre-populating with all core checkers."""
        self._checkers: dict[IssueType, RuleChecker] = {
            IssueType.BUG: BugRuleChecker(),
            IssueType.STORY: StoryRuleChecker(),
            IssueType.TASK: TaskRuleChecker(),
            IssueType.EPIC: EpicRuleChecker(),
        }

    def get(self, issue_type: IssueType) -> RuleChecker:
        """Retrieve the concrete RuleChecker for a given IssueType.

        Args:
            issue_type: The type of the ticket (IssueType enum or string).

        Returns:
            The registered concrete RuleChecker subclass instance.

        Raises:
            ValueError: If no checker is registered for the specified issue type.
        """
        # First, try a direct lookup (handles exact Enum keys and raw registered string keys)
        if issue_type in self._checkers:
            return self._checkers[issue_type]

        # If the input is a string, try resolving to an IssueType enum for compatibility
        if isinstance(issue_type, str):
            try:
                enum_key = IssueType(issue_type.upper())
                if enum_key in self._checkers:
                    return self._checkers[enum_key]
            except ValueError:
                pass

        raise ValueError(f"No rule checker registered for issue type: {issue_type}")


# Instantiate global singleton registry for platform-wide usage
registry = RuleCheckerRegistry()
