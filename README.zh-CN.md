# SciAgent

一个从零实现、以学习为导向的科研深度研究与实验智能体。

SciAgent 将科研问题转化为可追溯的流程：规划任务、检索文献证据、设计数值实验、
调用经过校验的科学计算工具、验证结果，并生成带引用的报告。

> 状态：S0 与 S1 已完成，下一阶段 S2（Agent 后端）。尚未产生任何评测数字。

## 项目目标

- 不依赖 Agent 框架，独立实现 Agent Loop、工具注册与预算控制。
- 构建带证据 ID 和引用校验的科研 RAG。
- 在同一接口下对比原生编排与 LangGraph 工作流。
- 用解析解和收敛阶验证数值工具。
- 用人工审核的小数据集评测检索与工具调用行为。

## 路线图

| 阶段 | 内容 | 状态 |
|---|---|---|
| S0 | 工程基线、打包、CI | 已完成 |
| S1 | 原生 Agent Loop、工具注册、模型适配 | 已完成 |
| S2 | FastAPI 后端与任务 API | 下一阶段 |
| S3 | 基础 RAG 与 embedding | 计划中 |
| S4 | Agentic RAG、证据与重排序 | 计划中 |
| S5 | LangGraph 工作流与恢复 | 计划中 |
| S6 | 科学计算工具 | 计划中 |
| S7 | 评测体系与对照实验 | 计划中 |
| S8 | 部署与公开发布 | 计划中 |

## 快速开始

需要 Python 3.11 或更高版本。

```bash
mamba create -n sciagent python=3.11
mamba activate sciagent
python -m pip install -e ".[dev]"
python scripts/check_env.py
python -m pytest -q
```

可选：S3 起使用的 CPU 版 PyTorch。

```bash
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -e ".[embeddings]"
```

v1 不依赖 GPU；后续需要时再切换到对应 CUDA 索引。

## 许可证

MIT，见 `LICENSE`。
