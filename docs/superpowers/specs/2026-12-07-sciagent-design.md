---
title: SciAgent v1 设计规格
date: 2026-12-07
status: draft
language: zh-CN
---

# SciAgent v1 设计规格

## 1. 背景

SciAgent 是一个面向科研文献检索、证据管理、Agent 任务规划、科学计算工具调用和实验评测的 Python AI 工程项目。项目以「科研问题 → 检索证据 → 设计实验 → 调用数值工具 → 验证结果 → 生成带引用报告」为业务主线，同时承担学习目标：每个核心机制由学习者独立实现并通过能力门禁。

本规格定义 v1（`v1.0.0`）的范围、架构、接口、阶段计划、代码分工和公开仓库规范。

## 2. 目标

1. 从零实现一个不依赖 Agent 框架的原生 Agent Runtime：模型适配、工具注册、参数校验、多步循环、预算控制、Trace。
2. 实现科研文献 RAG：PDF 解析、切分、embedding、稠密检索、BM25、RRF 混合检索、证据 ID 与引用校验。
3. 用 LangGraph 重构同一编排接口，实现 Checkpoint、条件路由、人工审批与中断恢复，并保留原生实现用于对照。
4. 将一维热传导方程求解、稳定性校验、L2 误差和收敛阶估计封装为受控科学计算工具。
5. 建立可复现的评测体系：50 条人工审核任务、5 组检索对照、工具调用与端到端指标、失败案例分析。
6. 发布一个公开 GitHub 仓库：README 可读、冷启动可复现、无密钥、无版权风险材料、评测数字真实。
7. 学习者能脱离 AI 解释、重写并调试上述核心机制。

## 3. 非目标

- 不做多智能体协作平台、不做 Agent 强化学习。
- v1 不含 LoRA 微调、FNO 接入、MCP、Skills、高级 Harness；这些放在 `v1.0.0` 之后。
- 不执行模型生成的任意 Python、Shell 或 SQL；不做通用代码解释器。
- 不做微服务拆分，采用模块化单体。
- 不做完整前端；v1 以 API + CLI 演示为主，演示前端可后续追加。
- 不追求通用 Deep Research；业务范围限定在科学计算与文献证据场景。

## 4. 约束与环境

| 项 | 决定 |
|---|---|
| 操作系统 | Windows 11，原生环境，不使用 WSL2 |
| 开发工具 | Claude Code（当前模型后端为 DeepSeek）+ VS Code |
| 环境管理 | 复用现有 conda 环境 `ai-app`（Python 3.11.15）；README 面向他人提供通用环境创建命令 |
| 依赖管理 | `pyproject.toml` 为唯一依赖来源，pip 安装进同一环境 |
| PyTorch | CPU 版（PyTorch CPU 索引）；v1 不依赖 GPU，GPU 仅在后续 LoRA/FNO 等需要时启用 |
| LLM | DeepSeek API（OpenAI 兼容接口，支持 tool calling），保留 `ModelProvider` 抽象 |
| Embedding | 本地 `sentence-transformers`，CPU 推理；v1 语料规模较小，不依赖 GPU |
| 数据存储 | 初期 SQLite + NumPy 向量检索；PostgreSQL/pgvector 作为可选升级 |
| 周期 | 不设日历周期，按能力门禁推进；总工作量估计约 140 小时 |
| 公开性 | 最终发布为公开 GitHub 仓库，MIT 许可证 |

## 5. 架构

### 5.1 总体结构

```mermaid
flowchart TD
    API["FastAPI · REST / SSE / Task API"] --> SVC["TaskService"]
    SVC --> ORCH["Orchestrator 统一接口 run(task)"]
    ORCH --> NATIVE["NativeOrchestrator · S1–S4"]
    ORCH --> LG["LangGraphWorkflow · S5"]
    NATIVE --> RT["AgentRuntime · Loop / Budget / Trace"]
    LG --> RT
    RT --> MP["ModelProvider · DeepSeek / Mock"]
    RT --> REG["ToolRegistry · 白名单 + 参数校验"]
    REG --> TOOLS["Tools · 文献 / 科学计算"]
    RT --> RAG["Retriever Protocol"]
    RAG --> DENSE["DenseRetriever"]
    RAG --> BM25["BM25Retriever"]
    RAG --> HYB["HybridRetriever · RRF"]
    RAG --> EVID["EvidenceStore"]
    RT --> TRACE["Trace / Artifacts"]
    EVAL["Evaluation Runner"] -.只用接口.-> RAG
    EVAL -.只用接口.-> RT
```

### 5.2 核心接口契约

| 接口 | 方法 | 设计约束 |
|---|---|---|
| `ModelProvider` | `async complete(messages, tools) -> ModelResponse` | 不暴露供应商细节；`MockProvider` 使用脚本化响应序列，测试零网络 |
| `ToolRegistry` | `register(fn)` / `execute(ToolCall)` | 只执行白名单工具；校验失败作为 observation 返回给模型，不抛异常中断循环 |
| `AgentRuntime` | `async run(task, budget) -> AgentResult` | 统一终止语义：最终回答 / 步数超限 / 超时 / 预算耗尽 / 不可恢复错误 |
| `Retriever` | `search(query, k) -> list[RetrievedChunk]` | 稠密、BM25、混合、重排实现共用同一协议，保证评测公平 |
| `Orchestrator` | `async run(task) -> ResearchResult` | 原生实现与 LangGraph 实现同接口，S5 对照实验成立 |
| `Evaluation Runner` | 只依赖上述协议 | 不 import `api`/`db`，评测可独立运行 |

### 5.3 依赖方向

```text
api → services → runtime / rag / tools
                  ↓
              models / schemas

evaluation → runtime / rag / models（仅接口）
```

- `runtime` 不反向依赖 `api` 或 `db`。
- `tools` 不依赖 `runtime`，保持为纯函数或可注入依赖的类。
- 用 import-linter 或一条测试强制检查依赖方向。

### 5.4 一次典型任务的数据流

```text
POST /tasks
  → TaskService 创建任务与 run_id
  → Orchestrator 规划子任务
  → AgentRuntime 循环：
       ModelProvider 返回 tool_calls
       → ToolRegistry 校验
       → 检索工具 / 科学计算工具执行
       → observation 回填 messages
       → Trace 记录每一步
  → EvidenceStore 汇总证据
  → CitationVerifier 校验引用
  → ReportService 生成 Markdown 报告与图表
  → 任务状态与 artifacts 持久化
```

## 6. 关键设计决策

| 编号 | 决策 | 理由 |
|---|---|---|
| ADR-001 | conda 只负责解释器与环境隔离，pip + `pyproject.toml` 负责依赖 | 单一依赖来源；CI 与本地行为一致；公开仓库易复现 |
| ADR-002 | 复用现有 `ai-app` 环境 | 已有 FastAPI/Pydantic/openai/pytest；避免重复安装；内存开销为零 |
| ADR-003 | PyTorch 默认使用 CPU 版 | v1 只做小规模 embedding，无训练；CPU 足够，GPU 仅后续按需启用；减少磁盘占用与依赖冲突面 |
| ADR-004 | 原生编排与 LangGraph 编排共用 `Orchestrator` 接口 | 使 S5 的对比是真实实验，而非两套不可比代码 |
| ADR-005 | 证据使用稳定 ID，并做引用存在性与支持度校验 | 「引用 ID 存在」不等于「结论正确」，需要显式验证 |
| ADR-006 | 评测从 S4 起同步建设，而非最后补 | 防止只有演示没有指标；指标定义驱动接口设计 |
| ADR-007 | 科学计算工具只接受结构化参数，拒绝非法/不稳定参数 | 模型负责理解与选参，确定性程序负责校验与计算 |
| ADR-008 | 不提交 PDF 全文与实验产物 | 版权与仓库体积；用 manifest + 拉取脚本替代 |

## 7. 模块边界

| 包 | 职责 | 不负责 |
|---|---|---|
| `runtime/` | Agent Loop、预算、终止条件、Trace、工具执行调度 | HTTP、数据库、具体业务 |
| `models/` | 模型供应商适配、消息与响应数据结构 | Agent 循环 |
| `tools/` | 工具实现与参数模型（文献、数值、绘图） | 工具注册与权限 |
| `rag/` | 解析、切分、embedding、检索、重排、证据 | 报告排版 |
| `workflows/` | LangGraph 状态、节点、路由、checkpoint | 具体工具实现 |
| `services/` | 研究任务编排、报告生成、跨模块协调 | 底层算法细节 |
| `api/` | HTTP/SSE 契约、鉴权预留、错误映射 | 业务算法 |
| `db/` + `repositories/` | 持久化模型与数据访问 | 业务规则 |
| `evaluation/` | 数据集、指标、实验运行、报告 | 生产路径依赖 |

## 8. 错误处理

| 场景 | 行为 |
|---|---|
| 工具参数非法 | 校验错误作为 observation 回传，模型可修正，计入步数 |
| 工具超时/崩溃 | 捕获为结构化错误 observation，写 trace，不向模型泄漏堆栈 |
| 步数/Token/时间预算耗尽 | 返回部分结果 + 明确终止原因，不伪装成功 |
| LLM API 失败 | 有界重试（指数退避），最终失败保留 trace 与最后状态 |
| 检索为空/证据不足 | 明确输出「证据不足」及缺口，不允许编造引用 |
| 数值参数不满足稳定性条件 | 拒绝并解释原因，不静默截断或修正 |
| 工作流中断 | Checkpoint 后恢复；工具调用以 `run_id + step` 保证幂等 |
| 配置缺失/密钥缺失 | 启动时快速失败，给出明确提示，不打印密钥 |

## 9. 测试策略

| 层级 | 内容 | 是否联网/GPU |
|---|---|---|
| 单元测试 | Tool Schema、校验、loop、预算、余弦、RRF、指标、PDE 求解 | 否 |
| 组件测试 | `MockProvider` 驱动的正常/异常 Agent 场景 | 否 |
| API 测试 | `httpx` ASGITransport、422、SSE 事件顺序 | 否 |
| 集成测试 | 假检索器 + SQLite + 编排链路 | 否 |
| 科学计算测试 | 解析解对比、收敛阶、稳定性边界 | 否 |
| 真实 API 测试 | 标记 `@pytest.mark.live`，默认跳过 | 是 |
| CI | `windows-latest` + `ubuntu-latest`，Python 3.11，ruff + pytest | 不安装 torch |

确定性哈希 embedding 用于测试，避免 CI 下载模型；生产 embedding 通过可选 extra 安装。

## 10. 阶段计划与门禁

不设日历周期，按门禁推进。S0 由 Claude Code 执行；S1–S8 按分工执行。

### S0 工程基线（Claude Code 执行）

- 交付物：仓库骨架、`pyproject.toml`、ruff/pytest 配置、CI、`.gitignore`、`.gitattributes`、`.env.example`、LICENSE、README 骨架、`AGENTS.md`（合并现有 `AGENT.md`）、`scripts/check_env.py`、PyTorch CPU 安装说明。Claude Code 负责在 `ai-app` 中安装 CPU torch 与项目依赖，并在安装前后记录 `pip freeze` 快照。
- 学习者任务：验证环境（运行 `check_env.py`、`pytest`、`ruff`），读懂配置，完成 S0 门禁。
- 门禁：解释 `[project]` 与 `[optional-dependencies]`；自己加一个 dev 依赖并重装成功；读懂一次 CI 失败日志。

### S1 MiniAgent（你手写）

- 交付物：原生 Agent Loop、Tool Registry、参数校验、DeepSeek/Mock Provider、Trace、CLI 演示；tag `v0.1.0`。
- 你手写：`ToolSpec`/`ToolCall`/`ModelResponse`、Schema 生成、白名单与校验、`AgentRuntime.run`、`MockProvider`、DeepSeek 请求构造、Trace。
- AI 执行：CLI 包装、日志格式、重试装饰器、测试样板。
- 门禁：讲清 loop 与 5 种终止原因；4 个场景测试通过（正常、工具报错后修正、非法参数、步数超限）；定位埋入的 2 个 bug。

### S2 Agent 后端（半手写）

- 交付物：FastAPI + Pydantic + SQLite + SSE；任务创建/查询/事件流。
- 你手写：第一个路由、请求/响应模型、依赖注入、SSE 端点、TestClient 测试。
- AI 执行：SQLAlchemy 表、CRUD、OpenAPI 示例、错误码整理。
- 门禁：非法输入 422 且信息可读；SSE 事件顺序有断言；解释 `async def` 与同步路由差异；自己加字段并同步改测试。

### S3 Basic RAG（你手写）

- 交付物：PDF 解析、切分、embedding、余弦 Top-K、带来源检索。S3 不单独打 tag，成果并入 `v0.2.0`。
- 你手写：chunker 策略、embedding 接口、余弦相似度、Top-K、元数据设计。
- AI 执行：PyMuPDF 抽取、模型加载缓存、ingestion CLI、fixture。
- 门禁：手写余弦单测；小语料排序正确；解释 chunk size/overlap 取舍；指出归一化遗漏的后果。

### S4 Agentic RAG + 证据（你手写）

- 交付物：混合检索、RRF、查询改写、证据 ID、引用校验、检索预算；tag `v0.2.0`。
- 你手写：RRF、查询改写循环、`EvidenceStore`、引用校验、充分性判断、预算。
- AI 执行：`rank-bm25` 封装、reranker 加载、批量实验脚本。
- 门禁：引用 ID 全部可追溯；证据不足时正确停止；RRF 单测；解释混合检索的适用边界。

### S5 LangGraph 工作流（人机协作）

- 交付物：StateGraph、Checkpoint、Interrupt、中断恢复；与原生实现同接口。
- 你手写：State 设计、节点契约、条件边规则、恢复语义。
- AI 执行：图组装、checkpointer 接线、SSE 事件映射。
- 门禁：恢复后不重复执行（mock 计数断言）；说清 LangGraph 替你做了什么、没做什么；同一任务可切换两种编排实现。

### S6 科学计算工具（你手写）

- 交付物：热方程 FTCS、稳定性校验、L2 误差、收敛阶、绘图；tag `v0.3.0`。
- 你手写：FTCS、稳定性校验、L2 误差、收敛阶、参数边界。
- AI 执行：绘图、参数网格、报告表格。
- 门禁：解析解对比；误差阶符合理论；`r=0.5` 边界用例；非法参数被拒；独立推导稳定性条件。

### S7 评测体系（你手写指标）

- 交付物：50 条数据集、5 组检索对照（BM25 / Dense / Hybrid / Hybrid+Reranker / Agentic RAG）、工具调用与端到端指标、失败分析报告。数据集初始配额：文献问答 15、多步研究 10、科学工具调用 15、失败与恢复 10。
- 你手写：Recall@K、MRR、NDCG、工具选择/参数准确率、任务成功率、失败分类。
- AI 执行：数据集模板、runner、报告渲染、图表。
- 门禁：指标用手算小例子验证；数据集人工审核；真实实验结果；报告含失败案例；解释泄漏防护。

### S8 交付发布（AI 为主）

- 交付物：Dockerfile、compose、CI、README、架构/评测/参考文档、演示素材；tag `v1.0.0`。
- 你负责：按 README 冷启动跑通、审查 Dockerfile、用真实数字写项目亮点。
- AI 执行：配置、文档整理、演示 GIF。
- 门禁：新目录 clone 后跑通；CI 绿；仓库无密钥；许可证与来源声明完整。

## 11. 目录结构

```text
SciAgent/
├── README.md / README.zh-CN.md
├── LICENSE
├── AGENTS.md / CLAUDE.md
├── pyproject.toml
├── .env.example  .gitignore  .gitattributes
├── compose.yaml  Dockerfile
├── .github/workflows/ci.yml
├── docs/
│   ├── architecture.md
│   ├── evaluation.md
│   ├── references.md
│   ├── progress.md
│   ├── decisions/
│   └── learning/Sx-*.md
├── src/sciagent/
│   ├── config.py
│   ├── api/  schemas/
│   ├── runtime/  models/
│   ├── tools/
│   ├── rag/
│   ├── workflows/
│   ├── services/  repositories/  db/
│   └── reports/
├── evaluation/
│   ├── datasets/
│   ├── retrieval/
│   ├── tool_calling/
│   ├── agent/
│   └── experiments/
├── scripts/
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
└── data/
    ├── corpus/manifest.json
    └── artifacts/
```

## 12. 依赖分层

| 层 | 依赖 | 引入阶段 |
|---|---|---|
| core | `httpx`、`pydantic`、`pydantic-settings` | S1 |
| backend | `fastapi`、`uvicorn`、`sqlalchemy`、`aiosqlite` | S2 |
| embeddings（extra） | `sentence-transformers`、`torch`（CPU） | S3 |
| retrieval | `rank-bm25` | S4 |
| workflow | `langgraph`、`langgraph-checkpoint-sqlite` | S5 |
| science | `scipy`、`matplotlib` | S6 |
| dev | `pytest`、`pytest-asyncio`、`pytest-cov`、`ruff` | S0 |

CI 只安装 `.[dev]`，不下载模型、不使用 GPU。

## 13. 公开仓库规范

1. 不提交 PDF 全文、API Key、`data/artifacts/`；文献仅提交 `manifest.json`（arXiv ID、标题、许可证），由 `scripts/fetch_papers.py` 本地拉取。
2. 参考设计在 `docs/references.md` 标注来源（仓库、文件、思路）；代码为独立实现，不复制粘贴。
3. 版本节奏：`v0.1.0` = S1，`v0.2.0` = S4，`v0.3.0` = S6，`v1.0.0` = S8；每个 tag 均可按 README 跑通。
4. 语言策略：README、代码注释、docstring、`docs/architecture.md` 用英文；`docs/learning/`、`docs/progress.md` 用中文。
5. 评测只写真实结果；README 附失败案例与局限，不写未经验证的提升幅度。
6. 提交信息使用 Conventional Commits（英文）。
7. 许可证 MIT；第三方设计参考在 `NOTICE` 或 `docs/references.md` 中列明。

## 14. 学习机制与验收

每个阶段固定流程：

1. 任务简报：问题、接口、验收测试、阅读清单（开源仓库具体文件）。
2. 学习者实现；AI 以 REVIEW 模式只报告问题。
3. 卡住时可求助：AI 可解释概念、给最小示例、TODO、追问和调试线索，但不代写核心实现；目标是帮助理解，而不是替学习者完成任务。
4. 阶段末三连：口头抽问 → 从零重写核心函数 → 定位 AI 埋入的 bug。
5. 学习者写 `docs/learning/Sx-*.md`，AI 只提供模板。
6. 门禁未过不进入下一阶段。

核心能力验收维度：Explain、Design、Implement、Debug、Modify、Verify。

## 15. 风险与缓解

| 风险 | 影响 | 缓解 |
|---|---|---|
| 复用 `ai-app` 导致依赖冲突 | 其他项目被破坏 | 安装前 `pip freeze` 备份；固定版本；如冲突则新建专用环境 |
| 后续 GPU/LoRA 显存不足 | 训练或大规模 embedding OOM | v1 使用 CPU；后续 LoRA 仅 0.5B–1.5B + 4-bit，且不属于 v1 |
| DeepSeek tool calling 行为变化 | Agent 循环不稳定 | `ModelProvider` 抽象 + Mock 回归测试；锁定 API 版本行为并在 S1 验证 |
| LangGraph API 迭代 | S5 返工 | S5 开始前锁定版本；只使用稳定 API；原生实现保底 |
| 50 条数据集质量不足 | 评测无说服力 | 人工审核每条任务与标准答案；先小后大 |
| Windows 路径/编码问题 | 文件读取失败 | 全部 `pathlib`、显式 `encoding="utf-8"`；CI 覆盖 Windows |
| 模型下载体积大/网络受限 | S3 无法运行 | 模型缓存目录说明；提供哈希 embedding 兜底用于测试 |
| 能力门禁拖慢进度 | 周期拉长 | 接受；门禁是项目价值的一部分，不以牺牲理解为代价赶工 |

## 16. 假设与待验证

- DeepSeek API 的 tool calling 消息格式与模型名以 S1 开始时官方文档为准。
- `ai-app` 中安装 CPU torch 后，现有包仍可用；S0 安装后运行一次原有项目的最小验证。
- LangGraph 与 `langgraph-checkpoint-sqlite` 的版本在 S5 开始时锁定。
- 评测数据集规模 50 条为初始目标，可按实际质量调整。
- Embedding 模型在 S3 选定，默认 CPU 推理，候选为 BGE-small/base 级别；最终模型与版本记录在实验配置中。
- 公开仓库的英文文档在 S8 统一校对。

## 17. v1.0.0 完成定义

- [ ] `v0.1.0`–`v1.0.0` 四个 tag 存在且各自可运行。
- [ ] 原生 Agent Runtime 与 LangGraph 编排均可执行同一研究任务。
- [ ] 检索对照实验有真实指标与失败分析。
- [ ] 科学计算工具通过解析解与收敛阶验证。
- [ ] 50 条评测数据集与运行脚本入库。
- [ ] README 冷启动流程在干净目录验证通过。
- [ ] CI 在 Windows 与 Linux 均通过。
- [ ] 仓库无密钥、无未授权 PDF、许可证与来源声明完整。
- [ ] 学习者通过全部阶段门禁，能独立重写核心机制。
