"""
CostEvaluator - Checks if execution cost is within budget.
"""

from typing import Any, Dict

from meerkat.evaluators.base import Evaluator, EvaluationResult


class CostEvaluator(Evaluator):
    """
    Evaluator that checks if execution cost is within budget constraints.

    Useful for monitoring LLM API costs and ensuring cost-effectiveness
    of agent operations. Can evaluate total cost or per-request cost.

    Args:
        max_cost: Maximum acceptable cost in dollars.
        field: Field name in output containing cost. Defaults to "cost".
            Can also use "total_cost", "cost_usd", or custom field.

    Examples:
        >>> # Check LLM cost under $0.10
        >>> evaluator = CostEvaluator(max_cost=0.10)
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output={"cost": 0.05, "tokens": 1000}
        ... )
        >>> result.passed
        True
        >>> result.score
        1.0

        >>> # Cost exceeded
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output={"cost": 0.15}
        ... )
        >>> result.passed
        False

        >>> # Custom cost field
        >>> evaluator = CostEvaluator(
        ...     max_cost=1.00,
        ...     field="total_cost_usd"
        ... )
        >>> result = evaluator.evaluate(
        ...     test_case={},
        ...     output={"total_cost_usd": 0.75, "duration_ms": 500}
        ... )
        >>> result.passed
        True
    """

    def __init__(
        self,
        max_cost: float,
        field: str = "cost",
    ):
        """
        Initialize CostEvaluator.

        Args:
            max_cost: Maximum acceptable cost in dollars.
            field: Field name in output containing cost value.

        Raises:
            ValueError: If max_cost is negative.
        """
        if max_cost < 0:
            raise ValueError(f"max_cost must be non-negative, got {max_cost}")

        self.max_cost = max_cost
        self.field = field

    def evaluate(
        self,
        test_case: Dict[str, Any],
        output: Dict[str, Any],
    ) -> EvaluationResult:
        """
        Evaluate if cost is within budget.

        Args:
            test_case: Test case (not used, budget set in constructor).
            output: Output containing cost in `field`.

        Returns:
            EvaluationResult with score based on cost vs budget.
                Score is 1.0 if cost <= max_cost, decreasing gradually
                for costs slightly over budget.

        Raises:
            KeyError: If field not in output.
            ValueError: If cost value is not numeric or negative.
        """
        if self.field not in output:
            raise KeyError(
                f"Output missing '{self.field}' field. "
                f"Available fields: {list(output.keys())}"
            )

        actual_cost = output[self.field]

        # Validate cost value
        try:
            actual_cost = float(actual_cost)
        except (ValueError, TypeError) as e:
            raise ValueError(
                f"Cost value must be numeric, got {type(actual_cost).__name__}: {e}"
            )

        if actual_cost < 0:
            raise ValueError(f"Cost cannot be negative, got {actual_cost}")

        # Calculate score
        # - 1.0 if cost <= max_cost
        # - Decreasing score for cost above budget
        # - 0.0 if cost >= 2 * max_cost
        passed = actual_cost <= self.max_cost

        if passed:
            score = 1.0
        else:
            # Gradual degradation: score decreases linearly from 1.0 to 0.0
            # as cost goes from max_cost to 2 * max_cost
            overage = actual_cost - self.max_cost
            max_overage = self.max_cost  # Allow up to 2x before score = 0
            if max_overage > 0:
                score = max(0.0, 1.0 - (overage / max_overage))
            else:
                # If max_cost is 0, any non-zero cost fails immediately
                score = 0.0

        # Calculate percentage over/under budget
        if self.max_cost > 0:
            budget_percentage = (actual_cost / self.max_cost) * 100
        else:
            budget_percentage = 0.0 if actual_cost == 0 else float('inf')

        return EvaluationResult(
            score=score,
            passed=passed,
            reason=(
                f"Cost ${actual_cost:.4f} is "
                f"{'within' if passed else 'above'} "
                f"budget of ${self.max_cost:.4f} ({budget_percentage:.1f}%)"
            ),
            metadata={
                "actual_cost": actual_cost,
                "max_cost": self.max_cost,
                "overage": max(0, actual_cost - self.max_cost),
                "budget_percentage": budget_percentage,
                "field": self.field,
            },
        )
