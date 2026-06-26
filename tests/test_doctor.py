"""Tests for environment doctor checks."""

from __future__ import annotations

import sys

from config import AutoCoderConfig
from doctor import extract_ollama_model_names, run_doctor


class FakeOllamaClient:
    """Fake Ollama client used by doctor tests."""

    def __init__(self, response):
        self.response = response

    def list(self):
        return self.response


class BrokenOllamaClient:
    """Fake Ollama client that simulates a connection failure."""

    def list(self):
        raise RuntimeError("connection refused")


def test_extract_ollama_model_names_from_dict_response() -> None:
    response = {"models": [{"model": "qwen2.5-coder"}, {"name": "llama3"}]}

    assert extract_ollama_model_names(response) == ("llama3", "qwen2.5-coder")


def test_run_doctor_passes_when_model_exists() -> None:
    config = AutoCoderConfig(model_name="qwen2.5-coder")
    client = FakeOllamaClient(response={"models": [{"model": "qwen2.5-coder"}]})

    report = run_doctor(config=config, ollama_client=client)

    assert report.passed is True
    assert [check.name for check in report.checks] == [
        "python_version",
        "python_command",
        "ollama_model",
    ]


def test_run_doctor_fails_when_model_is_missing() -> None:
    config = AutoCoderConfig(model_name="qwen2.5-coder")
    client = FakeOllamaClient(response={"models": [{"model": "llama3"}]})

    report = run_doctor(config=config, ollama_client=client)

    assert report.passed is False
    assert report.checks[-1].name == "ollama_model"
    assert "Model not found" in report.checks[-1].message


def test_run_doctor_fails_when_ollama_is_unreachable() -> None:
    config = AutoCoderConfig(model_name="qwen2.5-coder")

    report = run_doctor(config=config, ollama_client=BrokenOllamaClient())

    assert report.passed is False
    assert "Ollama is not reachable" in report.checks[-1].message


def test_run_doctor_uses_current_python_command() -> None:
    config = AutoCoderConfig(model_name="qwen2.5-coder")
    client = FakeOllamaClient(response={"models": [{"model": "qwen2.5-coder"}]})

    report = run_doctor(config=config, ollama_client=client)

    assert report.checks[1].passed is True
    assert sys.executable in report.checks[1].message

