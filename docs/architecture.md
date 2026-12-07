# Architecture

## Layers

```text
api -> services -> runtime / rag / tools
                    |
              models / schemas

evaluation -> runtime / rag / models (interfaces only)
```

- `runtime` must not import `api` or `db`.
- `tools` must not import `runtime`.
- `evaluation` must not import production entry points.

## Core interfaces

| Interface | Contract |
|---|---|
| `ModelProvider` | `async complete(messages, tools) -> ModelResponse` |
| `ToolRegistry` | `register(fn)` / `execute(ToolCall)` with whitelist validation |
| `AgentRuntime` | `async run(task, budget) -> AgentResult` |
| `Retriever` | `search(query, k) -> list[RetrievedChunk]` |
| `Orchestrator` | `async run(task) -> ResearchResult` |

## Error handling

| Situation | Behavior |
|---|---|
| Invalid tool arguments | Return a validation observation to the model |
| Tool timeout or crash | Convert to a structured error observation and trace it |
| Budget exhausted | Return partial result with an explicit stop reason |
| LLM API failure | Bounded retry, then fail with the trace preserved |
| Insufficient evidence | State the gap; never invent citations |
| Unstable numerical parameters | Reject with an explanation |

Detailed component behavior is added as each stage is implemented.
