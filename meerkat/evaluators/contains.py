"""
ContainsEvaluator - Checks if output contains a substring or value.
"""

from typing import Any, Dict

from meerkat.evaluators.base import Evaluator, EvaluationResult


class ContainsEvaluator(Evaluator):
    """
    Evaluator that checks if output contains a substring or value.

    For string outputs, performs substring matching. For lists, checks membership.
    Supports case-insensitive matching.

    Args:
        expected: Value or substring that should be contained.
        field: Field name in output to check. If None, checks entire output.
        case_sensitive: Whether to perform case-sensitive matching for strings.
            Defaults to True.

    Examples:
        >>> # Check substring in string
        >>> evaluator = ContainsEvaluator(expected="error")
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output="Connection error occurred"
        ... )
        >>> result.passed
        True

        >>> # Case-insensitive matching
        >>> evaluator = ContainsEvaluator(expected="ERROR", case_sensitive=False)
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output="connection error"
        ... )
        >>> result.passed
        True

        >>> # Check membership in list
        >>> evaluator = ContainsEvaluator(expected="apple", field="fruits")
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output={"fruits": ["apple", "banana", "orange"]}
        ... )
        >>> result.passed
        True
    """

    def __init__(
        self,
        expected: Any,
        field: str = None,
        case_sensitive: bool = True,
    ):
        """
        Initialize ContainsEvaluator.

        Args:
            expected: Value or substring that should be contained.
            field: Field name in output to check. If None, checks entire output.
            case_sensitive: Whether to perform case-sensitive matching.
        """
        self.expected = expected
        self.field = field
        self.case_sensitive = case_sensitive

    def evaluate(
        self,
        test_case: Dict[str, Any],
        output: Dict[str, Any],
    ) -> EvaluationResult:
        """
        Evaluate if output contains expected value.

        Args:
            test_case: Test case (not used, expected is set in constructor).
            output: Actual output to evaluate.

        Returns:
            EvaluationResult with score 1.0 if contains, 0.0 otherwise.

        Raises:
            KeyError: If field specified but not in output.
            TypeError: If output type doesn't support containment check.
        """
        # Get actual value
        if self.field is None:
            actual = output
        else:
            if self.field not in output:
                raise KeyError(
                    f"Output missing '{self.field}' field. "
                    f"Available fields: {list(output.keys())}"
                )
            actual = output[self.field]

        # Perform containment check
        try:
            if isinstance(actual, str) and isinstance(self.expected, str):
                # String substring matching
                if self.case_sensitive:
                    contains = self.expected in actual
                else:
                    contains = self.expected.lower() in actual.lower()
            elif isinstance(actual, (list, tuple, set)):
                # Collection membership
                contains = self.expected in actual
            else:
                # For other types, convert to string and check
                actual_str = str(actual)
                expected_str = str(self.expected)
                if self.case_sensitive:
                    contains = expected_str in actual_str
                else:
                    contains = expected_str.lower() in actual_str.lower()

        except TypeError as e:
            raise TypeError(
                f"Cannot perform containment check on type {type(actual).__name__}: {e}"
            )

        return EvaluationResult(
            score=1.0 if contains else 0.0,
            passed=contains,
            reason=(
                f"Output {'contains' if contains else 'does not contain'} "
                f"expected value '{self.expected}'"
            ),
            metadata={
                "expected": self.expected,
                "actual": actual,
                "field": self.field,
                "case_sensitive": self.case_sensitive,
            },
        )
