import asyncio
import time

import pytest

from sciagent.runtime.agent import AgentRuntime
from sciagent.runtime.provider import MockProvider, ModelResponse
from sciagent.runtime.registry import ToolRegistry
from sciagent.runtime.types import TerminationReason, ToolCall


@pytest.mark.asyncio
async def test_final_answer_after_one_tool_call():
    calls: list[tuple[int, int]] = []

    def add(a: int, b: int) -> int:
        calls.append((a, b))
        return a + b

    registry = ToolRegistry()
    registry.register(add)
    provider = MockProvider(
        [
            ModelResponse(
                content=None, tool_calls=[ToolCall(id="1", name="add", arguments={"a": 2, "b": 3})]
            ),
            ModelResponse(content="5"),
        ]
    )
    runtime = AgentRuntime(provider, registry)

    result = await runtime.run("What is 2 + 3?")

    assert result.termination == TerminationReason.FINAL_ANSWER
    assert result.answer == "5"
    assert len(result.trace) == 2
    assert calls == [(2, 3)]


async def test_tool_error_is_observed_and_recovered():
    calls: list[tuple[int, int]] = []

    def divide(a: int, b: int) -> float:
        calls.append((a, b))
        return a / b

    registry = ToolRegistry()
    registry.register(divide)
    provider = MockProvider(
        [
            ModelResponse(
                content=None,
                tool_calls=[ToolCall(id="1", name="divide", arguments={"a": 1, "b": 0})],
            ),
            ModelResponse(
                content=None,
                tool_calls=[ToolCall(id="2", name="divide", arguments={"a": 1, "b": 1})],
            ),
            ModelResponse(content="1.0"),
        ]
    )
    runtime = AgentRuntime(provider, registry)

    result = await runtime.run("Divide 1 by 1?")

    assert result.termination == TerminationReason.FINAL_ANSWER
    assert result.answer == "1.0"
    assert calls == [(1, 0), (1, 1)]
    assert any(
        "ZeroDivisionError" in message.get("content", "")
        for message in result.messages
        if message["role"] == "tool"
    )
    assert any(entry.is_error for entry in result.trace)


async def test_invalid_arguments_are_observed_without_calling_tool():
    calls: list[tuple[int, int]] = []

    def add(a: int, b: int) -> int:
        calls.append((a, b))
        return a + b

    registry = ToolRegistry()
    registry.register(add)
    provider = MockProvider(
        [
            ModelResponse(
                content=None,
                tool_calls=[ToolCall(id="1", name="add", arguments={"a": "two", "b": 3})],
            ),
            ModelResponse(content="recovered"),
        ]
    )
    runtime = AgentRuntime(provider, registry)

    result = await runtime.run("Add two numbers")

    assert result.termination == TerminationReason.FINAL_ANSWER
    assert result.answer == "recovered"
    assert calls == []
    assert any(entry.is_error for entry in result.trace)


async def test_step_limit_stops_the_loop():
    calls: list[tuple[int, int]] = []

    def add(a: int, b: int) -> int:
        calls.append((a, b))
        return a + b

    registry = ToolRegistry()
    registry.register(add)
    provider = MockProvider(
        [
            ModelResponse(
                content=None,
                tool_calls=[ToolCall(id=str(i), name="add", arguments={"a": i, "b": 1})],
            )
            for i in range(5)
        ]
    )
    runtime = AgentRuntime(provider, registry)

    result = await runtime.run("Loop", max_steps=3)

    assert result.termination == TerminationReason.STEP_LIMIT
    assert len(result.trace) == 3
    assert len(calls) == 3


class SlowProvider:
    async def complete(self, messages, tools):
        await asyncio.sleep(1)
        return ModelResponse(content="late")


async def test_timeout_stops_the_run():
    registry = ToolRegistry()
    runtime = AgentRuntime(SlowProvider(), registry)

    started = time.monotonic()
    result = await runtime.run("Slow task", timeout_s=0.1)
    elapsed = time.monotonic() - started

    assert result.termination == TerminationReason.TIMEOUT
    assert elapsed < 0.5
    assert result.trace
    assert result.trace[-1].is_error is True
