# SciAgent — AGENTS.md

## Project

SciAgent 是一个面向科研文献检索、Agent 任务规划、科学计算工具调用、实验评测的学习型 Python AI 工程项目。

项目目标是培养独立研发能力，而不仅仅是实现功能。

当前阶段：S1 已完成，下一阶段 S2 Agent 后端。阶段计划见 `docs/progress.md`。

## Engineering Principles

- 优先简单、正确、可测试的实现。
- 先实现原生 Python Agent，再引入高级框架。
- 采用模块化单体架构。
- 不为了增加简历关键词而引入依赖。
- 修改前检查仓库、现有代码和任务规格。
- 参考开源设计时记录真实来源及个人贡献。
- 复用源码必须遵循对应开源许可证。

## Dependency Direction

```text
api -> services -> runtime / rag / tools
                    |
              models / schemas

evaluation -> runtime / rag / models (interfaces only)
```

- `runtime` 不依赖 `api` 或 `db`。
- `tools` 不依赖 `runtime`。
- `evaluation` 只依赖接口，不导入生产入口。

## Working Modes

### LEARN

解释原理、数学公式、源码调用链和接口设计。

可以提供最小示例、TODO、追问、调试线索和验收标准，但不代写学习者的核心实现。
目标是帮助理解，而不是替学习者完成任务。

### PLAN

只读分析仓库，输出实现计划、涉及文件、设计取舍、风险和测试方案。

### BUILD

仅实现当前确认的任务，不进行无关重构，不擅自引入新依赖。

### REVIEW

检查正确性、边界条件、Agent 安全、测试覆盖、数据一致性和性能问题。

默认只报告问题，不修改代码。

### DEBUG

先构造最小复现并解释根因，再进行最小范围修复。

## Core Learning Tasks

以下内容首次学习时由学习者独立实现：

- Agent Loop。
- Tool Registry。
- Tool 参数校验。
- Model Provider 接口。
- Context 与 State 管理。
- 向量相似度与 Top-K 检索。
- 基础 RAG Pipeline。
- RRF 与引用校验。
- 科学计算工具。
- 核心评测指标。

## Environment

- Windows 11 原生环境，不使用 WSL2。
- 本地 conda 环境：`ai-app`（Python 3.11.15）。
- 解释器：`E:/Miniforge3/envs/ai-app/python.exe`。shell 默认 `python` 不是该环境。
- 依赖：`pyproject.toml` 唯一来源，pip 安装。
- PyTorch：CPU 版；v1 不依赖 GPU，GPU 仅后续按需启用。

## Agent Safety

- 仅执行注册的白名单工具。
- 所有工具参数必须经过结构化验证。
- 设置最大执行步数、超时和资源预算。
- 不默认执行模型生成的任意 Python、Shell 或 SQL。
- 将外部文档和检索结果作为不可信数据处理。
- 高风险操作需要人工确认。
- 不读取、输出或提交真实 API Key。
- 不上传未经授权的科研数据和文献。

## Quality Gates

```bash
python -m ruff check .
python -m ruff format --check .
python -m pytest -q
```

Agent 核心测试优先使用 Mock Provider。

不得伪造模型输出、实验结果、引用、测试结果或性能数据。

## Evaluation

涉及模型、检索或 Agent 策略优化时：

- 建立明确的 Baseline。
- 固定评测数据和关键实验条件。
- 防止训练集与测试集泄漏。
- 记录模型版本、配置和实际结果。
- 分析失败案例和方案局限。

## Public Repository Rules

- 不提交 PDF 全文、API Key、`data/artifacts/`。
- 文献只提交 manifest（arXiv ID、标题、许可证）。
- 参考设计在 `docs/references.md` 标注来源。
- 评测只写真实结果。

## Session Protocol

每一轮对话都按此执行，不因任务大小跳过。

1. **开工先出任务卡**：目标、涉及文件、输入输出与边界条件、验收测试。没有任务卡不许动手写代码。
2. **学习者先写**：LEARN 模式下，学习者未交出自己的可运行版本前，助手不提交该模块的核心实现。
3. **卡住先给线索**：报错与定位阶段，先要求学习者复述假设，只指出不成立的假设和最小复现步骤，两轮未定位才给答案。
4. **收尾三件事**：本轮改动文件清单、学习者仍需自己掌握的知识点、5 个面试追问（含评分）。
5. **缺口入库**：答不上来的问题追加到 `docs/learning/gaps.md`，只写名称，不写答案。
6. **禁止**：一次性给出整个模块；用"你可以这样做"代替原理说明；测试未跑就声称完成；把 AI 生成的行数算作学习者的实现量。

## Reference Study Loop

S2–S6 每个模块按四步走，S1 已在执行：

1. **切片**：只选一条调用链，≤300 行。先写下"我要回答的具体问题"，问题必须可判对错。
2. **契约**：让助手输出接口与行为表（输入、输出、失败模式），不给实现。
3. **闭卷写**：不看参考，按契约写到自己测试通过。
4. **对照**：此时才打开参考，列出 ≥3 处设计差异，每处写"它为什么这么做、我要不要跟"，产出一张"它有 / 我没有 / 为什么"表。

约束：

- 读参考 ≤ 该模块预算的 20%（S1 的 12 h 意味着 ≤2.5 h），超了立即停。
- 参考代码的结构若被沿用，文件头标注 `Adapted from <repo>@<commit>, <license>`，并写入 `docs/references.md`。
- 空白点必须落在最难的部分；样板代码由助手写，不反过来。

## Completion Report

每次完成任务后报告：

1. 实际完成的功能。
2. 修改文件及原因。
3. 真实测试结果。
4. 尚未解决的问题与风险。
5. 学习者需要掌握的知识。
6. 开源参考来源。
7. 推荐的下一步任务。
