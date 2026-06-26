"""Tool calling runtime for AutoCoder-Agent."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from langchain_core.tools import BaseTool


@dataclass(frozen=True)
class ToolCallResult:
    """Result returned after invoking a LangChain tool."""

    tool_name: str
    args: dict[str, Any]
    output: Any


class ToolRunner:
    """Invoke LangChain tools by name from a central runtime."""

    def __init__(self, tools: list[BaseTool]) -> None:
        self._tools: Mapping[str, BaseTool] = {tool.name: tool for tool in tools}

    @property
    def names(self) -> tuple[str, ...]:
        """Return registered tool names."""
        return tuple(sorted(self._tools))  # 对键排序

    def call(self, tool_name: str, args: dict[str, Any]) -> ToolCallResult:
        """Call a registered tool by name."""
        tool = self.get(tool_name)
        output = tool.invoke(args)
        return ToolCallResult(tool_name=tool_name, args=args, output=output)

    def get(self, tool_name: str) -> BaseTool:
        """Return a registered tool by name."""
        try:
            return self._tools[tool_name]
        except KeyError as exc:
            available = ", ".join(self.names)
            raise ValueError(f"Tool not found: {tool_name}. Available tools: {available}") from exc


__all__ = ["ToolCallResult", "ToolRunner"]

