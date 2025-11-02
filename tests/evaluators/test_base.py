"""Tests for base evaluator classes."""

import pytest

from meerkat.evaluators.base import Evaluator, EvaluationResult


class TestEvaluationResult:
    """Tests for EvaluationResult dataclass."""

    def test_create_result_with_all_fields(self) -> None:
        """Test creating result with all fields."""
        result = EvaluationResult(
            score=0.85,
            passed=True,
            reason="Test passed",
            metadata={"key": "value"},
        )

        assert result.score == 0.85
        assert result.passed is True
        assert result.reason == "Test passed"
        assert result.metadata == {"key": "value"}

    def test_create_result_without_metadata(self) -> None:
        """Test creating result without metadata (should default to empty dict)."""
        result = EvaluationResult(
            score=1.0,
            passed=True,
            reason="Success",
        )

        assert result.score == 1.0
        assert result.passed is True
        assert result.reason == "Success"
        assert result.metadata == {}

    def test_score_validation_min(self) -> None:
        """Test score cannot be below 0.0."""
        with pytest.raises(ValueError, match="Score must be between 0.0 and 1.0"):
            EvaluationResult(
                score=-0.1,
                passed=False,
                reason="Invalid score",
            )

    def test_score_validation_max(self) -> None:
        """Test score cannot be above 1.0."""
        with pytest.raises(ValueError, match="Score must be between 0.0 and 1.0"):
            EvaluationResult(
                score=1.5,
                passed=False,
                reason="Invalid score",
            )

    def test_score_exactly_zero(self) -> None:
        """Test score can be exactly 0.0."""
        result = EvaluationResult(
            score=0.0,
            passed=False,
            reason="Failed",
        )
        assert result.score == 0.0

    def test_score_exactly_one(self) -> None:
        """Test score can be exactly 1.0."""
        result = EvaluationResult(
            score=1.0,
            passed=True,
            reason="Perfect",
        )
        assert result.score == 1.0

    def test_metadata_is_mutable(self) -> None:
        """Test metadata dict can be modified after creation."""
        result = EvaluationResult(
            score=0.5,
            passed=True,
            reason="Test",
        )

        result.metadata["new_key"] = "new_value"
        assert result.metadata["new_key"] == "new_value"


class TestEvaluator:
    """Tests for Evaluator abstract base class."""

    def test_cannot_instantiate_abstract_class(self) -> None:
        """Test Evaluator cannot be instantiated directly."""
        with pytest.raises(TypeError):
            Evaluator()  # type: ignore

    def test_custom_evaluator_implementation(self) -> None:
        """Test custom evaluator can be implemented."""

        class CustomEvaluator(Evaluator):
            def evaluate(self, test_case, output):
                return EvaluationResult(
                    score=1.0,
                    passed=True,
                    reason="Custom logic passed",
                )

        evaluator = CustomEvaluator()
        result = evaluator.evaluate(
            test_case={"expected": "foo"},
            output={"actual": "foo"},
        )

        assert result.score == 1.0
        assert result.passed is True

    def test_evaluator_with_state(self) -> None:
        """Test evaluator can maintain state."""

        class StatefulEvaluator(Evaluator):
            def __init__(self, threshold: float):
                self.threshold = threshold

            def evaluate(self, test_case, output):
                value = output.get("value", 0)
                passed = value >= self.threshold
                return EvaluationResult(
                    score=1.0 if passed else 0.0,
                    passed=passed,
                    reason=f"Value {value} vs threshold {self.threshold}",
                )

        evaluator = StatefulEvaluator(threshold=10.0)

        result1 = evaluator.evaluate({}, {"value": 15})
        assert result1.passed is True

        result2 = evaluator.evaluate({}, {"value": 5})
        assert result2.passed is False
