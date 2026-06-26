"""LangChain file-listing tool for AutoCoder-Agent."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field


class ListFilesInput(BaseModel):
    """Input schema for listing files inside the workspace."""

    directory: str = Field(default=".", description="Relative directory inside the workspace.")
    recursive: bool = Field(default=True, description="Whether to list files recursively.")


class ListFileTool(BaseTool):
    """List files and directories inside the AutoCoder workspace."""

    name: str = "list_files"
    description: str = (
        "List files and directories inside the workspace. "
        "Use this to inspect generated files before reading or executing them."
    )
    args_schema: type[BaseModel] = ListFilesInput
    workspace_dir: Path = Field(default=Path("workspace"), exclude=True)

    def _run(self, directory: str = ".", recursive: bool = True) -> str:
        """List workspace entries and return a JSON result."""
        target_dir = self._resolve_workspace_path(directory)

        if not target_dir.exists():
            raise FileNotFoundError(f"Directory not found: {target_dir}")

        if not target_dir.is_dir():
            raise NotADirectoryError(f"Path is not a directory: {target_dir}")

        entries = self._collect_entries(target_dir=target_dir, recursive=recursive)
        return json.dumps(entries, ensure_ascii=False, indent=2)

    def _collect_entries(self, target_dir: Path, recursive: bool) -> list[dict[str, object]]:
        workspace_path = self.workspace_dir.resolve()
        paths = target_dir.rglob("*") if recursive else target_dir.iterdir()
        entries: list[dict[str, object]] = []

        for path in sorted(paths, key=lambda item: item.relative_to(workspace_path).as_posix()):
            relative_path = path.relative_to(workspace_path).as_posix()
            entries.append(
                {
                    "path": relative_path,
                    "type": "directory" if path.is_dir() else "file",
                    "size_bytes": path.stat().st_size if path.is_file() else None,
                }
            )

        return entries

    def _resolve_workspace_path(self, directory: str) -> Path:
        workspace_path = self.workspace_dir.resolve()
        relative_path = Path(directory)

        if relative_path.is_absolute():
            raise ValueError("directory must be a relative path inside the workspace")

        target_path = (workspace_path / relative_path).resolve()

        try:
            target_path.relative_to(workspace_path)
        except ValueError as exc:
            raise ValueError("directory cannot escape the workspace directory") from exc

        return target_path


__all__ = ["ListFileTool", "ListFilesInput"]

