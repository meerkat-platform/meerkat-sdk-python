"""Tests for ExactMatchEvaluator."""

import pytest

from meerkat.evaluators.exact_match import ExactMatchEvaluator


class TestExactMatchEvaluator:
    """Tests for ExactMatchEvaluator."""

    def test_exact_match_strings(self) -> None:
        """Test exact match with strings."""
        evaluator = ExactMatchEvaluator()

        result = evaluator.evaluate(
            test_case={"expected": "hello"},
            output="hello",
        )

        assert result.passed is True
        assert result.score == 1.0
        assert "matches" in result.reason

    def test_exact_match_numbers(self) -> None:
        """Test exact match with numbers."""
        evaluator = ExactMatchEvaluator()

        result = evaluator.evaluate(
            test_case={"expected": 42},
            output=42,
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_exact_match_dictionaries(self) -> None:
        """Test exact match with nested dictionaries."""
        evaluator = ExactMatchEvaluator()

        result = evaluator.evaluate(
            test_case={"expected": {"a": 1, "b": {"c": 2}}},
            output={"a": 1, "b": {"c": 2}},
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_exact_match_lists(self) -> None:
        """Test exact match with lists."""
        evaluator = ExactMatchEvaluator()

        result = evaluator.evaluate(
            test_case={"expected": [1, 2, 3]},
            output=[1, 2, 3],
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_mismatch_strings(self) -> None:
        """Test mismatch with strings."""
        evaluator = ExactMatchEvaluator()

        result = evaluator.evaluate(
            test_case={"expected": "hello"},
            output="world",
        )

        assert result.passed is False
        assert result.score == 0.0
        assert "does not match" in result.reason

    def test_mismatch_numbers(self) -> None:
        """Test mismatch with different numbers."""
        evaluator = ExactMatchEvaluator()

        result = evaluator.evaluate(
            test_case={"expected": 42},
            output=43,
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_mismatch_types(self) -> None:
        """Test mismatch when types differ."""
        evaluator = ExactMatchEvaluator()

        result = evaluator.evaluate(
            test_case={"expected": "42"},
            output=42,
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_match_specific_field(self) -> None:
        """Test matching a specific field in output."""
        evaluator = ExactMatchEvaluator(field="answer")

        result = evaluator.evaluate(
            test_case={"expected": "Paris"},
            output={"answer": "Paris", "confidence": 0.95},
        )

        assert result.passed is True
        assert result.score == 1.0
        assert result.metadata["field"] == "answer"

    def test_mismatch_specific_field(self) -> None:
        """Test mismatch on specific field."""
        evaluator = ExactMatchEvaluator(field="answer")

        result = evaluator.evaluate(
            test_case={"expected": "Paris"},
            output={"answer": "London", "confidence": 0.95},
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_custom_expected_field(self) -> None:
        """Test using custom expected field name."""
        evaluator = ExactMatchEvaluator(expected_field="correct_answer")

        result = evaluator.evaluate(
            test_case={"correct_answer": "test"},
            output="test",
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_missing_expected_field_raises_error(self) -> None:
        """Test error when expected field missing from test_case."""
        evaluator = ExactMatchEvaluator()

        with pytest.raises(ValueError, match="Test case missing 'expected' field"):
            evaluator.evaluate(
                test_case={"wrong_field": "value"},
                output="value",
            )

    def test_missing_output_field_raises_error(self) -> None:
        """Test error when specified field missing from output."""
        evaluator = ExactMatchEvaluator(field="answer")

        with pytest.raises(KeyError, match="Output missing 'answer' field"):
            evaluator.evaluate(
                test_case={"expected": "test"},
                output={"wrong_field": "test"},
            )

    def test_metadata_contains_values(self) -> None:
        """Test metadata contains expected and actual values."""
        evaluator = ExactMatchEvaluator()

        result = evaluator.evaluate(
            test_case={"expected": "foo"},
            output="bar",
        )

        assert result.metadata["expected"] == "foo"
        assert result.metadata["actual"] == "bar"
        assert result.metadata["field"] is None

    def test_case_sensitive_match(self) -> None:
        """Test matching is case-sensitive by default."""
        evaluator = ExactMatchEvaluator()

        result = evaluator.evaluate(
            test_case={"expected": "Hello"},
            output="hello",
        )

        assert result.passed is False
        assert result.score == 0.0
