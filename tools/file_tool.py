"""LangChain file-writing tool for AutoCoder-Agent."""

from __future__ import annotations

from pathlib import Path

from langchain_core.tools import BaseTool
from pydantic import BaseModel, Field

# 继承自BaseModel后有很多方便的方法
class WriteFileInput(BaseModel):
    """Input schema for writing a file inside the workspace."""

    content: str = Field(description="Complete text content to write into the file.")
    filename: str = Field(default="main.py", description="Relative filename inside the workspace.")


class FileTool(BaseTool):
    """Write text files inside the AutoCoder workspace."""

    name: str = "write_file"
    description: str = (
        "Write complete text content to a file inside the workspace. "
        "Use this to save generated Python code as main.py."
    )
    args_schema: type[BaseModel] = WriteFileInput
    workspace_dir: Path = Field(default=Path("workspace"), exclude=True)

    def _run(self, content: str, filename: str = "main.py") -> str:
        """Write content to a workspace file and return the saved path."""
        target_path = self._resolve_workspace_path(filename)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(content, encoding="utf-8")
        return f"File written: {target_path}"

    def _resolve_workspace_path(self, filename: str) -> Path:
        workspace_path = self.workspace_dir.resolve()
        relative_path = Path(filename)

        if relative_path.is_absolute():
            raise ValueError("filename must be a relative path inside the workspace")

        target_path = (workspace_path / relative_path).resolve()

        try:
            target_path.relative_to(workspace_path)  # 防止出现filename输入为../的情况
        except ValueError as exc:
            raise ValueError("filename cannot escape the workspace directory") from exc

        return target_path


__all__ = ["FileTool", "WriteFileInput"]

