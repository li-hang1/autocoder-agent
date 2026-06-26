"""LangChain Python execution tool for AutoCoder-Agent."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

from config import DEFAULT_PYTHON_COMMAND
from executor.python_executor import PythonExecutor


class ExecutePythonInput(BaseModel):
    """Input schema for executing a Python file inside the workspace."""

    filename: str = Field(default="main.py", description="Relative Python filename inside the workspace.")


class PythonExecutorTool(BaseTool):
    """Execute Python files inside the AutoCoder workspace."""

    name: str = "execute_python"
    description: str = (
        "Execute a Python file inside the workspace and return stdout, stderr, "
        "return code, timeout status, and success status as JSON."
    )
    args_schema: type[BaseModel] = ExecutePythonInput
    workspace_dir: Path = Field(default=Path("workspace"), exclude=True)
    python_command: str = Field(default=DEFAULT_PYTHON_COMMAND, exclude=True)
    timeout_seconds: int = Field(default=10, exclude=True)

    def _run(self, filename: str = "main.py") -> str:
        """Execute a workspace Python file and return a JSON result."""
        self._validate_workspace_path(filename)

        executor = PythonExecutor(
            workspace_dir=self.workspace_dir,
            python_command=self.python_command,
            timeout_seconds=self.timeout_seconds,
        )
        result = executor.run_file(filename=filename)

        payload = {
            "command": result.command,
            "returncode": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "timed_out": result.timed_out,
            "succeeded": result.succeeded,
            "error_text": result.error_text,
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def _validate_workspace_path(self, filename: str) -> None:
        workspace_path = self.workspace_dir.resolve()
        relative_path = Path(filename)

        if relative_path.is_absolute():
            raise ValueError("filename must be a relative path inside the workspace")

        target_path = (workspace_path / relative_path).resolve()

        try:
            target_path.relative_to(workspace_path)
        except ValueError as exc:
            raise ValueError("filename cannot escape the workspace directory") from exc


__all__ = ["ExecutePythonInput", "PythonExecutorTool"]
