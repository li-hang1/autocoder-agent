"""LangChain file-reading tool for AutoCoder-Agent."""

from __future__ import annotations

from pathlib import Path

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class ReadFileInput(BaseModel):
    """Input schema for reading a file inside the workspace."""
    filename: str = Field(default="main.py", description="Relative filename inside the workspace.")


class ReadFileTool(BaseTool):
    """Read text files inside the AutoCoder workspace."""

    name: str = "read_file"
    description: str = (
        "Read complete text content from a file inside the workspace. "
        "Use this to inspect the current main.py before repairing it."
    )
    args_schema: type[BaseModel] = ReadFileInput
    workspace_dir: Path = Field(default=Path("workspace"), exclude=True)

    def _run(self, filename: str = "main.py") -> str:
        """Read content from a workspace file."""
        target_path = self._resolve_workspace_path(filename)

        if not target_path.exists():
            raise FileNotFoundError(f"File not found: {target_path}")

        if not target_path.is_file():
            raise IsADirectoryError(f"Path is not a file: {target_path}")

        return target_path.read_text(encoding="utf-8")

    def _resolve_workspace_path(self, filename: str) -> Path:
        workspace_path = self.workspace_dir.resolve()
        relative_path = Path(filename)

        if relative_path.is_absolute():
            raise ValueError("filename must be a relative path inside the workspace")

        target_path = (workspace_path / relative_path).resolve()

        try:
            target_path.relative_to(workspace_path)
        except ValueError as exc:
            raise ValueError("filename cannot escape the workspace directory") from exc

        return target_path


__all__ = ["ReadFileInput", "ReadFileTool"]

