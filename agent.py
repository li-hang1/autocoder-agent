"""Core AutoCoder-Agent orchestration."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.tools import BaseTool

from code_utils import normalize_python_code
from config import AutoCoderConfig, DEFAULT_CONFIG
from llm_factory import build_llm
from project_plan import (
    ProjectPlan,
    parse_project_plan,
    project_plan_to_json,
    workspace_files_to_json,
)
from prompts import (
    build_code_generation_prompt,
    build_code_repair_prompt,
    build_project_generation_prompt,
    build_project_repair_prompt,
)
from schemas import (
    AutoCoderResult,
    CodeGenerationResult,
    CodeRunResult,
    ProjectAutoCoderResult,
    ProjectRunResult,
)
from tools.tool_registry import build_tools
from tools.tool_runner import ToolRunner


class AutoCoderAgent:
    """Generate Python code with a local LLM, then save and execute it through tools."""

    def __init__(
        self,
        config: AutoCoderConfig | None = None,
        model_name: str | None = None,
        workspace_dir: str | Path | None = None,
        python_command: str | None = None,
        timeout_seconds: int | None = None,
        temperature: float | None = None,
        llm: BaseChatModel | None = None,
        tools: list[BaseTool] | None = None,
    ) -> None:
        base_config = config or DEFAULT_CONFIG
        self.config = AutoCoderConfig(
            model_name=model_name if model_name is not None else base_config.model_name,
            ollama_base_url=base_config.ollama_base_url,
            workspace_dir=workspace_dir if workspace_dir is not None else base_config.workspace_dir,
            filename=base_config.filename,
            python_command=(python_command if python_command is not None else base_config.python_command),
            timeout_seconds=(timeout_seconds if timeout_seconds is not None else base_config.timeout_seconds),
            temperature=temperature if temperature is not None else base_config.temperature,
            max_repair_attempts=base_config.max_repair_attempts,
        )
        self.model_name = self.config.model_name
        self.workspace_dir = self.config.workspace_dir
        self.llm = llm or build_llm(self.config)
        self.tool_runner = ToolRunner(
            tools
            or build_tools(
                workspace_dir=self.workspace_dir,
                python_command=self.config.python_command,
                timeout_seconds=self.config.timeout_seconds,
            )
        )
        self.generation_chain = build_code_generation_prompt() | self.llm | StrOutputParser()
        self.repair_chain = build_code_repair_prompt() | self.llm | StrOutputParser()
        self.project_generation_chain = (
            build_project_generation_prompt() | self.llm | StrOutputParser()
        )
        self.project_repair_chain = build_project_repair_prompt() | self.llm | StrOutputParser()

    def generate_code(self, user_request: str) -> str:
        """Generate Python source code for the user's request."""
        raw_code = self.generation_chain.invoke({"user_request": user_request})
        return normalize_python_code(raw_code)

    def save_code(self, code: str, filename: str | None = None) -> str:
        """Save generated code through the write_file tool."""
        target_filename = self._resolve_filename(filename)
        tool_call = self.tool_runner.call("write_file", {"content": code, "filename": target_filename})  # 返回字符串
        return str(tool_call.output)

    def execute_code(self, filename: str | None = None) -> dict[str, Any]:
        """Execute saved Python code through the execute_python tool."""
        target_filename = self._resolve_filename(filename)
        tool_call = self.tool_runner.call("execute_python", {"filename": target_filename})  # 返回一个字典形状的字符串 
        raw_result = str(tool_call.output)
        return json.loads(raw_result)

    def read_code(self, filename: str | None = None) -> str:
        """Read saved Python code through the read_file tool."""
        target_filename = self._resolve_filename(filename)
        tool_call = self.tool_runner.call("read_file", {"filename": target_filename})  # 返回字符串
        return str(tool_call.output)

    def repair_code(self, user_request: str, traceback: str, filename: str | None = None) -> str:
        """Repair saved Python code using the traceback from execution."""
        current_code = self.read_code(filename=filename)
        raw_code = self.repair_chain.invoke(
            {
                "user_request": user_request,
                "current_code": current_code,
                "traceback": traceback,
            }
        )
        return normalize_python_code(raw_code)

    def generate_project_plan(self, user_request: str) -> ProjectPlan:
        """Generate a structured multi-file project plan."""
        raw_plan = self.project_generation_chain.invoke({"user_request": user_request})
        return parse_project_plan(raw_plan)

    def repair_project_plan(
        self,
        user_request: str,
        current_plan: ProjectPlan,
        file_listing: str,
        workspace_files: dict[str, str],
        traceback: str,
    ) -> ProjectPlan:
        """Repair a structured multi-file project plan using execution feedback."""
        raw_plan = self.project_repair_chain.invoke(
            {
                "user_request": user_request,
                "current_plan": project_plan_to_json(current_plan),
                "file_listing": file_listing,
                "workspace_files": workspace_files_to_json(workspace_files),
                "traceback": traceback,
            }
        )
        return parse_project_plan(raw_plan)

    def generate_and_save(
        self,
        user_request: str,
        filename: str | None = None,
    ) -> CodeGenerationResult:
        """Generate Python code from a user request and save it to the workspace."""
        target_filename = self._resolve_filename(filename)
        code = self.generate_code(user_request)
        tool_output = self.save_code(code=code, filename=target_filename)

        return CodeGenerationResult(
            user_request=user_request,
            filename=target_filename,
            code=code,
            tool_output=tool_output,
        )

    def generate_save_and_execute(
        self,
        user_request: str,
        filename: str | None = None,
    ) -> CodeRunResult:
        """Generate Python code, save it, then execute it once."""
        target_filename = self._resolve_filename(filename)
        generation_result = self.generate_and_save(
            user_request=user_request,
            filename=target_filename,
        )
        execution = self.execute_code(filename=target_filename)

        return CodeRunResult(
            user_request=generation_result.user_request,
            filename=generation_result.filename,
            code=generation_result.code,
            save_tool_output=generation_result.tool_output,
            execution=execution,
            phase="generation",
        )

    def repair_save_and_execute(
        self,
        user_request: str,
        traceback: str,
        filename: str | None = None,
    ) -> CodeRunResult:
        """Repair Python code, save it, then execute it once."""
        target_filename = self._resolve_filename(filename)
        code = self.repair_code(
            user_request=user_request,
            traceback=traceback,
            filename=target_filename,
        )
        save_tool_output = self.save_code(code=code, filename=target_filename)
        execution = self.execute_code(filename=target_filename)

        return CodeRunResult(
            user_request=user_request,
            filename=target_filename,
            code=code,
            save_tool_output=save_tool_output,
            execution=execution,
            phase="repair",
        )

    def generate_execute_and_repair_once(
        self,
        user_request: str,
        filename: str | None = None,
    ) -> AutoCoderResult:
        """Generate code, execute it, and perform one repair attempt if execution fails."""
        return self.generate_execute_and_repair(
            user_request=user_request,
            filename=filename,
            max_repair_attempts=1,
        )

    def generate_execute_and_repair(
        self,
        user_request: str,
        filename: str | None = None,
        max_repair_attempts: int | None = None,
    ) -> AutoCoderResult:
        """Generate code, execute it, and repair repeatedly until success or limit."""
        target_filename = self._resolve_filename(filename)
        repair_limit = (
            max_repair_attempts
            if max_repair_attempts is not None
            else self.config.max_repair_attempts
        )

        if repair_limit < 0:
            raise ValueError("max_repair_attempts must be greater than or equal to 0")

        runs: list[CodeRunResult] = [
            self.generate_save_and_execute(user_request=user_request, filename=target_filename)
        ]

        while not runs[-1].execution["succeeded"] and len(runs) <= repair_limit:
            traceback = self._build_traceback_text(runs[-1].execution)
            repaired_run = self.repair_save_and_execute(
                user_request=user_request,
                traceback=traceback,
                filename=target_filename,
            )
            runs.append(repaired_run)

        return AutoCoderResult(user_request=user_request, filename=target_filename, runs=tuple(runs))

    def generate_project_save_and_execute(
        self,
        user_request: str,
    ) -> ProjectRunResult:
        """Generate a project plan, write all files, then run its entrypoint."""
        plan = self.generate_project_plan(user_request=user_request)
        return self.apply_project_plan_and_execute(
            user_request=user_request,
            plan=plan,
            phase="generation",
        )

    def repair_project_save_and_execute(
        self,
        user_request: str,
        current_plan: ProjectPlan,
        file_listing: str,
        workspace_files: dict[str, str],
        traceback: str,
    ) -> ProjectRunResult:
        """Repair a project plan, write all files, then run its entrypoint."""
        plan = self.repair_project_plan(
            user_request=user_request,
            current_plan=current_plan,
            file_listing=file_listing,
            workspace_files=workspace_files,
            traceback=traceback,
        )
        return self.apply_project_plan_and_execute(
            user_request=user_request,
            plan=plan,
            phase="repair",
        )

    def generate_execute_and_repair_project(
        self,
        user_request: str,
        max_repair_attempts: int | None = None,
    ) -> ProjectAutoCoderResult:
        """Generate a multi-file project and repair it until success or limit."""
        repair_limit = (
            max_repair_attempts
            if max_repair_attempts is not None
            else self.config.max_repair_attempts
        )

        if repair_limit < 0:
            raise ValueError("max_repair_attempts must be greater than or equal to 0")

        runs: list[ProjectRunResult] = [
            self.generate_project_save_and_execute(user_request=user_request)
        ]

        while not runs[-1].execution["succeeded"] and len(runs) <= repair_limit:
            traceback = self._build_traceback_text(runs[-1].execution)
            file_listing = self.list_workspace_files()
            workspace_files = self.read_workspace_files(file_listing=file_listing)
            repaired_run = self.repair_project_save_and_execute(
                user_request=user_request,
                current_plan=runs[-1].plan,
                file_listing=file_listing,
                workspace_files=workspace_files,
                traceback=traceback,
            )
            runs.append(repaired_run)

        return ProjectAutoCoderResult(user_request=user_request, runs=tuple(runs))

    def apply_project_plan_and_execute(
        self,
        user_request: str,
        plan: ProjectPlan,
        phase: str,
    ) -> ProjectRunResult:
        """Apply a project plan to the workspace and execute its entrypoint."""
        tool_outputs = self.apply_project_plan(plan)
        file_listing = self.list_workspace_files()
        execution = self.run_shell_command(plan.entrypoint)

        return ProjectRunResult(
            user_request=user_request,
            plan=plan,
            tool_outputs=tool_outputs,
            file_listing=file_listing,
            execution=execution,
            phase=phase,
        )

    def apply_project_plan(self, plan: ProjectPlan) -> tuple[str, ...]:
        """Write and delete workspace files described by a project plan."""
        outputs: list[str] = []

        for filename in plan.deleted_files:
            try:
                tool_call = self.tool_runner.call("delete_file", {"filename": filename})
                outputs.append(str(tool_call.output))
            except FileNotFoundError:
                outputs.append(f"File already absent: {filename}")

        for project_file in plan.files:
            tool_call = self.tool_runner.call(
                "write_file",
                {"content": project_file.content, "filename": project_file.path},
            )
            outputs.append(str(tool_call.output))

        return tuple(outputs)

    def list_workspace_files(self) -> str:
        """List current workspace files through the list_files tool."""
        tool_call = self.tool_runner.call("list_files", {"directory": ".", "recursive": True})
        return str(tool_call.output)

    def read_workspace_files(self, file_listing: str | None = None) -> dict[str, str]:
        """Read all files currently listed in the workspace."""
        listing_text = file_listing if file_listing is not None else self.list_workspace_files()
        entries = json.loads(listing_text)
        files: dict[str, str] = {}

        for entry in entries:
            if entry.get("type") != "file":
                continue

            path = str(entry["path"])
            if self._should_skip_workspace_snapshot_file(path):
                continue

            try:
                tool_call = self.tool_runner.call("read_file", {"filename": path})
            except UnicodeDecodeError:
                continue

            files[path] = str(tool_call.output)

        return files

    def run_shell_command(self, command: str, working_directory: str = ".") -> dict[str, Any]:
        """Run a controlled workspace shell command through the shell tool."""
        try:
            tool_call = self.tool_runner.call(
                "run_shell",
                {"command": command, "working_directory": working_directory},
            )
        except Exception as exc:
            error_text = f"{type(exc).__name__}: {exc}"
            return {
                "command": command,
                "working_directory": working_directory,
                "returncode": 1,
                "stdout": "",
                "stderr": error_text,
                "timed_out": False,
                "succeeded": False,
                "error_text": error_text,
            }

        return json.loads(str(tool_call.output))

    def _resolve_filename(self, filename: str | None) -> str:
        return filename or self.config.filename

    def _should_skip_workspace_snapshot_file(self, path: str) -> bool:
        parts = Path(path).parts
        return "__pycache__" in parts or path.endswith((".pyc", ".pyo"))

    def _build_traceback_text(self, execution: dict[str, Any]) -> str:
        stderr = execution.get("stderr", "").strip()
        if stderr:
            return stderr

        error_text = execution.get("error_text", "").strip()
        if error_text:
            return error_text

        return json.dumps(execution, ensure_ascii=False, indent=2)


__all__ = [
    "AutoCoderAgent",
    "AutoCoderResult",
    "CodeGenerationResult",
    "CodeRunResult",
    "ProjectAutoCoderResult",
    "ProjectRunResult",
]
