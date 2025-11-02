"""Tests for RegexEvaluator."""

import re

import pytest

from meerkat.evaluators.regex import RegexEvaluator


class TestRegexEvaluator:
    """Tests for RegexEvaluator."""

    def test_email_validation(self) -> None:
        """Test email validation with regex."""
        evaluator = RegexEvaluator(
            pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        )

        result = evaluator.evaluate(
            test_case={},
            output="user@example.com",
        )

        assert result.passed is True
        assert result.score == 1.0
        assert "matches" in result.reason

    def test_invalid_email(self) -> None:
        """Test invalid email fails validation."""
        evaluator = RegexEvaluator(
            pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
        )

        result = evaluator.evaluate(
            test_case={},
            output="not-an-email",
        )

        assert result.passed is False
        assert result.score == 0.0
        assert "does not match" in result.reason

    def test_url_pattern_partial_match(self) -> None:
        """Test URL pattern with partial match (search)."""
        evaluator = RegexEvaluator(pattern=r"https?://", full_match=False)

        result = evaluator.evaluate(
            test_case={},
            output="Visit https://example.com for more info",
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_url_pattern_full_match(self) -> None:
        """Test URL pattern with full match requirement."""
        evaluator = RegexEvaluator(
            pattern=r"https?://[a-zA-Z0-9.-]+", full_match=True
        )

        # Partial URL won't match fully
        result = evaluator.evaluate(
            test_case={},
            output="Visit https://example.com for more info",
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_date_format_validation(self) -> None:
        """Test date format (YYYY-MM-DD) validation."""
        evaluator = RegexEvaluator(
            pattern=r"\d{4}-\d{2}-\d{2}", field="date", full_match=True
        )

        result = evaluator.evaluate(
            test_case={},
            output={"date": "2024-01-15", "time": "10:30"},
        )

        assert result.passed is True
        assert result.score == 1.0
        assert result.metadata["field"] == "date"

    def test_case_insensitive_flag(self) -> None:
        """Test case-insensitive matching with flags."""
        evaluator = RegexEvaluator(pattern=r"error", flags=re.IGNORECASE)

        result = evaluator.evaluate(
            test_case={},
            output="CONNECTION ERROR",
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_multiline_flag(self) -> None:
        """Test multiline matching with flags."""
        evaluator = RegexEvaluator(pattern=r"^Error:", flags=re.MULTILINE)

        result = evaluator.evaluate(
            test_case={},
            output="Log entry\nError: Connection failed\nRetrying...",
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_compiled_pattern(self) -> None:
        """Test using pre-compiled pattern."""
        compiled = re.compile(r"\d{3}-\d{3}-\d{4}")
        evaluator = RegexEvaluator(pattern=compiled)

        result = evaluator.evaluate(
            test_case={},
            output="Call 555-123-4567",
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_no_match(self) -> None:
        """Test when pattern doesn't match."""
        evaluator = RegexEvaluator(pattern=r"\\d+")

        result = evaluator.evaluate(
            test_case={},
            output="no numbers here",
        )

        assert result.passed is False
        assert result.score == 0.0

    def test_capturing_groups(self) -> None:
        """Test matched groups are stored in metadata."""
        evaluator = RegexEvaluator(pattern=r"(\d{3})-(\d{3})-(\d{4})")

        result = evaluator.evaluate(
            test_case={},
            output="555-123-4567",
        )

        assert result.passed is True
        assert result.metadata["matched_groups"] == ("555", "123", "4567")

    def test_specific_field_in_dict(self) -> None:
        """Test pattern matching on specific field."""
        evaluator = RegexEvaluator(pattern=r"^\d+$", field="code")

        result = evaluator.evaluate(
            test_case={},
            output={"code": "12345", "message": "abc"},
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_missing_field_raises_error(self) -> None:
        """Test error when field missing from output."""
        evaluator = RegexEvaluator(pattern=r"test", field="missing")

        with pytest.raises(KeyError, match="Output missing 'missing' field"):
            evaluator.evaluate(
                test_case={},
                output={"other": "value"},
            )

    def test_non_string_output_converted(self) -> None:
        """Test non-string output is converted to string."""
        evaluator = RegexEvaluator(pattern=r"42")

        result = evaluator.evaluate(
            test_case={},
            output=12342,
        )

        assert result.passed is True
        assert result.score == 1.0

    def test_metadata_contains_pattern(self) -> None:
        """Test metadata contains pattern string."""
        evaluator = RegexEvaluator(pattern=r"test\d+")

        result = evaluator.evaluate(
            test_case={},
            output="test123",
        )

        assert result.metadata["pattern"] == r"test\d+"
        assert result.metadata["full_match"] is False
