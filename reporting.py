"""Console reporting helpers for AutoCoder-Agent."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TextIO

from doctor import DoctorReport
from schemas import AutoCoderResult, CodeRunResult, ProjectAutoCoderResult, ProjectRunResult


def print_result(
    result: AutoCoderResult,
    workspace_dir: str | Path,
    stdout_stream: TextIO | None = None,
    stderr_stream: TextIO | None = None,
) -> None:
    """Print an AutoCoder result to console streams."""
    stdout = stdout_stream if stdout_stream is not None else sys.stdout
    stderr = stderr_stream if stderr_stream is not None else sys.stderr

    output_path = (Path(workspace_dir) / result.filename).resolve()
    print(f"Generated code saved to: {output_path}", file=stdout)

    for index, run in enumerate(result.runs, start=1):
        print_run_attempt(index=index, run=run, stdout_stream=stdout, stderr_stream=stderr)


def print_run_attempt(
    index: int,
    run: CodeRunResult,
    stdout_stream: TextIO | None = None,
    stderr_stream: TextIO | None = None,
) -> None:
    """Print one generation or repair execution attempt."""
    stdout = stdout_stream if stdout_stream is not None else sys.stdout
    stderr = stderr_stream if stderr_stream is not None else sys.stderr

    print(f"\nAttempt {index} ({run.phase}):", file=stdout)
    print(run.save_tool_output, file=stdout)
    print(f"Execution succeeded: {run.execution['succeeded']}", file=stdout)
    print(f"Return code: {run.execution['returncode']}", file=stdout)

    stdout_text = run.execution.get("stdout", "").strip()
    stderr_text = run.execution.get("stderr", "").strip()

    if stdout_text:
        print("stdout:", file=stdout)
        print(stdout_text, file=stdout)

    if stderr_text:
        print("stderr:", file=stderr)
        print(stderr_text, file=stderr)


def print_project_result(
    result: ProjectAutoCoderResult,
    workspace_dir: str | Path,
    stdout_stream: TextIO | None = None,
    stderr_stream: TextIO | None = None,
) -> None:
    """Print a multi-file project AutoCoder result to console streams."""
    stdout = stdout_stream if stdout_stream is not None else sys.stdout
    stderr = stderr_stream if stderr_stream is not None else sys.stderr

    print(f"Workspace: {Path(workspace_dir).resolve()}", file=stdout)

    for index, run in enumerate(result.runs, start=1):
        print_project_run_attempt(
            index=index,
            run=run,
            stdout_stream=stdout,
            stderr_stream=stderr,
        )


def print_project_run_attempt(
    index: int,
    run: ProjectRunResult,
    stdout_stream: TextIO | None = None,
    stderr_stream: TextIO | None = None,
) -> None:
    """Print one multi-file generation or repair execution attempt."""
    stdout = stdout_stream if stdout_stream is not None else sys.stdout
    stderr = stderr_stream if stderr_stream is not None else sys.stderr

    print(f"\nAttempt {index} ({run.phase}):", file=stdout)
    print(f"Entrypoint: {run.plan.entrypoint}", file=stdout)
    print("Files:", file=stdout)
    for project_file in run.plan.files:
        print(f"- {project_file.path}", file=stdout)

    if run.plan.deleted_files:
        print("Deleted files:", file=stdout)
        for deleted_file in run.plan.deleted_files:
            print(f"- {deleted_file}", file=stdout)

    print(f"Execution succeeded: {run.execution['succeeded']}", file=stdout)
    print(f"Return code: {run.execution['returncode']}", file=stdout)

    stdout_text = run.execution.get("stdout", "").strip()
    stderr_text = run.execution.get("stderr", "").strip()

    if stdout_text:
        print("stdout:", file=stdout)
        print(stdout_text, file=stdout)

    if stderr_text:
        print("stderr:", file=stderr)
        print(stderr_text, file=stderr)


def print_doctor_report(
    report: DoctorReport,
    stdout_stream: TextIO | None = None,
) -> None:
    """Print doctor checks to a console stream."""
    stdout = stdout_stream if stdout_stream is not None else sys.stdout

    print("AutoCoder-Agent doctor:", file=stdout)
    for check in report.checks:
        status = "OK" if check.passed else "FAIL"
        print(f"[{status}] {check.name}: {check.message}", file=stdout)


__all__ = [
    "print_doctor_report",
    "print_project_result",
    "print_project_run_attempt",
    "print_result",
    "print_run_attempt",
]
