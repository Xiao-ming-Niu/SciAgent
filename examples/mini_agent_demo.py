"""A minimal, framework-free agent loop for learning purposes.

Run: python examples/mini_agent_demo.py
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class ModelResponse:
    content: str | None = None
    tool_calls: list[ToolCall] = field(default_factory=list)


class MockModel:
    """A scripted model: returns pre-defined responses in order."""

    def __init__(self, responses: list[ModelResponse]) -> None:
        self._responses = responses
        self._index = 0

    def complete(self, messages: list[dict[str, Any]]) -> ModelResponse:
        print(f"  model sees {len(messages)} messages")
        response = self._responses[self._index]
        self._index += 1
        return response


def add(a: int, b: int) -> int:
    return a + b


TOOLS: dict[str, Callable[..., Any]] = {"add": add}


def execute_tool(call: ToolCall) -> str:
    if call.name not in TOOLS:
        return f"Error: unknown tool {call.name}"
    try:
        result = TOOLS[call.name](**call.arguments)
    except Exception as exc:
        return f"Error: {type(exc).__name__}: {exc}"
    return str(result)


def run_agent(task: str, model: MockModel, max_steps: int = 5) -> str:
    messages: list[dict[str, Any]] = [{"role": "user", "content": task}]

    for step in range(1, max_steps + 1):
        print(f"step {step}")
        response = model.complete(messages)

        if not response.tool_calls:
            return response.content or ""

        messages.append(
            {
                "role": "assistant",
                "content": response.content,
                "tool_calls": [
                    {"id": call.id, "name": call.name, "arguments": call.arguments}
                    for call in response.tool_calls
                ],
            }
        )

        for call in response.tool_calls:
            observation = execute_tool(call)
            print(f"  tool {call.name}({call.arguments}) -> {observation}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": observation})

    return "Stopped: step limit reached"


def main() -> None:
    model = MockModel(
        [
            ModelResponse(tool_calls=[ToolCall(id="1", name="add", arguments={"a": 2, "b": 3})]),
            ModelResponse(content="The result is 5."),
        ]
    )
    answer = run_agent("What is 2 + 3?", model)
    print(f"final: {answer}")


if __name__ == "__main__":
    main()
