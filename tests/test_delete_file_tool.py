"""Tests for workspace file-deletion tool."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.delete_file_tool import DeleteFileTool
from tools.tool_registry import build_tools


def test_delete_file_removes_workspace_file(tmp_path: Path) -> None:
    target = tmp_path / "main.py"
    target.write_text('print("ok")\n', encoding="utf-8")
    tool = DeleteFileTool(workspace_dir=tmp_path)

    result = json.loads(tool.invoke({"filename": "main.py"}))

    assert result["deleted"] is True
    assert result["path"] == target.as_posix()
    assert not target.exists()


def test_delete_file_rejects_directory(tmp_path: Path) -> None:
    (tmp_path / "pkg").mkdir()
    tool = DeleteFileTool(workspace_dir=tmp_path)

    with pytest.raises(IsADirectoryError, match="Path is not a file"):
        tool.invoke({"filename": "pkg"})


def test_delete_file_rejects_workspace_escape(tmp_path: Path) -> None:
    tool = DeleteFileTool(workspace_dir=tmp_path)

    with pytest.raises(ValueError, match="cannot escape"):
        tool.invoke({"filename": "../outside.py"})


def test_tool_registry_includes_delete_file() -> None:
    tools = {tool.name: tool for tool in build_tools()}

    assert "delete_file" in tools
    assert isinstance(tools["delete_file"], DeleteFileTool)

