"""Python code execution support for AutoCoder-Agent."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

from config import DEFAULT_PYTHON_COMMAND


@dataclass(frozen=True)
class ExecutionResult:
    """Structured result returned after running a Python file."""

    command: list[str]
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False

    @property
    def succeeded(self) -> bool:
        """Return True when the process completed successfully."""
        return self.returncode == 0 and not self.timed_out

    @property
    def error_text(self) -> str:
        """Return the most useful error text for debugging."""
        if self.timed_out:
            return "Execution timed out."
        return self.stderr.strip()


class PythonExecutor:
    """Run Python files inside a controlled workspace directory."""

    def __init__(
        self,
        workspace_dir: str | Path = "workspace",
        python_command: str = DEFAULT_PYTHON_COMMAND,
        timeout_seconds: int = 10,
    ) -> None:
        self.workspace_dir = Path(workspace_dir).resolve()
        self.python_command = python_command
        self.timeout_seconds = timeout_seconds

    def run_file(self, filename: str = "main.py") -> ExecutionResult:
        """Run a Python file from the workspace and return a structured result."""
        file_path = self.workspace_dir / filename
        command = [self.python_command, str(file_path)]

        if not file_path.exists():
            return ExecutionResult(
                command=command,
                returncode=1,
                stdout="",
                stderr=f"Python file not found: {file_path}",
            )

        try:
            completed = subprocess.run(
                command,
                cwd=self.workspace_dir,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            return ExecutionResult(
                command=command,
                returncode=124,
                stdout=exc.stdout or "",
                stderr=exc.stderr or "",
                timed_out=True,
            )

        return ExecutionResult(
            command=command,
            returncode=completed.returncode,
            stdout=completed.stdout,
            stderr=completed.stderr,
        )


__all__ = ["ExecutionResult", "PythonExecutor"]
