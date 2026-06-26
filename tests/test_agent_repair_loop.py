"""Tests for AutoCoder-Agent repair loop behavior."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from langchain_core.language_models.fake_chat_models import FakeListChatModel

from agent import AutoCoderAgent


def build_agent(tmp_path: Path, responses: list[str]) -> AutoCoderAgent:
    """Build an agent with a fake LLM and an isolated workspace."""
    fake_llm = FakeListChatModel(responses=responses)  # responses 是一个字符串列表。每次 Agent 调用 LLM，它就按顺序返回列表里的下一个字符串。
    return AutoCoderAgent(
        workspace_dir=tmp_path,
        python_command=sys.executable,
        llm=fake_llm,
    )


def test_successful_generation_does_not_trigger_repair(tmp_path: Path) -> None:
    agent = build_agent(tmp_path, responses=['print("first ok")\n'])

    result = agent.generate_execute_and_repair(
        user_request="write a small Python program",
        max_repair_attempts=3,
    )

    assert result.succeeded is True
    assert result.repaired is False
    assert result.repair_attempts == 0
    assert len(result.runs) == 1
    assert result.final_run.phase == "generation"
    assert result.final_run.execution["stdout"].strip() == "first ok"
    assert (tmp_path / "main.py").read_text(encoding="utf-8").strip() == 'print("first ok")'


def test_repair_loop_runs_until_success(tmp_path: Path) -> None:
    agent = build_agent(
        tmp_path,
        responses=[
            'raise RuntimeError("broken 1")\n',
            'raise ValueError("broken 2")\n',
            '```python\nprint("fixed")\n```',
        ],
    )

    result = agent.generate_execute_and_repair(
        user_request="write a small Python program",
        max_repair_attempts=3,
    )

    assert result.succeeded is True
    assert result.repaired is True
    assert result.repair_attempts == 2
    assert [run.phase for run in result.runs] == ["generation", "repair", "repair"]
    assert result.final_run.execution["stdout"].strip() == "fixed"
    assert (tmp_path / "main.py").read_text(encoding="utf-8").strip() == 'print("fixed")'


def test_repair_loop_stops_when_limit_is_reached(tmp_path: Path) -> None:
    agent = build_agent(
        tmp_path,
        responses=[
            'raise RuntimeError("broken 1")\n',
            'raise ValueError("broken 2")\n',
            'raise AssertionError("broken 3")\n',
        ],
    )

    result = agent.generate_execute_and_repair(
        user_request="write a small Python program",
        max_repair_attempts=2,
    )

    assert result.succeeded is False
    assert result.repair_attempts == 2
    assert len(result.runs) == 3
    assert "AssertionError: broken 3" in result.final_run.execution["stderr"]


def test_negative_repair_attempt_limit_is_rejected(tmp_path: Path) -> None:
    agent = build_agent(tmp_path, responses=[])

    with pytest.raises(ValueError, match="max_repair_attempts"):
        agent.generate_execute_and_repair(
            user_request="write a small Python program",
            max_repair_attempts=-1,
        )

