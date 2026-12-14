"""End-to-end CLI demo for the S1 MiniAgent.

Run: python examples/agent_cli.py

The demo uses a scripted MockProvider so it runs offline. Replace it with
DeepSeekProvider to call a real model.
"""

import asyncio
from typing import Any

from sciagent.runtime.agent import AgentRuntime
from sciagent.runtime.provider import MockProvider
from sciagent.runtime.registry import ToolRegistry
from sciagent.runtime.types import AgentResult, ModelResponse, ToolCall


def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b


def build_runtime() -> AgentRuntime:
    registry = ToolRegistry()
    registry.register(add)
    registry.register(multiply)

    provider = MockProvider(
        [
            ModelResponse(
                content=None,
                tool_calls=[ToolCall(id="1", name="add", arguments={"a": 2, "b": 3})],
            ),
            ModelResponse(
                content=None,
                tool_calls=[ToolCall(id="2", name="multiply", arguments={"a": 7, "b": 6})],
            ),
            ModelResponse(
                content=None,
                tool_calls=[ToolCall(id="3", name="add", arguments={"a": "two", "b": 1})],
            ),
            ModelResponse(content="2 + 3 = 5, 7 * 6 = 42. The invalid call was rejected."),
        ]
    )
    return AgentRuntime(provider, registry)


def print_messages(messages: list[dict[str, Any]]) -> None:
    print("\n=== messages ===")
    for index, message in enumerate(messages, start=1):
        print(f"{index}. {message['role']}: {message.get('content')}")
        if message.get("tool_calls"):
            print(f"   tool_calls: {message['tool_calls']}")


def print_trace(result: AgentResult) -> None:
    print("\n=== trace ===")
    for entry in result.trace:
        print(
            f"step {entry.step}: tool={entry.tool_name} "
            f"args={entry.arguments} error={entry.is_error} "
            f"duration={entry.duration_s:.4f}s"
        )
        print(f"  result: {entry.result}")


async def main() -> None:
    runtime = build_runtime()
    result = await runtime.run("What is 2 + 3 and 7 * 6?")

    print(f"termination: {result.termination}")
    print(f"answer: {result.answer}")
    print_messages(result.messages)
    print_trace(result)


if __name__ == "__main__":
    asyncio.run(main())
