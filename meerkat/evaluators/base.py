"""
Base classes for Meerkat evaluators.

This module provides the abstract base class and result dataclass that all
evaluators must implement or return.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class EvaluationResult:
    """
    Result of an evaluation.

    Contains the evaluation score, pass/fail status, explanation, and optional metadata.

    Attributes:
        score: Evaluation score between 0.0 (worst) and 1.0 (best).
        passed: Whether the evaluation passed.
        reason: Human-readable explanation of the result.
        metadata: Optional additional information about the evaluation.

    Examples:
        >>> result = EvaluationResult(
        ...     score=1.0,
        ...     passed=True,
        ...     reason="Output matches expected value",
        ...     metadata={"expected": "hello", "actual": "hello"}
        ... )
        >>> print(result.score)
        1.0
    """

    score: float
    passed: bool
    reason: str
    metadata: Optional[Dict[str, Any]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Validate score is in range [0.0, 1.0]."""
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"Score must be between 0.0 and 1.0, got {self.score}")


class Evaluator(ABC):
    """
    Abstract base class for all evaluators.

    Evaluators assess the quality of agent outputs against expected criteria.
    Subclasses must implement the `evaluate` method.

    Examples:
        >>> class CustomEvaluator(Evaluator):
        ...     def evaluate(self, test_case, output):
        ...         matches = output.get("answer") == test_case.get("expected")
        ...         return EvaluationResult(
        ...             score=1.0 if matches else 0.0,
        ...             passed=matches,
        ...             reason="Match" if matches else "Mismatch"
        ...         )
    """

    @abstractmethod
    def evaluate(
        self,
        test_case: Dict[str, Any],
        output: Dict[str, Any],
    ) -> EvaluationResult:
        """
        Evaluate an output against a test case.

        Args:
            test_case: Test case containing expected values or criteria.
                Typically includes fields like "input", "expected", "criteria", etc.
            output: Actual output from the agent/system being evaluated.
                Typically includes fields like "result", "answer", "data", etc.

        Returns:
            EvaluationResult with score, pass/fail status, and explanation.

        Raises:
            ValueError: If test_case or output are invalid.
            TypeError: If inputs are not dictionaries.
        """
        pass
