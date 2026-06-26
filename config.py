"""Runtime configuration for AutoCoder-Agent."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path


DEFAULT_PYTHON_COMMAND = sys.executable  # 返回当前正在运行这个 Python 程序的 Python 解释器的绝对路径。


@dataclass(frozen=True)
class AutoCoderConfig:
    """Configuration shared by the CLI, agent, and tools."""

    model_name: str = "qwen2.5-coder:latest"
    ollama_base_url: str | None = None
    workspace_dir: str | Path = Path("workspace")
    filename: str = "main.py"
    python_command: str = DEFAULT_PYTHON_COMMAND
    timeout_seconds: int = 10
    temperature: float = 0.0
    max_repair_attempts: int = 3

    def __post_init__(self) -> None:  # 把workspace_dir统一规范化成Path类型
        object.__setattr__(self, "workspace_dir", Path(self.workspace_dir))

        if self.timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be greater than 0")

        if self.max_repair_attempts < 0:
            raise ValueError("max_repair_attempts must be greater than or equal to 0")


DEFAULT_CONFIG = AutoCoderConfig()


__all__ = ["AutoCoderConfig", "DEFAULT_CONFIG", "DEFAULT_PYTHON_COMMAND"]
