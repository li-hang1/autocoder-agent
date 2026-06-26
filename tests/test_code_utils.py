"""Tests for code normalization helpers."""

from __future__ import annotations

from code_utils import normalize_python_code


def test_normalize_plain_python_code() -> None:
    assert normalize_python_code('print("ok")') == 'print("ok")\n'


def test_normalize_python_markdown_fence() -> None:
    raw_code = '```python\nprint("ok")\n```'

    assert normalize_python_code(raw_code) == 'print("ok")\n'


def test_normalize_generic_markdown_fence() -> None:
    raw_code = '```\nprint("ok")\n```'

    assert normalize_python_code(raw_code) == 'print("ok")\n'


def test_normalize_trims_extra_outer_whitespace() -> None:
    raw_code = '\n\n```python\nprint("ok")\n```\n\n'

    assert normalize_python_code(raw_code) == 'print("ok")\n'

