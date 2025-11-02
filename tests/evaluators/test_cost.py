"""Tests for CostEvaluator."""

import pytest

from meerkat.evaluators.cost import CostEvaluator


class TestCostEvaluator:
    """Tests for CostEvaluator."""

    def test_cost_under_budget(self) -> None:
        """Test cost under budget passes."""
        evaluator = CostEvaluator(max_cost=0.10)

        result = evaluator.evaluate(
            test_case={},
            output={"cost": 0.05},
        )

        assert result.passed is True
        assert result.score == 1.0
        assert "within" in result.reason
        assert result.metadata["actual_cost"] == 0.05
        assert result.metadata["overage"] == 0
        assert result.metadata["budget_percentage"] == 50.0

    def test_cost_exactly_at_budget(self) -> None:
        """Test cost exactly at budget passes."""
        evaluator = CostEvaluator(max_cost=0.10)

        result = evaluator.evaluate(
            test_case={},
            output={"cost": 0.10},
        )

        assert result.passed is True
        assert result.score == 1.0
        assert result.metadata["budget_percentage"] == 100.0

    def test_cost_above_budget(self) -> None:
        """Test cost above budget fails."""
        evaluator = CostEvaluator(max_cost=0.10)

        result = evaluator.evaluate(
            test_case={},
            output={"cost": 0.15},
        )

        assert result.passed is False
        assert result.score < 1.0  # Gradual degradation
        assert result.score > 0.0  # Not zero yet
        assert "above" in result.reason
        assert pytest.approx(result.metadata["overage"], rel=1e-9) == 0.05
        assert pytest.approx(result.metadata["budget_percentage"], rel=1e-9) == 150.0

    def test_cost_double_budget(self) -> None:
        """Test cost at 2x budget gets score 0.0."""
        evaluator = CostEvaluator(max_cost=0.10)

        result = evaluator.evaluate(
            test_case={},
            output={"cost": 0.20},
        )

        assert result.passed is False
        assert result.score == 0.0
        assert result.metadata["budget_percentage"] == 200.0

    def test_cost_beyond_double_budget(self) -> None:
        """Test cost beyond 2x budget still gets score 0.0."""
        evaluator = CostEvaluator(max_cost=0.10)

        result = evaluator.evaluate(
            test_case={},
            output={"cost": 0.30},
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_gradual_score_degradation(self) -> None:
        """Test score degrades linearly between budget and 2x budget."""
        evaluator = CostEvaluator(max_cost=1.00)

        # At budget: score = 1.0
        result1 = evaluator.evaluate({}, {"cost": 1.00})
        assert result1.score == 1.0

        # Midway between budget and 2x: score ≈ 0.5
        result2 = evaluator.evaluate({}, {"cost": 1.50})
        assert 0.4 <= result2.score <= 0.6

        # At 2x budget: score = 0.0
        result3 = evaluator.evaluate({}, {"cost": 2.00})
        assert result3.score == 0.0

    def test_custom_field_name(self) -> None:
        """Test using custom field name."""
        evaluator = CostEvaluator(max_cost=1.00, field="total_cost_usd")

        result = evaluator.evaluate(
            test_case={},
            output={"total_cost_usd": 0.75, "other": "data"},
        )

        assert result.passed is True
        assert result.score == 1.0
        assert result.metadata["field"] == "total_cost_usd"

    def test_missing_field_raises_error(self) -> None:
        """Test error when cost field missing."""
        evaluator = CostEvaluator(max_cost=1.00)

        with pytest.raises(KeyError, match="Output missing 'cost' field"):
            evaluator.evaluate(
                test_case={},
                output={"other_field": 0.50},
            )

    def test_non_numeric_cost_raises_error(self) -> None:
        """Test error when cost is not numeric."""
        evaluator = CostEvaluator(max_cost=1.00)

        with pytest.raises(ValueError, match="Cost value must be numeric"):
            evaluator.evaluate(
                test_case={},
                output={"cost": "not-a-number"},
            )

    def test_negative_cost_raises_error(self) -> None:
        """Test error when cost is negative."""
        evaluator = CostEvaluator(max_cost=1.00)

        with pytest.raises(ValueError, match="Cost cannot be negative"):
            evaluator.evaluate(
                test_case={},
                output={"cost": -0.50},
            )

    def test_float_cost(self) -> None:
        """Test cost can be float."""
        evaluator = CostEvaluator(max_cost=0.123)

        result = evaluator.evaluate(
            test_case={},
            output={"cost": 0.056},
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_negative_max_cost_raises_error(self) -> None:
        """Test error when max_cost is negative."""
        with pytest.raises(ValueError, match="max_cost must be non-negative"):
            CostEvaluator(max_cost=-1.00)

    def test_zero_cost(self) -> None:
        """Test zero cost is valid and passes."""
        evaluator = CostEvaluator(max_cost=0.10)

        result = evaluator.evaluate(
            test_case={},
            output={"cost": 0.0},
        )

        assert result.passed is True
        assert result.score == 1.0
        assert result.metadata["budget_percentage"] == 0.0

    def test_zero_budget_with_zero_cost(self) -> None:
        """Test zero budget with zero cost."""
        evaluator = CostEvaluator(max_cost=0.0)

        result = evaluator.evaluate(
            test_case={},
            output={"cost": 0.0},
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_zero_budget_with_nonzero_cost(self) -> None:
        """Test zero budget with non-zero cost fails."""
        evaluator = CostEvaluator(max_cost=0.0)

        result = evaluator.evaluate(
            test_case={},
            output={"cost": 0.01},
        )

        assert result.passed is False
        assert result.score == 0.0  # Immediately fails
