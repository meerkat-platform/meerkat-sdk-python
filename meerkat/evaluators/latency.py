"""
LatencyEvaluator - Checks if execution latency is within acceptable threshold.
"""

from typing import Any, Dict

from meerkat.evaluators.base import Evaluator, EvaluationResult


class LatencyEvaluator(Evaluator):
    """
    Evaluator that checks if execution latency is within an acceptable threshold.

    Measures performance against SLA requirements. Useful for ensuring
    agents and API calls meet latency constraints.

    Args:
        max_latency: Maximum acceptable latency in milliseconds.
        field: Field name in output containing latency. Defaults to "duration_ms".
            Can also use "latency_ms", "elapsed_ms", or custom field.

    Examples:
        >>> # Check API latency under 500ms
        >>> evaluator = LatencyEvaluator(max_latency=500)
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output={"duration_ms": 350, "result": "success"}
        ... )
        >>> result.passed
        True
        >>> result.score
        1.0

        >>> # Failed latency check
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output={"duration_ms": 750}
        ... )
        >>> result.passed
        False

        >>> # Custom latency field
        >>> evaluator = LatencyEvaluator(
        ...     max_latency=1000,
        ...     field="response_time_ms"
        ... )
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output={"response_time_ms": 950}
        ... )
        >>> result.passed
        True
    """

    def __init__(
        self,
        max_latency: float,
        field: str = "duration_ms",
    ):
        """
        Initialize LatencyEvaluator.

        Args:
            max_latency: Maximum acceptable latency in milliseconds.
            field: Field name in output containing latency value.

        Raises:
            ValueError: If max_latency is negative.
        """
        if max_latency < 0:
            raise ValueError(f"max_latency must be non-negative, got {max_latency}")

        self.max_latency = max_latency
        self.field = field

    def evaluate(
        self,
        test_case: Dict[str, Any],
        output: Dict[str, Any],
    ) -> EvaluationResult:
        """
        Evaluate if latency is within acceptable threshold.

        Args:
            test_case: Test case (not used, threshold set in constructor).
            output: Output containing latency measurement in `field`.

        Returns:
            EvaluationResult with score based on latency vs threshold.
                Score is 1.0 if latency <= max_latency, decreasing gradually
                for values slightly over threshold.

        Raises:
            KeyError: If field not in output.
            ValueError: If latency value is not numeric or negative.
        """
        if self.field not in output:
            raise KeyError(
                f"Output missing '{self.field}' field. "
                f"Available fields: {list(output.keys())}"
            )

        actual_latency = output[self.field]

        # Validate latency value
        try:
            actual_latency = float(actual_latency)
        except (ValueError, TypeError) as e:
            raise ValueError(
                f"Latency value must be numeric, got {type(actual_latency).__name__}: {e}"
            )

        if actual_latency < 0:
            raise ValueError(f"Latency cannot be negative, got {actual_latency}")

        # Calculate score
        # - 1.0 if latency <= max_latency
        # - Decreasing score for latency above threshold
        # - 0.0 if latency >= 2 * max_latency
        passed = actual_latency <= self.max_latency

        if passed:
            score = 1.0
        else:
            # Gradual degradation: score decreases linearly from 1.0 to 0.0
            # as latency goes from max_latency to 2 * max_latency
            overage = actual_latency - self.max_latency
            max_overage = self.max_latency  # Allow up to 2x before score = 0
            score = max(0.0, 1.0 - (overage / max_overage))

        return EvaluationResult(
            score=score,
            passed=passed,
            reason=(
                f"Latency {actual_latency:.2f}ms is "
                f"{'within' if passed else 'above'} "
                f"threshold of {self.max_latency:.2f}ms"
            ),
            metadata={
                "actual_latency_ms": actual_latency,
                "max_latency_ms": self.max_latency,
                "overage_ms": max(0, actual_latency - self.max_latency),
                "field": self.field,
            },
        )
