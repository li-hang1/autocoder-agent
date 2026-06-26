"""Tests for multi-file AutoCoder-Agent project loop."""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.language_models.fake_chat_models import FakeListChatModel

from agent import AutoCoderAgent


def make_plan(files: list[dict[str, str]], entrypoint: str = "python main.py") -> str:
    """Serialize a fake LLM project plan response."""
    return json.dumps(
        {
            "entrypoint": entrypoint,
            "files": files,
            "deleted_files": [],
        }
    )


def test_project_generation_can_write_and_execute_multiple_files(tmp_path: Path) -> None:
    fake_llm = FakeListChatModel(
        responses=[
            make_plan(
                [
                    {
                        "path": "main.py",
                        "content": "from sorter import quicksort\n\nprint(quicksort([3, 1, 2]))\n",
                    },
                    {
                        "path": "sorter.py",
                        "content": "def quicksort(values):\n    return sorted(values)\n",
                    },
                ]
            )
        ]
    )
    agent = AutoCoderAgent(workspace_dir=tmp_path, llm=fake_llm)

    result = agent.generate_execute_and_repair_project(
        user_request="write quicksort as a multi-file project",
        max_repair_attempts=2,
    )

    assert result.succeeded is True
    assert result.repair_attempts == 0
    assert result.final_run.execution["stdout"].strip() == "[1, 2, 3]"
    assert (tmp_path / "main.py").exists()
    assert (tmp_path / "sorter.py").exists()


def test_project_repair_loop_updates_multiple_files_until_success(tmp_path: Path) -> None:
    broken_plan = make_plan(
        [
            {
                "path": "main.py",
                "content": "from sorter import quicksort\n\nprint(quicksort([3, 1, 2]))\n",
            },
            {
                "path": "sorter.py",
                "content": "def quicksort(values):\n    return missing_name\n",
            },
        ]
    )
    fixed_plan = make_plan(
        [
            {
                "path": "main.py",
                "content": "from sorter import quicksort\n\nprint(quicksort([3, 1, 2]))\n",
            },
            {
                "path": "sorter.py",
                "content": "def quicksort(values):\n    return sorted(values)\n",
            },
        ]
    )
    fake_llm = FakeListChatModel(responses=[broken_plan, fixed_plan])
    agent = AutoCoderAgent(workspace_dir=tmp_path, llm=fake_llm)

    result = agent.generate_execute_and_repair_project(
        user_request="write quicksort as a multi-file project",
        max_repair_attempts=2,
    )

    assert result.succeeded is True
    assert result.repair_attempts == 1
    assert [run.phase for run in result.runs] == ["generation", "repair"]
    assert "NameError" in result.runs[0].execution["stderr"]
    assert result.final_run.execution["stdout"].strip() == "[1, 2, 3]"
    assert (tmp_path / "sorter.py").read_text(encoding="utf-8") == (
        "def quicksort(values):\n    return sorted(values)\n"
    )

