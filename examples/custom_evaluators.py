"""
Custom Evaluators Example

This example shows how to create and use custom evaluators for testing AI outputs.

Requirements:
    pip install meerkat-ai
"""

import meerkat
from meerkat.evaluators import (
    ExactMatchEvaluator,
    ContainsEvaluator,
    RegexEvaluator,
    LatencyEvaluator,
    CostEvaluator,
)
from meerkat.evaluators.base import Evaluator, EvaluationResult
from typing import Dict, Any


# ============================================================================
# Example 1: Using Built-in Evaluators
# ============================================================================


def example_builtin_evaluators():
    """Demonstrate all built-in evaluators."""
    print("\n=== Built-in Evaluators ===\n")

    # 1. ExactMatchEvaluator
    exact = ExactMatchEvaluator(expected="Hello, World!")
    result = exact.evaluate(test_case={}, output="Hello, World!")
    print(f"ExactMatch: {result.passed} (score: {result.score})")

    # 2. ContainsEvaluator
    contains = ContainsEvaluator(expected="error", case_sensitive=False)
    result = contains.evaluate(test_case={}, output="System Error Occurred")
    print(f"Contains: {result.passed} (reason: {result.reason})")

    # 3. RegexEvaluator
    email = RegexEvaluator(pattern=r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")
    result = email.evaluate(test_case={}, output="user@example.com")
    print(f"Regex: {result.passed} (pattern matched)")

    # 4. LatencyEvaluator
    latency = LatencyEvaluator(max_latency_ms=1000, field="latency_ms")
    result = latency.evaluate(test_case={}, output={"latency_ms": 750, "result": "ok"})
    print(f"Latency: {result.passed} (score: {result.score})")

    # 5. CostEvaluator
    cost = CostEvaluator(max_cost=0.10, field="cost")
    result = cost.evaluate(test_case={}, output={"cost": 0.05})
    print(f"Cost: {result.passed} ({result.metadata['budget_percentage']:.1f}% of budget)")


# ============================================================================
# Example 2: Custom Evaluator - Sentiment Analysis
# ============================================================================


class SentimentEvaluator(Evaluator):
    """
    Custom evaluator that checks if text sentiment matches expected.

    This is a simple example. In production, you'd use a real
    sentiment analysis model.
    """

    def __init__(self, expected_sentiment: str):
        """
        Initialize evaluator.

        Args:
            expected_sentiment: Expected sentiment ("positive", "negative", "neutral")
        """
        self.expected_sentiment = expected_sentiment.lower()

    def evaluate(
        self, test_case: Dict[str, Any], output: Dict[str, Any]
    ) -> EvaluationResult:
        """Evaluate sentiment."""
        # Get text from output
        if isinstance(output, dict):
            text = output.get("text", str(output))
        else:
            text = str(output)

        # Simple sentiment detection (for demo purposes)
        text_lower = text.lower()
        positive_words = ["good", "great", "excellent", "happy", "wonderful"]
        negative_words = ["bad", "terrible", "awful", "sad", "horrible"]

        positive_count = sum(1 for word in positive_words if word in text_lower)
        negative_count = sum(1 for word in negative_words if word in text_lower)

        if positive_count > negative_count:
            detected_sentiment = "positive"
        elif negative_count > positive_count:
            detected_sentiment = "negative"
        else:
            detected_sentiment = "neutral"

        passed = detected_sentiment == self.expected_sentiment
        score = 1.0 if passed else 0.0

        return EvaluationResult(
            score=score,
            passed=passed,
            reason=f"Expected {self.expected_sentiment}, detected {detected_sentiment}",
            metadata={
                "expected": self.expected_sentiment,
                "detected": detected_sentiment,
                "positive_words": positive_count,
                "negative_words": negative_count,
            },
        )


def example_custom_sentiment():
    """Use custom sentiment evaluator."""
    print("\n=== Custom Sentiment Evaluator ===\n")

    evaluator = SentimentEvaluator(expected_sentiment="positive")

    # Test 1: Positive text
    result = evaluator.evaluate(
        test_case={},
        output="This is a great product! I'm very happy with it.",
    )
    print(f"Test 1: {result.passed} - {result.reason}")

    # Test 2: Negative text (should fail)
    result = evaluator.evaluate(
        test_case={}, output="This is terrible. I'm very sad."
    )
    print(f"Test 2: {result.passed} - {result.reason}")


# ============================================================================
# Example 3: Custom Evaluator - JSON Schema Validation
# ============================================================================


class JSONSchemaEvaluator(Evaluator):
    """Validate JSON output against a schema."""

    def __init__(self, required_fields: list):
        """
        Initialize evaluator.

        Args:
            required_fields: List of required field names
        """
        self.required_fields = required_fields

    def evaluate(
        self, test_case: Dict[str, Any], output: Dict[str, Any]
    ) -> EvaluationResult:
        """Validate JSON schema."""
        if not isinstance(output, dict):
            return EvaluationResult(
                score=0.0,
                passed=False,
                reason="Output is not a dictionary",
                metadata={"expected_type": "dict", "actual_type": type(output).__name__},
            )

        missing_fields = [field for field in self.required_fields if field not in output]

        if missing_fields:
            return EvaluationResult(
                score=0.0,
                passed=False,
                reason=f"Missing required fields: {missing_fields}",
                metadata={
                    "required_fields": self.required_fields,
                    "missing_fields": missing_fields,
                },
            )

        return EvaluationResult(
            score=1.0,
            passed=True,
            reason="All required fields present",
            metadata={"required_fields": self.required_fields, "output_fields": list(output.keys())},
        )


def example_custom_json_schema():
    """Use custom JSON schema evaluator."""
    print("\n=== Custom JSON Schema Evaluator ===\n")

    evaluator = JSONSchemaEvaluator(required_fields=["name", "age", "email"])

    # Test 1: Valid JSON
    result = evaluator.evaluate(
        test_case={}, output={"name": "John", "age": 30, "email": "john@example.com"}
    )
    print(f"Test 1: {result.passed} - {result.reason}")

    # Test 2: Missing field
    result = evaluator.evaluate(test_case={}, output={"name": "John", "age": 30})
    print(f"Test 2: {result.passed} - {result.reason}")


# ============================================================================
# Example 4: Chaining Evaluators
# ============================================================================


def example_chaining_evaluators():
    """Chain multiple evaluators together."""
    print("\n=== Chaining Evaluators ===\n")

    # Evaluate AI response for multiple criteria
    evaluators = [
        ContainsEvaluator(expected="Python", case_sensitive=False),
        LatencyEvaluator(max_latency_ms=2000, field="latency_ms"),
        CostEvaluator(max_cost=0.01, field="cost"),
    ]

    output = {
        "text": "Python is a programming language",
        "latency_ms": 1500,
        "cost": 0.005,
    }

    all_passed = True
    for i, evaluator in enumerate(evaluators, 1):
        result = evaluator.evaluate(test_case={}, output=output)
        print(f"Evaluator {i}: {result.passed} - {result.reason}")
        all_passed = all_passed and result.passed

    print(f"\nOverall: {'✓ All checks passed' if all_passed else '✗ Some checks failed'}")


# ============================================================================
# Example 5: Using Evaluators in Testing Workflow
# ============================================================================


def example_testing_workflow():
    """Simulate a testing workflow with evaluators."""
    print("\n=== Testing Workflow ===\n")

    # Initialize Meerkat
    client = meerkat.init()

    # Test cases
    test_cases = [
        {"input": "Explain AI", "expected_contains": "artificial intelligence"},
        {"input": "What is Python?", "expected_contains": "programming"},
    ]

    # Mock AI responses
    ai_responses = [
        {"text": "AI stands for artificial intelligence", "cost": 0.002, "latency_ms": 800},
        {"text": "Python is a programming language", "cost": 0.003, "latency_ms": 1200},
    ]

    # Evaluators
    content_eval = ContainsEvaluator(expected="", case_sensitive=False)
    cost_eval = CostEvaluator(max_cost=0.01)
    latency_eval = LatencyEvaluator(max_latency_ms=2000)

    results = []
    for i, (test_case, response) in enumerate(zip(test_cases, ai_responses), 1):
        print(f"Test {i}: {test_case['input']}")

        # Create trace
        trace_id = client.trace(
            name=f"test-{i}",
            input_data=test_case,
            tags=["test"],
        )

        # Evaluate
        content_eval.expected = test_case["expected_contains"]
        content_result = content_eval.evaluate(test_case={}, output=response["text"])

        cost_result = cost_eval.evaluate(test_case={}, output=response)
        latency_result = latency_eval.evaluate(test_case={}, output=response)

        passed = all([content_result.passed, cost_result.passed, latency_result.passed])

        # Update trace
        client.update_trace(
            trace_id=trace_id,
            output_data=response,
            metadata={
                "test_passed": passed,
                "content_check": content_result.passed,
                "cost_check": cost_result.passed,
                "latency_check": latency_result.passed,
            },
        )

        results.append(passed)
        print(f"  Content: {content_result.passed}")
        print(f"  Cost: {cost_result.passed}")
        print(f"  Latency: {latency_result.passed}")
        print(f"  → {'PASS' if passed else 'FAIL'}\n")

    print(f"Results: {sum(results)}/{len(results)} tests passed")

    # Flush
    meerkat.flush()


def main():
    """Run all examples."""
    print("\n" + "=" * 60)
    print("Custom Evaluators Examples")
    print("=" * 60)

    example_builtin_evaluators()
    example_custom_sentiment()
    example_custom_json_schema()
    example_chaining_evaluators()
    example_testing_workflow()

    print("\n" + "=" * 60)
    print("View test traces: meerkat ui")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
