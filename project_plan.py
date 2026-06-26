"""Structured multi-file project plans produced by the LLM."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator


class ProjectFile(BaseModel):
    """One file to write inside the workspace."""

    path: str = Field(description="Relative file path inside the workspace.")
    content: str = Field(description="Complete file content.")

    @field_validator("path")
    @classmethod
    def validate_path(cls, value: str) -> str:
        """Validate that file paths stay inside the workspace."""
        return validate_workspace_file_path(value)


class ProjectPlan(BaseModel):
    """A complete project plan that can be written and executed."""

    entrypoint: str = Field(
        default="python main.py",
        description="Command to execute from the workspace root.",
    )
    files: list[ProjectFile] = Field(description="Files to write into the workspace.")
    deleted_files: list[str] = Field(
        default_factory=list,
        description="Relative files to delete from the workspace before writing files.",
    )

    @field_validator("entrypoint")
    @classmethod
    def validate_entrypoint(cls, value: str) -> str:
        """Validate that an entrypoint command is present."""
        stripped = value.strip()
        if not stripped:
            raise ValueError("entrypoint cannot be empty")
        return stripped

    @field_validator("files")
    @classmethod
    def validate_files(cls, value: list[ProjectFile]) -> list[ProjectFile]:
        """Validate that a project has at least one file."""
        if not value:
            raise ValueError("files cannot be empty")
        return value

    @field_validator("deleted_files")
    @classmethod
    def validate_deleted_files(cls, value: list[str]) -> list[str]:
        """Validate deleted file paths."""
        return [validate_workspace_file_path(path) for path in value]


def parse_project_plan(raw_text: str) -> ProjectPlan:
    """Parse an LLM response into a project plan."""
    json_text = extract_json_object(raw_text)
    payload = json.loads(json_text)
    return ProjectPlan.model_validate(payload)


def extract_json_object(raw_text: str) -> str:
    """Extract the JSON object from a raw LLM response."""
    text = strip_markdown_json_fence(raw_text)

    try:
        json.loads(text)
        return text
    except json.JSONDecodeError:
        pass

    start = text.find("{")
    end = text.rfind("}")

    if start == -1 or end == -1 or end < start:
        raise ValueError("LLM response does not contain a JSON object")

    return text[start : end + 1]


def strip_markdown_json_fence(raw_text: str) -> str:
    """Remove common Markdown JSON fences around a response."""
    text = raw_text.strip()

    if text.startswith("```json"):
        text = text.removeprefix("```json").strip()
    elif text.startswith("```"):
        text = text.removeprefix("```").strip()

    if text.endswith("```"):
        text = text.removesuffix("```").strip()

    return text


def validate_workspace_file_path(value: str) -> str:
    """Validate a relative file path intended for workspace use."""
    stripped = value.strip()

    if not stripped:
        raise ValueError("file path cannot be empty")

    path = Path(stripped)

    if path.is_absolute():
        raise ValueError("file path must be relative")

    if stripped in {".", ".."} or ".." in path.parts:
        raise ValueError("file path cannot escape the workspace")

    if path.name == "":
        raise ValueError("file path must point to a file")

    return path.as_posix()


def project_plan_to_json(plan: ProjectPlan) -> str:
    """Serialize a project plan as stable JSON for prompts and tests."""
    return json.dumps(plan.model_dump(), ensure_ascii=False, indent=2)


def workspace_files_to_json(files: dict[str, str]) -> str:
    """Serialize workspace file contents for repair prompts."""
    payload: list[dict[str, Any]] = [
        {"path": path, "content": content} for path, content in sorted(files.items())
    ]
    return json.dumps(payload, ensure_ascii=False, indent=2)


__all__ = [
    "ProjectFile",
    "ProjectPlan",
    "extract_json_object",
    "parse_project_plan",
    "project_plan_to_json",
    "strip_markdown_json_fence",
    "validate_workspace_file_path",
    "workspace_files_to_json",
]

