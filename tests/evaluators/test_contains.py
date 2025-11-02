"""Tests for ContainsEvaluator."""

import pytest

from meerkat.evaluators.contains import ContainsEvaluator


class TestContainsEvaluator:
    """Tests for ContainsEvaluator."""

    def test_string_contains_substring(self) -> None:
        """Test string contains substring."""
        evaluator = ContainsEvaluator(expected="error")

        result = evaluator.evaluate(
            test_case={},
            output="Connection error occurred",
        )

        assert result.passed is True
        assert result.score == 1.0
        assert "contains" in result.reason

    def test_string_does_not_contain_substring(self) -> None:
        """Test string does not contain substring."""
        evaluator = ContainsEvaluator(expected="success")

        result = evaluator.evaluate(
            test_case={},
            output="Connection error occurred",
        )

        assert result.passed is False
        assert result.score == 0.0
        assert "does not contain" in result.reason

    def test_case_sensitive_match(self) -> None:
        """Test case-sensitive matching (default)."""
        evaluator = ContainsEvaluator(expected="Error", case_sensitive=True)

        result = evaluator.evaluate(
            test_case={},
            output="connection error",
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_case_insensitive_match(self) -> None:
        """Test case-insensitive matching."""
        evaluator = ContainsEvaluator(expected="ERROR", case_sensitive=False)

        result = evaluator.evaluate(
            test_case={},
            output="connection error",
        )

        assert result.passed is True
        assert result.score == 1.0
        assert result.metadata["case_sensitive"] is False

    def test_list_contains_item(self) -> None:
        """Test list contains item."""
        evaluator = ContainsEvaluator(expected="apple", field="fruits")

        result = evaluator.evaluate(
            test_case={},
            output={"fruits": ["apple", "banana", "orange"]},
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_list_does_not_contain_item(self) -> None:
        """Test list does not contain item."""
        evaluator = ContainsEvaluator(expected="grape", field="fruits")

        result = evaluator.evaluate(
            test_case={},
            output={"fruits": ["apple", "banana", "orange"]},
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_tuple_contains_item(self) -> None:
        """Test tuple contains item."""
        evaluator = ContainsEvaluator(expected=2)

        result = evaluator.evaluate(
            test_case={},
            output=(1, 2, 3),
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_set_contains_item(self) -> None:
        """Test set contains item."""
        evaluator = ContainsEvaluator(expected="x")

        result = evaluator.evaluate(
            test_case={},
            output={"x", "y", "z"},
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_dict_converted_to_string(self) -> None:
        """Test dict output is converted to string for substring check."""
        evaluator = ContainsEvaluator(expected="key")

        result = evaluator.evaluate(
            test_case={},
            output={"key": "value"},
        )

        # Dict str representation contains "key"
        assert result.passed is True
        assert result.score == 1.0

    def test_number_converted_to_string(self) -> None:
        """Test number output is converted to string."""
        evaluator = ContainsEvaluator(expected="42")

        result = evaluator.evaluate(
            test_case={},
            output=12342,
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_specific_field_in_dict(self) -> None:
        """Test checking specific field in dict output."""
        evaluator = ContainsEvaluator(expected="success", field="status")

        result = evaluator.evaluate(
            test_case={},
            output={"status": "operation was successful", "code": 200},
        )

        assert result.passed is True
        assert result.score == 1.0
        assert result.metadata["field"] == "status"

    def test_missing_field_raises_error(self) -> None:
        """Test error when specified field missing from output."""
        evaluator = ContainsEvaluator(expected="test", field="missing_field")

        with pytest.raises(KeyError, match="Output missing 'missing_field' field"):
            evaluator.evaluate(
                test_case={},
                output={"other_field": "value"},
            )

    def test_metadata_contains_values(self) -> None:
        """Test metadata contains expected and actual values."""
        evaluator = ContainsEvaluator(expected="test")

        result = evaluator.evaluate(
            test_case={},
            output="this is a test",
        )

        assert result.metadata["expected"] == "test"
        assert result.metadata["actual"] == "this is a test"
        assert result.metadata["field"] is None
        assert result.metadata["case_sensitive"] is True

    def test_empty_string_contains_empty_string(self) -> None:
        """Test empty string contains empty string."""
        evaluator = ContainsEvaluator(expected="")

        result = evaluator.evaluate(
            test_case={},
            output="any string",
        )

        assert result.passed is True
        assert result.score == 1.0
