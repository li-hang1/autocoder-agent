"""LangChain file-deletion tool for AutoCoder-Agent."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class DeleteFileInput(BaseModel):
    """Input schema for deleting a file inside the workspace."""

    filename: str = Field(description="Relative file path inside the workspace.")


class DeleteFileTool(BaseTool):
    """Delete files inside the AutoCoder workspace."""

    name: str = "delete_file"
    description: str = (
        "Delete a file inside the workspace. "
        "Use this only for generated files that are no longer needed."
    )
    args_schema: type[BaseModel] = DeleteFileInput
    workspace_dir: Path = Field(default=Path("workspace"), exclude=True)

    def _run(self, filename: str) -> str:
        """Delete one workspace file and return a JSON result."""
        target_path = self._resolve_workspace_path(filename)

        if not target_path.exists():
            raise FileNotFoundError(f"File not found: {target_path}")

        if not target_path.is_file():
            raise IsADirectoryError(f"Path is not a file: {target_path}")

        target_path.unlink()
        payload = {
            "deleted": True,
            "path": target_path.as_posix(),
        }
        return json.dumps(payload, ensure_ascii=False, indent=2)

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


__all__ = ["DeleteFileInput", "DeleteFileTool"]

