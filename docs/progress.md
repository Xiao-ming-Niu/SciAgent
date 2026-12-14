# 项目进度

只记录真实完成并验证过的内容。门禁未通过时保持「进行中」。

| 阶段 | 状态 | 门禁 | 完成日期 |
| --- | --- | --- | --- |
| S0 工程基线 | 已完成 | 环境检查、ruff、pytest、CI | 2026-12-07 |
| S1 MiniAgent | 已完成 | 5 个 Agent 场景测试与 CLI demo | 2026-12-14 |
| S2 Agent 后端 | 未开始 | 422 校验与 SSE 顺序测试 | — |
| S3 Basic RAG | 未开始 | 余弦单测与小语料排序 | — |
| S4 Agentic RAG | 未开始 | 引用追溯与证据不足停止 | — |
| S5 LangGraph | 未开始 | 恢复不重复执行 | — |
| S6 科学计算 | 未开始 | 解析解与收敛阶 | — |
| S7 评测 | 未开始 | 指标手算验证与失败分析 | — |
| S8 交付 | 未开始 | 冷启动与 CI 通过 | — |

## S0 验证记录

- Python：3.11.15（`ai-app`）
- PyTorch：2.15.0+cpu
- CUDA 可用：False（v1 使用 CPU，未安装 GPU 构建）
- `ruff check`：通过
- `pytest`：3 passed
- CI：尚未推送远端，推送后验证

## S1 验证记录

- 测试：21 passed, 1 skipped（live 测试默认跳过）
- `ruff check` / `ruff format --check`：通过
- 场景：T1 正常链路、T2 工具报错恢复、T3 非法参数、T4 步数上限、T5 超时
- CLI：`examples/agent_cli.py` 可运行
- tag `v0.1.0`：待 CI 与远端就绪
