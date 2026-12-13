# AgentForge

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Protocol](https://img.shields.io/badge/IPC-JSON--RPC%202.0%20NDJSON-0F766E)](WIRE_PROTOCOL.md)
[![UI](https://img.shields.io/badge/UI-Textual%20TUI-1E293B)](src/agent_forge/tui/app.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**AgentForge** 是一个面向工程化落地的本地 AI Agent 运行时，将用户目标转化为**可观察、可审批、可恢复**的多步任务执行流。

它采用 **Core 守护进程 + CLI / TUI 客户端分离** 的双进程架构，内建完整的 Agent Loop、类型化工具系统、交互式权限审批、会话与上下文压缩、Skills / MCP / Subagent 扩展机制以及全链路 Trace 观测。

---

## 核心特性

- **双进程分离架构**：`agentforge-core` 作为常驻守护进程执行任务，`agentforge-tui` 与 `agentforge` CLI 通过本地 TCP JSON-RPC 2.0 (NDJSON) 协议实时通信与订阅事件。
- **实时终端交互（TUI）**：基于 Textual 构建的滚屏终端界面，支持流式 Markdown 渲染、可折叠工具调用明细、上下文占用率进度条、斜杠命令自动补全（`/`）与内联权限审批。
- **可审批的工具安全边界**：内建文件读写、目录遍历、Shell 执行、笔记保存与任务管理工具；高风险操作（如 `bash`）在执行前暂停并向客户端推送审批请求，支持单次/永久允许或拒绝及超时控制。
- **会话持久化与上下文管理**：支持多轮 Session、Run 事件流（`events.jsonl`）、持久化笔记（`note_save`）、工具输出截断以及手动 `/compact` 与阈值触发的上下文压缩。
- **模块化扩展体系**：
  - **Skills**：支持内建与项目级 `.agentforge/skills/` Markdown 技能（如 `/init`、`/review`、`/summarize`、`/orchestrate`）。
  - **Subagents**：支持 `planner`、`executor`、`reviewer` 等角色配置与子任务派发。
  - **MCP**：支持通过 `stdio` 或 `tcp` 接入外部 Model Context Protocol 工具服务。
- **全链路可观测性**：支持 IPC / Event / LLM 三层 Trace 记录与命令行实时追踪（`agentforge trace --follow`）。

---

## 系统架构

```mermaid
flowchart LR
    User([用户]) --> TUI["agentforge-tui<br/>(Textual 终端界面)"]
    User --> CLI["agentforge CLI<br/>(run / chat / core / trace)"]

    TUI <-->|"JSON-RPC 2.0 / NDJSON<br/>127.0.0.1:7437"| Server["SocketServer<br/>agentforge-core daemon"]
    CLI <-->|"JSON-RPC 2.0 / NDJSON"| Server

    Server --> Runner["AgentRunner & SessionManager"]
    Runner --> Loop["AgentLoop"]
    Loop --> LLM["LLM Provider<br/>(Streaming + Prompt Caching)"]
    Loop --> Tools["ToolRegistry & PermissionManager"]
    Loop --> Compact["Context Budget & Compactor"]
    Tools --> Builtin["Builtin Tools<br/>read/write/list/bash/note/task"]
    Tools --> MCP["MCP Client<br/>(stdio / tcp)"]
    Tools --> Sub["Subagent Registry"]
    Runner --> Bus["EventBus / SessionStore / TraceWriter"]
```

---

## 目录结构

```text
AgentForge/
├── src/agent_forge/
│   ├── cli/                # CLI 入口与子命令 (run, chat, core, ping, trace, version)
│   ├── tui/                # Textual 终端交互界面 (agentforge-tui)
│   └── core/
│       ├── app.py          # CoreApp 守护进程入口
│       ├── config.py       # 多层配置加载 (默认值 / TOML / .env / 环境变量)
│       ├── loop.py         # 多步 Agent 执行循环
│       ├── runner.py       # 任务与会话编排
│       ├── bus/            # Pydantic v2 命令与事件协议模型
│       ├── transport/      # TCP NDJSON 服务端、客户端与事件广播
│       ├── llm/            # Anthropic 流式 Provider 与使用量统计
│       ├── tools/          # 工具基类、校验、重试与内置工具集
│       ├── permissions/    # 权限策略、交互审批与持久化规则
│       ├── session/        # 会话模型、管理与落盘存储
│       ├── compact/        # 上下文预算估算与历史压缩
│       ├── memory/         # 全局/项目级 context.md 上下文加载
│       ├── skills/         # 技能加载器与内置技能
│       ├── agents/         # 内置角色定义 (planner / executor / reviewer)
│       ├── subagent/       # 子 Agent 注册与派发工具
│       ├── mcp/            # MCP 客户端与工具桥接
│       └── trace/          # 全链路追踪记录与输出
├── scripts/
│   └── gen_protocol_doc.py # 从协议模型自动生成与校验 WIRE_PROTOCOL.md
├── tests/
│   ├── unit/               # 单元测试
│   └── integration/        # 双进程 IPC / 会话 / 权限端到端集成测试
├── Dockerfile
├── Makefile
├── RUNBOOK.md              # 运维与排障手册
└── WIRE_PROTOCOL.md        # 自动生成的 IPC 协议规范
```

---

## 快速开始

### 环境要求

- Python `3.12`
- [uv](https://docs.astral.sh/uv/)
- Anthropic API Key

### 1. 克隆并安装依赖

```bash
git clone https://github.com/aero3296/AgentForge.git
cd AgentForge
uv sync
```

### 2. 配置环境变量

```bash
# Linux / macOS
cp .env.example .env

# Windows PowerShell
Copy-Item .env.example .env
```

编辑 `.env` 并填入 API Key 与默认模型：

```dotenv
ANTHROPIC_API_KEY=your-api-key
AGENTFORGE_LLM_DEFAULT_MODEL=claude-sonnet-4-6
```

### 3. 启动 Core 守护进程

```bash
# 后台启动并查看状态
uv run agentforge core start
uv run agentforge core status

# 或前台运行（便于调试，Ctrl+C 优雅退出）
uv run agentforge-core
```

### 4. 启动 TUI 或执行任务

```bash
# 启动交互式 TUI（推荐）
uv run agentforge-tui

# 执行单次目标任务
uv run agentforge run --goal "分析当前项目结构并给出改进建议"

# 多轮终端对话
uv run agentforge chat
```

---

## CLI 命令参考

| 命令 | 说明 |
| --- | --- |
| `agentforge --version` | 查看当前版本号 |
| `agentforge ping` | 检测 Core 守护进程连通性与延迟 |
| `agentforge core start \| stop \| status` | 后台启动、停止或查询 Core 守护进程状态 |
| `agentforge-tui` | 启动 Textual 交互式终端界面 |
| `agentforge run --goal "<goal>"` | 提交单次任务并流式输出执行过程 |
| `agentforge chat` | 启动命令行多轮交互会话 |
| `agentforge trace [run_id] [--layer ipc\|event\|llm] [-f]` | 查看或实时跟踪系统 Trace 日志 |

---

## 配置说明

配置按以下优先级从低到高依次覆盖：

```text
内建默认值 → ~/.agentforge/config.toml → .agentforge/config.toml → .env → 系统环境变量
```

### 常用环境变量

| 变量名 | 默认值 | 说明 |
| --- | --- | --- |
| `ANTHROPIC_API_KEY` | *(必填)* | Anthropic API 密钥 |
| `AGENTFORGE_HOST` | `127.0.0.1` | Core 守护进程监听地址 |
| `AGENTFORGE_PORT` | `7437` | Core 守护进程监听端口 |
| `AGENTFORGE_CONFIG` | `~/.agentforge/config.toml` | 显式指定 TOML 配置文件路径 |
| `AGENTFORGE_LOG_LEVEL` | `INFO` | 日志级别（`DEBUG` / `INFO` / `WARNING` / `ERROR`） |
| `AGENTFORGE_LOG_FILE` | `~/.agentforge/logs/core.log` | 日志文件路径（留空仅输出 stderr） |
| `AGENTFORGE_LOG_FORMAT` | `text` | 日志格式（`text` 或 `json`） |
| `AGENTFORGE_LLM_DEFAULT_MODEL` | `claude-sonnet-4-6` | 默认使用的模型名称 |
| `AGENTFORGE_MAX_STEPS` | `20` | 单次 Run 允许的最大推理步数 |
| `AGENTFORGE_PERMISSION_TIMEOUT_S` | `60` | 权限审批超时时间（秒，`0` 为不超时） |
| `AGENTFORGE_COMPACT_THRESHOLD` | `0.0` | 上下文自动压缩触发水位（`0.0`–`1.0`，`0` 禁用） |
| `AGENTFORGE_TRACE_ENABLED` | `true` | 是否开启全链路 Trace 记录 |
| `AGENTFORGE_TRACE_FILE` | `~/.agentforge/traces/daemon.jsonl` | Trace 输出文件路径 |

### 项目级上下文与扩展目录

- 全局与项目上下文：`~/.agentforge/context.md`、`.agentforge/context.md`
- 项目自定义 Skills：`.agentforge/skills/`
- 项目自定义 Agent Profiles：`.agentforge/agents/`
- MCP 服务配置：在 `config.toml` 的 `[[mcp.servers]]` 中声明 `stdio` 或 `tcp` 服务

---

## Docker 运行

```bash
docker build -t agentforge .
docker run --rm --env-file .env -e AGENTFORGE_HOST=0.0.0.0 -p 7437:7437 agentforge
```

---

## 开发与验证

```bash
# 代码风格检查与严格类型检查
uv run ruff check src tests scripts
uv run mypy src

# 运行单元测试与集成测试
uv run pytest tests/unit -v
uv run pytest tests/integration -v

# 校验协议文档与代码模型一致
uv run python scripts/gen_protocol_doc.py --check

# 修改 bus 模型后重新生成 WIRE_PROTOCOL.md
uv run python scripts/gen_protocol_doc.py
```

更多运维与排障细节请参阅 [RUNBOOK.md](RUNBOOK.md)，完整 IPC 命令与事件定义请参阅 [WIRE_PROTOCOL.md](WIRE_PROTOCOL.md)。

---

## License

本项目基于 [MIT License](LICENSE) 开源。
