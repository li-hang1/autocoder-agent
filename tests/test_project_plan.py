"""Tests for structured project plan parsing."""

from __future__ import annotations

import json

import pytest

from project_plan import ProjectPlan, parse_project_plan


def test_parse_project_plan_from_json_fence() -> None:
    raw = """```json
{
  "entrypoint": "python main.py",
  "files": [
    {
      "path": "main.py",
      "content": "print('ok')\\n"
    }
  ],
  "deleted_files": []
}
```"""

    plan = parse_project_plan(raw)

    assert isinstance(plan, ProjectPlan)
    assert plan.entrypoint == "python main.py"
    assert plan.files[0].path == "main.py"
    assert plan.files[0].content == "print('ok')\n"


def test_parse_project_plan_extracts_json_from_surrounding_text() -> None:
    raw = 'Here is the plan:\n{"entrypoint": "python main.py", "files": [{"path": "main.py", "content": "print(1)\\n"}]}'

    plan = parse_project_plan(raw)

    assert plan.entrypoint == "python main.py"
    assert plan.files[0].path == "main.py"


def test_project_plan_rejects_workspace_escape() -> None:
    payload = {
        "entrypoint": "python main.py",
        "files": [{"path": "../main.py", "content": "print('bad')\n"}],
    }

    with pytest.raises(ValueError, match="workspace"):
        parse_project_plan(json.dumps(payload))


def test_project_plan_requires_files() -> None:
    payload = {"entrypoint": "python main.py", "files": []}

    with pytest.raises(ValueError, match="files"):
        parse_project_plan(json.dumps(payload))

