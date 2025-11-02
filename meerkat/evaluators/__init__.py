"""
Meerkat Evaluators - Built-in evaluators for assessing agent quality.

This module provides evaluators to assess the quality of agent outputs against
expected criteria. Evaluators can be used standalone or as part of evaluation
pipelines.

Available evaluators:
    - ExactMatchEvaluator: Output exactly matches expected value
    - ContainsEvaluator: Output contains substring or value
    - RegexEvaluator: Output matches regex pattern
    - LatencyEvaluator: Execution time under threshold
    - CostEvaluator: Cost under budget

Base classes:
    - Evaluator: Abstract base class for custom evaluators
    - EvaluationResult: Result of an evaluation

Examples:
    >>> from meerkat.evaluators import LatencyEvaluator
    >>> evaluator = LatencyEvaluator(max_latency=500)
    >>> result = evaluator.evaluate(
    ...     test_case={},
    ...     output={"duration_ms": 350}
    ... )
    >>> print(result.passed)
    True

    >>> # Custom evaluator
    >>> from meerkat.evaluators import Evaluator, EvaluationResult
    >>> class CustomEvaluator(Evaluator):
    ...     def evaluate(self, test_case, output):
    ...         return EvaluationResult(
    ...             score=1.0,
    ...             passed=True,
    ...             reason="Custom logic passed"
    ...         )
"""

from meerkat.evaluators.base import Evaluator, EvaluationResult
from meerkat.evaluators.contains import ContainsEvaluator
from meerkat.evaluators.cost import CostEvaluator
from meerkat.evaluators.exact_match import ExactMatchEvaluator
from meerkat.evaluators.latency import LatencyEvaluator
from meerkat.evaluators.regex import RegexEvaluator

__all__ = [
    # Base classes
    "Evaluator",
    "EvaluationResult",
    # Evaluators
    "ExactMatchEvaluator",
    "ContainsEvaluator",
    "RegexEvaluator",
    "LatencyEvaluator",
    "CostEvaluator",
]
