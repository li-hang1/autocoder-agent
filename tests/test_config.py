"""Tests for AutoCoder-Agent runtime configuration."""

from __future__ import annotations

import sys

from config import DEFAULT_CONFIG, DEFAULT_PYTHON_COMMAND
from tools.tool_registry import build_tools


def test_default_python_command_uses_current_interpreter() -> None:
    assert DEFAULT_PYTHON_COMMAND == sys.executable
    assert DEFAULT_CONFIG.python_command == sys.executable


def test_tool_registry_uses_default_python_command() -> None:
    tools = {tool.name: tool for tool in build_tools()}

    assert tools["execute_python"].python_command == sys.executable

