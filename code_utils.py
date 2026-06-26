"""Utilities for handling LLM-generated Python code."""

from __future__ import annotations


def normalize_python_code(raw_code: str) -> str:
    """Normalize LLM output into executable Python source code."""
    code = raw_code.strip()

    if code.startswith("```python"):
        code = code.removeprefix("```python").strip()
    elif code.startswith("```"):
        code = code.removeprefix("```").strip()

    if code.endswith("```"):
        code = code.removesuffix("```").strip()

    return code + "\n"


__all__ = ["normalize_python_code"]

