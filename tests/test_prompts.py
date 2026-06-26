"""Tests for prompt contract wording."""

from __future__ import annotations

from prompts import (
    CODE_GENERATION_PROMPT,
    CODE_PROJECT_GENERATION_PROMPT,
    CODE_PROJECT_REPAIR_PROMPT,
    CODE_REPAIR_PROMPT,
)


def render_prompt_text(prompt) -> str:
    """Render prompt messages into one searchable text block."""
    return "\n".join(message.prompt.template for message in prompt.messages)


def test_generation_prompt_enforces_executable_non_interactive_code() -> None:
    prompt_text = render_prompt_text(CODE_GENERATION_PROMPT)

    assert "Python 3.10" in prompt_text
    assert "Do not call input()" in prompt_text
    assert 'if __name__ == "__main__"' in prompt_text
    assert "print useful output" in prompt_text
    assert "standard-library" in prompt_text


def test_repair_prompt_enforces_minimal_traceback_based_fix() -> None:
    prompt_text = render_prompt_text(CODE_REPAIR_PROMPT)

    assert "Fix the root cause" in prompt_text
    assert "Do not call input()" in prompt_text
    assert 'if __name__ == "__main__"' in prompt_text
    assert "smallest clear correction" in prompt_text
    assert "{traceback}" in prompt_text


def test_project_generation_prompt_requires_json_project_plan() -> None:
    prompt_text = render_prompt_text(CODE_PROJECT_GENERATION_PROMPT)

    assert "Return only one valid JSON object" in prompt_text
    assert '"entrypoint": "python main.py"' in prompt_text
    assert '"files"' in prompt_text
    assert '"deleted_files"' in prompt_text
    assert "relative to the workspace" in prompt_text


def test_project_repair_prompt_includes_workspace_context() -> None:
    prompt_text = render_prompt_text(CODE_PROJECT_REPAIR_PROMPT)

    assert "{current_plan}" in prompt_text
    assert "{file_listing}" in prompt_text
    assert "{workspace_files}" in prompt_text
    assert "{traceback}" in prompt_text
    assert "deleted_files" in prompt_text
