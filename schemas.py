"""Shared data structures for AutoCoder-Agent."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from project_plan import ProjectPlan


@dataclass(frozen=True)
class CodeGenerationResult:
    """Result returned after generating and saving Python code."""

    user_request: str
    filename: str
    code: str
    tool_output: str


@dataclass(frozen=True)
class CodeRunResult:
    """Result returned after generating, saving, and executing Python code."""

    user_request: str
    filename: str
    code: str
    save_tool_output: str
    execution: dict[str, Any]
    phase: str = "generation"


@dataclass(frozen=True)
class AutoCoderResult:
    """Result returned after one generate-run cycle and optional repair-run cycles."""

    user_request: str
    filename: str
    runs: tuple[CodeRunResult, ...]

    @property
    def final_run(self) -> CodeRunResult:
        """Return the last execution attempt."""
        return self.runs[-1]

    @property
    def succeeded(self) -> bool:
        """Return True when the final execution attempt succeeded."""
        return bool(self.final_run.execution["succeeded"])

    @property
    def repaired(self) -> bool:
        """Return True when a repair attempt was performed."""
        return len(self.runs) > 1

    @property
    def repair_attempts(self) -> int:
        """Return how many repair attempts were performed."""
        return max(0, len(self.runs) - 1)


@dataclass(frozen=True)
class ProjectRunResult:
    """Result returned after writing and executing a multi-file project plan."""

    user_request: str
    plan: ProjectPlan
    tool_outputs: tuple[str, ...]
    file_listing: str
    execution: dict[str, Any]
    phase: str = "generation"


@dataclass(frozen=True)
class ProjectAutoCoderResult:
    """Result returned after multi-file generation and optional repair cycles."""

    user_request: str
    runs: tuple[ProjectRunResult, ...]

    @property
    def final_run(self) -> ProjectRunResult:
        """Return the last project execution attempt."""
        return self.runs[-1]

    @property
    def succeeded(self) -> bool:
        """Return True when the final project execution attempt succeeded."""
        return bool(self.final_run.execution["succeeded"])

    @property
    def repaired(self) -> bool:
        """Return True when at least one repair attempt was performed."""
        return len(self.runs) > 1

    @property
    def repair_attempts(self) -> int:
        """Return how many repair attempts were performed."""
        return max(0, len(self.runs) - 1)


__all__ = [
    "AutoCoderResult",
    "CodeGenerationResult",
    "CodeRunResult",
    "ProjectAutoCoderResult",
    "ProjectRunResult",
]
