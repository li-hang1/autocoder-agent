"""Tests for console reporting helpers."""

from __future__ import annotations

from io import StringIO

from doctor import DoctorCheck, DoctorReport
from project_plan import ProjectFile, ProjectPlan
from reporting import print_doctor_report, print_project_result, print_result
from schemas import AutoCoderResult, CodeRunResult, ProjectAutoCoderResult, ProjectRunResult


def test_print_result_splits_stdout_and_stderr(tmp_path) -> None:
    run = CodeRunResult(
        user_request="write a small program",
        filename="main.py",
        code='raise RuntimeError("broken")\n',
        save_tool_output=f"File written: {tmp_path / 'main.py'}",
        execution={
            "succeeded": False,
            "returncode": 1,
            "stdout": "normal output\n",
            "stderr": "Traceback text\n",
        },
        phase="generation",
    )
    result = AutoCoderResult(
        user_request="write a small program",
        filename="main.py",
        runs=(run,),
    )
    stdout = StringIO()
    stderr = StringIO()

    print_result(
        result=result,
        workspace_dir=tmp_path,
        stdout_stream=stdout,
        stderr_stream=stderr,
    )

    stdout_text = stdout.getvalue()
    stderr_text = stderr.getvalue()

    assert "Generated code saved to:" in stdout_text
    assert "Attempt 1 (generation):" in stdout_text
    assert "normal output" in stdout_text
    assert "Traceback text" not in stdout_text
    assert "stderr:" in stderr_text
    assert "Traceback text" in stderr_text


def test_print_doctor_report() -> None:
    report = DoctorReport(
        checks=(
            DoctorCheck(name="python_version", passed=True, message="Python is compatible."),
            DoctorCheck(name="ollama_model", passed=False, message="Model not found."),
        )
    )
    stdout = StringIO()

    print_doctor_report(report=report, stdout_stream=stdout)

    output = stdout.getvalue()
    assert "AutoCoder-Agent doctor:" in output
    assert "[OK] python_version: Python is compatible." in output
    assert "[FAIL] ollama_model: Model not found." in output


def test_print_project_result() -> None:
    plan = ProjectPlan(
        entrypoint="python main.py",
        files=(ProjectFile(path="main.py", content='print("ok")\n'),),
    )
    run = ProjectRunResult(
        user_request="write a project",
        plan=plan,
        tool_outputs=("File written: main.py",),
        file_listing="[]",
        execution={
            "succeeded": True,
            "returncode": 0,
            "stdout": "ok\n",
            "stderr": "",
        },
        phase="generation",
    )
    result = ProjectAutoCoderResult(user_request="write a project", runs=(run,))
    stdout = StringIO()
    stderr = StringIO()

    print_project_result(
        result=result,
        workspace_dir="workspace",
        stdout_stream=stdout,
        stderr_stream=stderr,
    )

    output = stdout.getvalue()
    assert "Workspace:" in output
    assert "Entrypoint: python main.py" in output
    assert "- main.py" in output
    assert "ok" in output
    assert stderr.getvalue() == ""
