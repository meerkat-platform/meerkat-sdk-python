"""
RegexEvaluator - Checks if output matches a regular expression pattern.
"""

import re
from typing import Any, Dict, Optional, Pattern

from meerkat.evaluators.base import Evaluator, EvaluationResult


class RegexEvaluator(Evaluator):
    """
    Evaluator that checks if output matches a regular expression pattern.

    Useful for validating format constraints like email addresses, phone numbers,
    URLs, dates, or any structured text format.

    Args:
        pattern: Regular expression pattern (string or compiled Pattern).
        field: Field name in output to check. If None, checks entire output.
        flags: Regular expression flags (e.g., re.IGNORECASE, re.MULTILINE).
            Only used if pattern is a string.
        full_match: If True, requires entire string to match (re.fullmatch).
            If False, allows partial match (re.search). Defaults to False.

    Examples:
        >>> # Email validation
        >>> evaluator = RegexEvaluator(
        ...     pattern=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\.[a-zA-Z]{2,}$'
        ... )
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output="user@example.com"
        ... )
        >>> result.passed
        True

        >>> # URL validation with case-insensitive matching
        >>> evaluator = RegexEvaluator(
        ...     pattern=r'https?://',
        ...     flags=re.IGNORECASE
        ... )
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output="Visit HTTPS://example.com"
        ... )
        >>> result.passed
        True

        >>> # Date format (YYYY-MM-DD) with full match
        >>> evaluator = RegexEvaluator(
        ...     pattern=r'\\\\d{4}-\\\\d{2}-\\\\d{2}',
        ...     field="date",
        ...     full_match=True
        ... )
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output={"date": "2024-01-15"}
        ... )
        >>> result.passed
        True
    """

    def __init__(
        self,
        pattern: str | Pattern,
        field: str = None,
        flags: int = 0,
        full_match: bool = False,
    ):
        """
        Initialize RegexEvaluator.

        Args:
            pattern: Regular expression pattern (string or compiled Pattern).
            field: Field name in output to check. If None, checks entire output.
            flags: Regular expression flags (only used if pattern is string).
            full_match: If True, requires full string match. If False, allows partial.
        """
        if isinstance(pattern, str):
            self.pattern = re.compile(pattern, flags)
            self.pattern_str = pattern
        else:
            self.pattern = pattern
            self.pattern_str = pattern.pattern

        self.field = field
        self.full_match = full_match

    def evaluate(
        self,
        test_case: Dict[str, Any],
        output: Dict[str, Any],
    ) -> EvaluationResult:
        """
        Evaluate if output matches the regex pattern.

        Args:
            test_case: Test case (not used, pattern is set in constructor).
            output: Actual output to evaluate.

        Returns:
            EvaluationResult with score 1.0 if matches, 0.0 otherwise.

        Raises:
            KeyError: If field specified but not in output.
            TypeError: If output cannot be converted to string.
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

        # Convert to string if needed
        if not isinstance(actual, str):
            try:
                actual_str = str(actual)
            except Exception as e:
                raise TypeError(f"Cannot convert {type(actual).__name__} to string: {e}")
        else:
            actual_str = actual

        # Perform regex match
        if self.full_match:
            match = self.pattern.fullmatch(actual_str)
        else:
            match = self.pattern.search(actual_str)

        matches = match is not None

        # Extract matched groups if any
        matched_groups = None
        if match:
            matched_groups = match.groups() if match.groups() else match.group(0)

        return EvaluationResult(
            score=1.0 if matches else 0.0,
            passed=matches,
            reason=(
                f"Output {'matches' if matches else 'does not match'} "
                f"pattern '{self.pattern_str}'"
            ),
            metadata={
                "pattern": self.pattern_str,
                "actual": actual_str,
                "field": self.field,
                "full_match": self.full_match,
                "matched_groups": matched_groups,
            },
        )
