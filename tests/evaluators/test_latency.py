"""Tests for LatencyEvaluator."""

import pytest

from meerkat.evaluators.latency import LatencyEvaluator


class TestLatencyEvaluator:
    """Tests for LatencyEvaluator."""

    def test_latency_under_threshold(self) -> None:
        """Test latency under threshold passes."""
        evaluator = LatencyEvaluator(max_latency=500)

        result = evaluator.evaluate(
            test_case={},
            output={"duration_ms": 350},
        )

        assert result.passed is True
        assert result.score == 1.0
        assert "within" in result.reason
        assert result.metadata["actual_latency_ms"] == 350
        assert result.metadata["overage_ms"] == 0

    def test_latency_exactly_at_threshold(self) -> None:
        """Test latency exactly at threshold passes."""
        evaluator = LatencyEvaluator(max_latency=500)

        result = evaluator.evaluate(
            test_case={},
            output={"duration_ms": 500},
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_latency_above_threshold(self) -> None:
        """Test latency above threshold fails."""
        evaluator = LatencyEvaluator(max_latency=500)

        result = evaluator.evaluate(
            test_case={},
            output={"duration_ms": 750},
        )

        assert result.passed is False
        assert result.score < 1.0  # Gradual degradation
        assert result.score > 0.0  # Not zero yet
        assert "above" in result.reason
        assert result.metadata["overage_ms"] == 250

    def test_latency_double_threshold(self) -> None:
        """Test latency at 2x threshold gets score 0.0."""
        evaluator = LatencyEvaluator(max_latency=500)

        result = evaluator.evaluate(
            test_case={},
            output={"duration_ms": 1000},
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_latency_beyond_double_threshold(self) -> None:
        """Test latency beyond 2x threshold still gets score 0.0."""
        evaluator = LatencyEvaluator(max_latency=500)

        result = evaluator.evaluate(
            test_case={},
            output={"duration_ms": 1500},
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_gradual_score_degradation(self) -> None:
        """Test score degrades linearly between threshold and 2x threshold."""
        evaluator = LatencyEvaluator(max_latency=100)

        # At threshold: score = 1.0
        result1 = evaluator.evaluate({}, {"duration_ms": 100})
        assert result1.score == 1.0

        # Midway between threshold and 2x: score ≈ 0.5
        result2 = evaluator.evaluate({}, {"duration_ms": 150})
        assert 0.4 <= result2.score <= 0.6

        # At 2x threshold: score = 0.0
        result3 = evaluator.evaluate({}, {"duration_ms": 200})
        assert result3.score == 0.0

    def test_custom_field_name(self) -> None:
        """Test using custom field name."""
        evaluator = LatencyEvaluator(max_latency=1000, field="response_time_ms")

        result = evaluator.evaluate(
            test_case={},
            output={"response_time_ms": 750, "other": "data"},
        )

        assert result.passed is True
        assert result.score == 1.0
        assert result.metadata["field"] == "response_time_ms"

    def test_missing_field_raises_error(self) -> None:
        """Test error when duration field missing."""
        evaluator = LatencyEvaluator(max_latency=500)

        with pytest.raises(KeyError, match="Output missing 'duration_ms' field"):
            evaluator.evaluate(
                test_case={},
                output={"other_field": 100},
            )

    def test_non_numeric_latency_raises_error(self) -> None:
        """Test error when latency is not numeric."""
        evaluator = LatencyEvaluator(max_latency=500)

        with pytest.raises(ValueError, match="Latency value must be numeric"):
            evaluator.evaluate(
                test_case={},
                output={"duration_ms": "not-a-number"},
            )

    def test_negative_latency_raises_error(self) -> None:
        """Test error when latency is negative."""
        evaluator = LatencyEvaluator(max_latency=500)

        with pytest.raises(ValueError, match="Latency cannot be negative"):
            evaluator.evaluate(
                test_case={},
                output={"duration_ms": -100},
            )

    def test_float_latency(self) -> None:
        """Test latency can be float."""
        evaluator = LatencyEvaluator(max_latency=500.5)

        result = evaluator.evaluate(
            test_case={},
            output={"duration_ms": 450.25},
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_negative_max_latency_raises_error(self) -> None:
        """Test error when max_latency is negative."""
        with pytest.raises(ValueError, match="max_latency must be non-negative"):
            LatencyEvaluator(max_latency=-100)

    def test_zero_latency(self) -> None:
        """Test zero latency is valid and passes."""
        evaluator = LatencyEvaluator(max_latency=100)

        result = evaluator.evaluate(
            test_case={},
            output={"duration_ms": 0},
        )

        assert result.passed is True
        assert result.score == 1.0
