"""Environment checks for running AutoCoder-Agent locally."""

from __future__ import annotations

import shutil
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from ollama import Client

from config import AutoCoderConfig, DEFAULT_CONFIG


class OllamaClient(Protocol):
    """Minimal Ollama client protocol used by doctor checks."""

    def list(self) -> Any:
        """Return installed Ollama models."""


@dataclass(frozen=True)
class DoctorCheck:
    """One environment check result."""

    name: str
    passed: bool
    message: str


@dataclass(frozen=True)
class DoctorReport:
    """Full environment check report."""

    checks: tuple[DoctorCheck, ...]

    @property
    def passed(self) -> bool:
        """Return True when all checks passed."""
        return all(check.passed for check in self.checks)


def run_doctor(
    config: AutoCoderConfig | None = None,
    ollama_client: OllamaClient | None = None,
) -> DoctorReport:
    """Run local environment checks for AutoCoder-Agent."""
    resolved_config = config or DEFAULT_CONFIG
    checks = (
        check_python_version(),
        check_python_command(resolved_config.python_command),
        check_ollama_model(resolved_config, ollama_client=ollama_client),
    )
    return DoctorReport(checks=checks)


def check_python_version(minimum: tuple[int, int] = (3, 10)) -> DoctorCheck:
    """Check that the current Python version is supported."""
    current = sys.version_info
    passed = (current.major, current.minor) >= minimum
    current_text = f"{current.major}.{current.minor}.{current.micro}"
    minimum_text = f"{minimum[0]}.{minimum[1]}"

    if passed:
        message = f"Python {current_text} is compatible."
    else:
        message = f"Python {current_text} is too old; Python {minimum_text}+ is required."

    return DoctorCheck(name="python_version", passed=passed, message=message)


def check_python_command(python_command: str) -> DoctorCheck:
    """Check that the configured Python command can be resolved."""
    command_path = Path(python_command)

    if command_path.is_absolute():
        passed = command_path.exists()
        message = f"Python command path: {command_path}" if passed else f"Not found: {command_path}"
        return DoctorCheck(name="python_command", passed=passed, message=message)

    resolved = shutil.which(python_command)
    if resolved:
        return DoctorCheck(
            name="python_command",
            passed=True,
            message=f"Python command resolves to: {resolved}",
        )

    return DoctorCheck(
        name="python_command",
        passed=False,
        message=f"Python command is not on PATH: {python_command}",
    )


def check_ollama_model(
    config: AutoCoderConfig,
    ollama_client: OllamaClient | None = None,
) -> DoctorCheck:
    """Check that Ollama is reachable and the configured model is installed."""
    client = ollama_client or build_ollama_client(config.ollama_base_url)

    try:
        response = client.list()  # 查看本地有哪些模型，返回一个字典，并且只有一个顶层键 models
    except Exception as exc:
        return DoctorCheck(
            name="ollama_model",
            passed=False,
            message=f"Ollama is not reachable: {exc}",
        )

    model_names = extract_ollama_model_names(response)
    if config.model_name in model_names:
        return DoctorCheck(
            name="ollama_model",
            passed=True,
            message=f"Ollama model is available: {config.model_name}",
        )

    available = ", ".join(model_names) if model_names else "none"
    return DoctorCheck(
        name="ollama_model",
        passed=False,
        message=f"Model not found: {config.model_name}. Available models: {available}",
    )


def build_ollama_client(base_url: str | None = None) -> Client:
    """Build an Ollama client for doctor checks."""
    if base_url:
        return Client(host=base_url)
    return Client()


def extract_ollama_model_names(response: Any) -> tuple[str, ...]:
    """Extract model names from different Ollama response shapes."""
    models = _read_field(response, "models", default=[])
    names: list[str] = []

    for model in _ensure_sequence(models):
        name = _read_field(model, "model") or _read_field(model, "name")
        if isinstance(name, str):
            names.append(name)

    return tuple(sorted(names))


def _read_field(value: Any, field_name: str, default: Any = None) -> Any:
    if isinstance(value, dict):
        return value.get(field_name, default)
    return getattr(value, field_name, default)


def _ensure_sequence(value: Any) -> Sequence[Any]:
    if isinstance(value, Sequence) and not isinstance(value, str):
        return value
    return []


__all__ = [
    "DoctorCheck",
    "DoctorReport",
    "build_ollama_client",
    "check_ollama_model",
    "check_python_command",
    "check_python_version",
    "extract_ollama_model_names",
    "run_doctor",
]

