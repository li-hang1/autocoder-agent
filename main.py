"""Command-line entry point for AutoCoder-Agent."""

from __future__ import annotations

import argparse
import sys
from typing import Sequence

from agent import AutoCoderAgent
from config import DEFAULT_CONFIG, AutoCoderConfig
from doctor import run_doctor
from reporting import print_doctor_report, print_project_result


def build_parser() -> argparse.ArgumentParser:
    """Build the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="autocoder-agent",
        description=(
            "Generate Python code with a local Ollama model, save it to workspace/main.py, "
            "execute it, and repair it until success or the retry limit is reached."
        ),
    )
    parser.add_argument(
        "request",
        nargs="*",
        help='Coding request, for example: "write a quicksort implementation".',
    )
    parser.add_argument(
        "--doctor",
        action="store_true",
        help="Check Python and Ollama environment readiness, then exit.",
    )
    parser.add_argument(
        "--model",
        default=DEFAULT_CONFIG.model_name,
        help="Ollama model name to use.",
    )
    parser.add_argument(
        "--ollama-base-url",
        default=DEFAULT_CONFIG.ollama_base_url,
        help="Optional Ollama server base URL, for example http://localhost:11434.",
    )
    parser.add_argument(
        "--workspace",
        default=str(DEFAULT_CONFIG.workspace_dir),
        help="Directory used for generated files.",
    )
    parser.add_argument(
        "--filename",
        default=DEFAULT_CONFIG.filename,
        help="Generated Python filename inside the workspace.",
    )
    parser.add_argument(
        "--python-command",
        default=DEFAULT_CONFIG.python_command,
        help="Python command passed to execution tools in later stages.",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=DEFAULT_CONFIG.timeout_seconds,
        help="Execution timeout passed to execution tools in later stages.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=DEFAULT_CONFIG.temperature,
        help="LLM sampling temperature.",
    )
    parser.add_argument(
        "--max-repair-attempts",
        type=int,
        default=DEFAULT_CONFIG.max_repair_attempts,
        help="Maximum number of repair attempts after the initial execution fails.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the AutoCoder-Agent CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)
    user_request = " ".join(args.request).strip()

    config = AutoCoderConfig(
        model_name=args.model,
        ollama_base_url=args.ollama_base_url,
        workspace_dir=args.workspace,
        filename=args.filename,
        python_command=args.python_command,
        timeout_seconds=args.timeout,
        temperature=args.temperature,
        max_repair_attempts=args.max_repair_attempts,
    )

    if args.doctor:
        report = run_doctor(config=config)
        print_doctor_report(report)
        return 0 if report.passed else 1

    if not user_request:
        parser.error("please provide a coding request")

    agent = AutoCoderAgent(config=config)

    try:
        result = agent.generate_execute_and_repair_project(
            user_request=user_request,
        )
    except Exception as exc:
        print(f"AutoCoder-Agent failed: {exc}", file=sys.stderr)
        return 1

    print_project_result(result=result, workspace_dir=config.workspace_dir)

    return 0 if result.succeeded else 1


if __name__ == "__main__":
    raise SystemExit(main())
