"""Tests for local LLM construction."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama

from config import AutoCoderConfig
from llm_factory import build_llm


def test_build_llm_creates_chat_ollama_model() -> None:
    config = AutoCoderConfig(
        model_name="qwen2.5-coder",
        ollama_base_url="http://localhost:11434",
        temperature=0.2,
    )

    llm = build_llm(config)

    assert isinstance(llm, BaseChatModel)
    assert isinstance(llm, ChatOllama)
    assert llm.model == "qwen2.5-coder"
    assert llm.temperature == 0.2
    assert llm.base_url == "http://localhost:11434"
