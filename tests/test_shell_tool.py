"""Tests for controlled shell command tool."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools.shell_tool import ShellTool
from tools.tool_registry import build_tools


def test_shell_tool_runs_command_inside_workspace(tmp_path: Path) -> None:
    tool = ShellTool(workspace_dir=tmp_path)

    result = json.loads(tool.invoke({"command": "pwd", "working_directory": "."}))

    assert result["succeeded"] is True
    assert result["returncode"] == 0
    assert result["stdout"].strip() == tmp_path.resolve().as_posix()
    assert result["working_directory"] == tmp_path.resolve().as_posix()


def test_shell_tool_runs_from_nested_workspace_directory(tmp_path: Path) -> None:
    nested = tmp_path / "pkg"
    nested.mkdir()
    (nested / "main.py").write_text('print("ok")\n', encoding="utf-8")
    tool = ShellTool(workspace_dir=tmp_path)

    result = json.loads(tool.invoke({"command": "ls .", "working_directory": "pkg"}))

    assert result["succeeded"] is True
    assert result["stdout"].strip() == "main.py"
    assert result["working_directory"] == nested.resolve().as_posix()


def test_shell_tool_rejects_workspace_escape_in_working_directory(tmp_path: Path) -> None:
    tool = ShellTool(workspace_dir=tmp_path)

    with pytest.raises(ValueError, match="cannot escape"):
        tool.invoke({"command": "pwd", "working_directory": ".."})


def test_shell_tool_rejects_shell_operators(tmp_path: Path) -> None:
    tool = ShellTool(workspace_dir=tmp_path)

    with pytest.raises(ValueError, match="shell operator"):
        tool.invoke({"command": "pwd && ls", "working_directory": "."})


def test_shell_tool_rejects_absolute_path_arguments(tmp_path: Path) -> None:
    tool = ShellTool(workspace_dir=tmp_path)

    with pytest.raises(ValueError, match="absolute paths"):
        tool.invoke({"command": "ls /tmp", "working_directory": "."})


def test_shell_tool_rejects_parent_path_arguments(tmp_path: Path) -> None:
    tool = ShellTool(workspace_dir=tmp_path)

    with pytest.raises(ValueError, match="cannot escape"):
        tool.invoke({"command": "ls ..", "working_directory": "."})


def test_tool_registry_includes_shell_tool() -> None:
    tools = {tool.name: tool for tool in build_tools()}

    assert "run_shell" in tools
    assert isinstance(tools["run_shell"], ShellTool)

