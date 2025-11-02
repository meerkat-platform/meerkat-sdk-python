"""
ExactMatchEvaluator - Checks if output exactly matches expected value.
"""

from typing import Any, Dict

from meerkat.evaluators.base import Evaluator, EvaluationResult


class ExactMatchEvaluator(Evaluator):
    """
    Evaluator that checks if output exactly matches an expected value.

    Performs deep equality comparison, supporting nested dictionaries and lists.
    Useful for validating structured outputs like JSON responses.

    Args:
        field: Field name in output to compare. If None, compares entire output.
        expected_field: Field name in test_case containing expected value.
            Defaults to "expected".

    Examples:
        >>> evaluator = ExactMatchEvaluator()
        >>> result = evaluator.evaluate(
        ...     test_case={"expected": {"status": "success"}},
        ...     output={"status": "success"}
        ... )
        >>> result.passed
        True

        >>> # Compare specific field
        >>> evaluator = ExactMatchEvaluator(field="answer")
        >>> result = evaluator.evaluate(
        ...     test_case={"expected": "Paris"},
        ...     output={"answer": "Paris", "confidence": 0.95}
        ... )
        >>> result.passed
        True
    """

    def __init__(
        self,
        field: str = None,
        expected_field: str = "expected",
    ):
        """
        Initialize ExactMatchEvaluator.

        Args:
            field: Field name in output to compare. If None, compares entire output.
            expected_field: Field name in test_case containing expected value.
        """
        self.field = field
        self.expected_field = expected_field

    def evaluate(
        self,
        test_case: Dict[str, Any],
        output: Dict[str, Any],
    ) -> EvaluationResult:
        """
        Evaluate if output matches expected value.

        Args:
            test_case: Test case with expected value in `expected_field`.
            output: Actual output to evaluate.

        Returns:
            EvaluationResult with score 1.0 if match, 0.0 otherwise.

        Raises:
            ValueError: If expected_field not in test_case.
            KeyError: If field specified but not in output.
        """
        if self.expected_field not in test_case:
            raise ValueError(
                f"Test case missing '{self.expected_field}' field. "
                f"Available fields: {list(test_case.keys())}"
            )

        expected = test_case[self.expected_field]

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

        # Deep equality check
        matches = actual == expected

        return EvaluationResult(
            score=1.0 if matches else 0.0,
            passed=matches,
            reason=(
                f"Output {'matches' if matches else 'does not match'} expected value"
            ),
            metadata={
                "expected": expected,
                "actual": actual,
                "field": self.field,
            },
        )
