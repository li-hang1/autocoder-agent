# AutoCoder-Agent

AutoCoder-Agent 是一个基于本地大模型的 AI 编程 Agent。它可以根据用户需求规划 Python 项目，自动生成一个或多个代码文件，运行项目，读取执行报错，并调用本地 LLM 自动修复代码，直到项目运行成功或达到最大修复次数。

本项目面向 Python 3.10、LangChain、Ollama 和 `qwen2.5-coder` 设计，不使用 OpenAI API，所有模型推理均在本地完成。

## 当前能力

当前版本已经支持多文件生成与自动修复闭环。

Agent 会先要求本地模型输出结构化项目计划，然后把计划中的文件写入 `workspace`，执行项目入口命令。如果执行失败，Agent 会读取当前文件列表、文件内容和 Traceback，再次调用模型生成修复后的项目计划，并继续执行，直到成功或达到修复上限。

## 项目结构

```text
autocoder-agent/
    main.py              # CLI 入口
    agent.py             # Agent 编排逻辑和修复循环
    project_plan.py      # 多文件项目计划解析与校验
    prompts.py           # Prompt 模板
    tools/               # LangChain Tools，例如文件读写、执行、Shell 等
    executor/            # Python 执行器
    workspace/           # 生成代码和运行产物目录
```

## 本地环境

```bash
python3.10 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
ollama pull qwen2.5-coder
```

调用模型前，需要确保 Ollama 服务已经启动。

## 使用方式

检查本地环境：

```bash
python main.py --doctor
```

生成、运行并自动修复一个项目：

```bash
python main.py "写一个快速排序小项目，自动拆分为 main.py 和 sorter.py，运行后打印排序结果"
```

Agent 会根据任务复杂度决定生成单文件还是多文件项目。简单需求可能只生成 `main.py`；更复杂的需求可以自动拆分为多个模块文件。

## 工具系统

核心闭环工具：

- `write_file`
- `read_file`
- `execute_python`
- `list_files`
- `delete_file`
- `run_shell`

## 核心流程

```text
用户需求
-> LLM 生成 ProjectPlan JSON
-> Agent 写入多个文件
-> Agent 执行 entrypoint
-> 如果失败，读取文件列表、文件内容和 Traceback
-> LLM 生成修复后的 ProjectPlan JSON
-> Agent 覆盖或删除文件
-> 再次执行，直到成功或达到最大修复次数
```

