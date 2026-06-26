"""Tool registry for AutoCoder-Agent."""

from __future__ import annotations

from pathlib import Path

from langchain_core.tools import BaseTool

from config import DEFAULT_PYTHON_COMMAND
from tools.delete_file_tool import DeleteFileTool
from tools.file_tool import FileTool
from tools.list_file_tool import ListFileTool
from tools.python_executor_tool import PythonExecutorTool
from tools.read_file_tool import ReadFileTool
from tools.shell_tool import ShellTool


def build_tools(
    workspace_dir: str | Path = "workspace",
    python_command: str = DEFAULT_PYTHON_COMMAND,
    timeout_seconds: int = 10,
) -> list[BaseTool]:
    """Build the default LangChain tools used by AutoCoder-Agent."""
    workspace_path = Path(workspace_dir)

    return [
        FileTool(workspace_dir=workspace_path),
        ReadFileTool(workspace_dir=workspace_path),
        ListFileTool(workspace_dir=workspace_path),
        DeleteFileTool(workspace_dir=workspace_path),
        ShellTool(workspace_dir=workspace_path, timeout_seconds=timeout_seconds),
        PythonExecutorTool(
            workspace_dir=workspace_path,
            python_command=python_command,
            timeout_seconds=timeout_seconds,
        ),
    ]


__all__ = ["build_tools"]
