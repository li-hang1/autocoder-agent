"""Tests for workspace file-listing tool."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.list_file_tool import ListFileTool
from tools.tool_registry import build_tools


def test_list_files_recursively(tmp_path: Path) -> None:
    (tmp_path / "main.py").write_text('print("ok")\n', encoding="utf-8")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "helper.py").write_text("VALUE = 1\n", encoding="utf-8")
    tool = ListFileTool(workspace_dir=tmp_path)

    entries = json.loads(tool.invoke({"directory": ".", "recursive": True}))

    assert entries == [
        {"path": "main.py", "type": "file", "size_bytes": 12},
        {"path": "pkg", "type": "directory", "size_bytes": None},
        {"path": "pkg/helper.py", "type": "file", "size_bytes": 10},
    ]


def test_list_files_non_recursively(tmp_path: Path) -> None:
    (tmp_path / "main.py").write_text('print("ok")\n', encoding="utf-8")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "helper.py").write_text("VALUE = 1\n", encoding="utf-8")
    tool = ListFileTool(workspace_dir=tmp_path)

    entries = json.loads(tool.invoke({"directory": ".", "recursive": False}))

    assert entries == [
        {"path": "main.py", "type": "file", "size_bytes": 12},
        {"path": "pkg", "type": "directory", "size_bytes": None},
    ]


def test_list_files_rejects_workspace_escape(tmp_path: Path) -> None:
    tool = ListFileTool(workspace_dir=tmp_path)

    with pytest.raises(ValueError, match="cannot escape"):
        tool.invoke({"directory": "../outside", "recursive": True})


def test_tool_registry_includes_list_files() -> None:
    tools = {tool.name: tool for tool in build_tools()}

    assert "list_files" in tools
    assert isinstance(tools["list_files"], ListFileTool)

