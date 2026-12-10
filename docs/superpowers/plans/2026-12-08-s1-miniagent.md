# S1 MiniAgent 任务卡

日期：2026-12-08　｜　对应进度：`docs/progress.md` 的 S1
执行方式：LEARN 模式。核心实现由学习者手写，助手只出任务卡、审代码、给线索。

## 0 开工前（10 分钟）

1. 先提交现有骨架：`src/sciagent/runtime/`、`tests/unit/runtime/`，单独一个 commit。
2. 把 `Answer.txt` 移进 `docs/learning/`，根目录不留临时文件。
3. 本卡片的完成标准 = 门禁，不是"写完了"。

## 1 本轮范围

**做**：`runtime/types.py` 补全、`runtime/registry.py`、`runtime/provider.py`、`runtime/agent.py`、对应测试、一个 CLI demo。
**不做**：FastAPI、RAG、流式输出、重试装饰器、多 provider 路由、真实 API 的测试。理由：S2 起才需要。

## 1.5 参考切片（只读这些，总预算 ≤2.5 h）

| 要回答的问题 | 读什么 | 不许读 |
|---|---|---|
| 工具参数校验失败时，抛异常还是回填给模型？ | smolagents `src/smolagents/tools.py` 里 Tool 的定义与参数校验那段 | models.py、memory.py、managed agent |
| 一次 step 里，消息如何追加、工具结果如何序列化？ | 同库 `agents.py` 里 step 的执行体（一两百行） | 整个 run、streaming、多 agent 编排 |

规则：先写清你要回答的那一个问题，只找这个答案，找到立刻退出。你已读过 MultiStepAgent，这部分的额度用掉了大半，剩下的两次查证控制在 40 分钟内。

收尾产出：一张三行的表——smolagents 有 / 我没有 / 为什么。这张表进 `docs/learning/s1.md`，也进简历素材。

时间账：读 2.5 h、写 8 h、对照与口述 1.5 h。读超预算就停手。

## 2 行为契约

### 2.1 ToolRegistry

- `register(fn)`：从函数签名与类型注解生成 `ToolSpec`（含 JSON Schema 形式的 `parameters`）。
- `specs()`：返回白名单，供 provider 组装 tools 参数。
- `execute(call) -> ToolResult`：**四种失败一律返回 `is_error=True` 的 ToolResult，绝不抛异常**：
  未知工具 / 缺必填参数 / 多出未定义参数 / 类型不符。
- 保留现有 `"Unknown tool"` 文案（`tests/unit/runtime/test_registry.py` 已断言）。
- 注册期遇到无法解析的注解直接报错——把错误锁在开发期，不要留到运行期。

### 2.2 ModelProvider

- 协议：`async complete(messages, tools) -> ModelResponse`，不暴露供应商细节。
- `MockProvider`：脚本化响应序列；序列耗尽时抛明确异常（不是 IndexError）。
- `DeepSeekProvider`：OpenAI 兼容 `/chat/completions`；把 `tool_calls` 解成 `ToolCall`；
  用 `httpx.MockTransport` 做无网络测试；真实调用打 `@pytest.mark.live`，默认跳过。

### 2.3 AgentRuntime

- `async run(task, *, max_steps=8, timeout_s=60.0) -> AgentResult`
- 终止原因枚举与 spec 一致：`final_answer` / `step_limit` / `timeout` / `budget_exhausted` / `unrecoverable_error`。
  S1 只需实现前三种的判定逻辑，枚举先留全。
- 工具校验失败作为 observation 回填 messages，循环继续。
- 每步写 trace：step 序号、工具名、参数、结果摘要、耗时。

## 3 必须由你决定的三个设计点（面试会问）

1. `ToolResult.content` 用 `str` 还是 `Any`？str 会丢结构化信息，Any 会让 provider 序列化变复杂。选一个并写理由。
2. 校验失败的调用算不算一个 step？算，模型乱调工具会烧穿预算；不算，有死循环风险。给出你的规则和理由。
3. `content is None` 且没有 tool_calls 时，算成功还是错误？现在的 demo 返回 `""`，这是隐藏 bug。

每个决定写 2 行理由，收尾时进 `docs/learning/s1.md`。

## 4 验收测试（4 个必过 + 1 加分）

| # | 场景 | 断言 |
|---|---|---|
| T1 | 正常链路：模型要 `add(2,3)` → 工具返回 5 → 模型答 "5" | `termination == final_answer`；`answer == "5"`；trace 2 步；工具执行 1 次 |
| T2 | 工具报错后修正：第一次调用除零 → observation 带错误 → 模型改参数成功 | `termination == final_answer`；messages 里能查到那条错误 observation；工具执行 2 次 |
| T3 | 非法参数：`add(a="two", b=3)` | 工具**未执行**（调用计数为 0）；observation `is_error=True`；循环继续并最终结束 |
| T4 | 步数超限：`max_steps=3`，模型每回合都调工具 | `termination == step_limit`；工具执行 ≤ 3；trace 长度 == 3 |
| T5 | 加分·超时：provider 内 `asyncio.sleep(1)`，`timeout_s=0.1` | `termination == timeout`；不真等 60 秒 |

所有测试用 MockProvider，零网络。`pytest-asyncio` 已是 `asyncio_mode = auto`，不需要写装饰器。

## 5 你代码里已有的两个坑（先证明，再修）

`examples/mini_agent_demo.py`：

1. `MockModel.complete` 在脚本序列耗尽时抛 IndexError。
2. `run_agent` 在 `content is None` 时返回 `""`，把"模型什么都没说"当成成功。

要求：先各写一个**失败**的测试证明坑存在，再修。这正好是门禁里"定位埋入的 2 个 bug"。

## 6 时间盒（总计约 12 h）

| 环节 | 预算 |
|---|---|
| types + registry + 校验 | 0.5 天 |
| provider（Mock + httpx 测试） | 0.5 天 |
| agent loop + T1–T4 | 1 天 |
| DeepSeek provider + trace + CLI | 0.5 天 |

超时 1.5 倍就停下来找原因，不要把预算吃进 S2。

## 7 收尾（缺一项不算完）

1. `python -m ruff check .`、`python -m ruff format --check .`、`python -m pytest -q` 全绿。
2. `docs/learning/s1.md` 按模板填，「我的理解」与「面试问答」两节自己写。
3. `docs/learning/gaps.md` 追加本轮没答上来的问题（只写名称）。
4. commit + tag `v0.1.0`（必须在 GitHub CI 绿之后打）。
5. `docs/progress.md` 把 S1 改成已完成并写日期与真实测试数。

## 8 给助手的约束（复制给 Claude Code）

```text
按本卡执行，LEARN 模式。规则：
1. 不写核心实现。最多给函数签名、伪代码、3 条提示、一个失败的测试。
2. 一次只讲一个概念，讲完停下问我一个问题。
3. 我写完你审，只报问题不重写，最后一句说能不能提交。
4. 每轮结束给 5 个面试追问并评分，答不上来的追加到 gaps.md。
5. 如果我要你直接写 registry/agent/provider 的实现，拒绝并让我先给方案。
```
