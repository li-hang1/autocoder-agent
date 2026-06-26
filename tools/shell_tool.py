"""Controlled shell command tool for AutoCoder-Agent."""

from __future__ import annotations

import json
import shlex
import subprocess
from pathlib import Path

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class ShellCommandInput(BaseModel):
    """Input schema for running a controlled command inside the workspace."""

    command: str = Field(description="Command to run from inside the workspace.")
    working_directory: str = Field(
        default=".",
        description="Relative working directory inside the workspace.",
    )


class ShellTool(BaseTool):
    """Run controlled commands with cwd restricted to the AutoCoder workspace."""

    name: str = "run_shell"
    description: str = (
        "Run a simple command from inside the workspace and return stdout, stderr, "
        "return code, timeout status, and success status as JSON. "
        "This tool does not support shell operators such as pipes, redirects, or &&."
    )
    args_schema: type[BaseModel] = ShellCommandInput
    workspace_dir: Path = Field(default=Path("workspace"), exclude=True)
    timeout_seconds: int = Field(default=10, exclude=True)

    def _run(self, command: str, working_directory: str = ".") -> str:
        """Run a controlled command inside the workspace."""
        cwd = self._resolve_workspace_path(working_directory)

        if not cwd.exists():
            raise FileNotFoundError(f"Working directory not found: {cwd}")

        if not cwd.is_dir():
            raise NotADirectoryError(f"Working directory is not a directory: {cwd}")

        args = self._parse_command(command)

        try:
            completed = subprocess.run(
                args,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=self.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            payload = {
                "command": args,
                "working_directory": cwd.as_posix(),
                "returncode": 124,
                "stdout": exc.stdout or "",
                "stderr": exc.stderr or "",
                "timed_out": True,
                "succeeded": False,
            }
            return json.dumps(payload, ensure_ascii=False, indent=2)

        payload = {
            "command": args,
            "working_directory": cwd.as_posix(),
            "returncode": completed.returncode,
            "stdout": completed.stdout,
            "stderr": completed.stderr,
            "timed_out": False,
            "succeeded": completed.returncode == 0,
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

    def _parse_command(self, command: str) -> list[str]:
        if not command.strip():
            raise ValueError("command cannot be empty")

        self._reject_shell_operators(command)
        args = shlex.split(command)

        if not args:
            raise ValueError("command cannot be empty")

        for arg in args:
            self._validate_command_token(arg)

        return args

    def _reject_shell_operators(self, command: str) -> None:
        blocked_tokens = ("|", "&&", "||", ";", "<", ">", "`", "$(", "\n", "\r")
        for token in blocked_tokens:
            if token in command:
                raise ValueError(f"shell operator is not allowed: {token}")

    def _validate_command_token(self, token: str) -> None:
        path_like_value = self._extract_path_like_value(token)

        if not path_like_value:
            return

        path = Path(path_like_value)

        if path.is_absolute() or path_like_value.startswith("~"):
            raise ValueError("absolute paths are not allowed in shell commands")

        if ".." in path.parts:
            raise ValueError("path arguments cannot escape the workspace directory")

    def _extract_path_like_value(self, token: str) -> str | None:
        if "=" in token:
            _, value = token.split("=", maxsplit=1)
        else:
            value = token

        if "/" in value or "\\" in value or value in {"..", "."}:
            return value

        return None

    def _resolve_workspace_path(self, working_directory: str) -> Path:
        workspace_path = self.workspace_dir.resolve()
        relative_path = Path(working_directory)

        if relative_path.is_absolute():
            raise ValueError("working_directory must be a relative path inside the workspace")

        target_path = (workspace_path / relative_path).resolve()

        try:
            target_path.relative_to(workspace_path)
        except ValueError as exc:
            raise ValueError("working_directory cannot escape the workspace directory") from exc

        return target_path


__all__ = ["ShellCommandInput", "ShellTool"]

