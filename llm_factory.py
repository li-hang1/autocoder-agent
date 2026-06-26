"""LLM construction helpers for AutoCoder-Agent."""

from __future__ import annotations

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_ollama import ChatOllama

from config import AutoCoderConfig, DEFAULT_CONFIG


def build_llm(config: AutoCoderConfig | None = None) -> BaseChatModel:
    """Build the local Ollama chat model used by AutoCoder-Agent."""
    resolved_config = config or DEFAULT_CONFIG
    return ChatOllama(
        model=resolved_config.model_name,
        temperature=resolved_config.temperature,
        base_url=resolved_config.ollama_base_url,
    )


__all__ = ["build_llm"]
