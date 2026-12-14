import asyncio
import json
import time
from typing import Any

from sciagent.runtime.provider import ModelProvider
from sciagent.runtime.registry import ToolRegistry
from sciagent.runtime.types import (
    AgentResult,
    ModelResponse,
    TerminationReason,
    ToolCall,
    ToolResult,
    TraceEntry,
)


class AgentRuntime:
    def __init__(self, provider: ModelProvider, registry: ToolRegistry) -> None:
        self._provider = provider
        self._registry = registry

    @staticmethod
    def _assistant_message(response: ModelResponse) -> dict[str, Any]:
        message: dict[str, Any] = {
            "role": "assistant",
            "content": response.content,
        }

        if response.tool_calls:
            message["tool_calls"] = [
                {
                    "id": call.id,
                    "type": "function",
                    "function": {"name": call.name, "arguments": json.dumps(call.arguments)},
                }
                for call in response.tool_calls
            ]

        return message

    @staticmethod
    def _tool_trace(
        step: int, observations: list[tuple[ToolCall, ToolResult]], started: float, time_out: bool
    ) -> TraceEntry:
        tool_name = None
        arguments = None

        if len(observations) == 1:
            call, observation = observations[0]

            tool_name = call.name
            arguments = call.arguments
            result = observation.content

        elif observations:
            result = json.dumps(
                [
                    {
                        "call_id": call.id,
                        "tool_name": call.name,
                        "arguments": call.arguments,
                        "result": observation.content,
                        "is_error": observation.is_error,
                    }
                    for call, observation in observations
                ],
                ensure_ascii=False,
            )
        else:
            result = "Timeout before tool execution"

        return TraceEntry(
            step=step,
            tool_name=tool_name,
            arguments=arguments,
            result=result,
            is_error=time_out or any(observation.is_error for _, observation in observations),
            duration_s=time.monotonic() - started,
        )

    async def run(self, task: str, *, max_steps: int = 8, timeout_s: float = 60.0) -> AgentResult:
        deadline = time.monotonic() + timeout_s

        messages: list[dict[str, Any]] = [
            {
                "role": "user",
                "content": task,
            }
        ]

        trace: list[TraceEntry] = []

        def finish(termination: TerminationReason, answer: str | None = None) -> AgentResult:
            return AgentResult(
                answer=answer,
                termination=termination,
                trace=trace,
                messages=messages,
            )

        for step in range(1, max_steps + 1):
            started = time.monotonic()
            remaining = deadline - started

            if remaining <= 0:
                return finish(TerminationReason.TIMEOUT)

            try:
                response = await asyncio.wait_for(
                    self._provider.complete(
                        messages,
                        self._registry.specs(),
                    ),
                    timeout=remaining,
                )
            except TimeoutError:
                trace.append(
                    TraceEntry(
                        step=step,
                        tool_name=None,
                        arguments=None,
                        result="Model call time out",
                        is_error=True,
                        duration_s=time.monotonic() - started,
                    )
                )
                return finish(TerminationReason.TIMEOUT)
            except Exception as exc:
                trace.append(
                    TraceEntry(
                        step=step,
                        tool_name=None,
                        arguments=None,
                        result=f"{type(exc).__name__}: {exc}",
                        is_error=True,
                        duration_s=time.monotonic() - started,
                    )
                )
                return finish(TerminationReason.UNRECOVERABLE_ERROR)

            messages.append(self._assistant_message(response))

            if not response.tool_calls:
                timed_out = time.monotonic() >= deadline
                has_answer = bool(response.content and response.content.strip())

                trace.append(
                    TraceEntry(
                        step=step,
                        tool_name=None,
                        arguments=None,
                        result=response.content,
                        is_error=timed_out or not has_answer,
                        duration_s=time.monotonic() - started,
                    )
                )

                if timed_out:
                    return finish(TerminationReason.TIMEOUT)

                if not has_answer:
                    return finish(TerminationReason.UNRECOVERABLE_ERROR)

                return finish(TerminationReason.FINAL_ANSWER, response.content)

            observations: list[tuple[ToolCall, ToolResult]] = []

            timed_out = False
            for call in response.tool_calls:
                if time.monotonic() >= deadline:
                    break

                try:
                    observation = self._registry.execute(call)
                except Exception as exc:
                    observation = ToolResult(
                        call_id=call.id,
                        content=f"Error:{type(exc).__name__}: {exc}",
                        is_error=True,
                    )

                observations.append((call, observation))
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": call.id,
                        "content": observation.content,
                    }
                )

                if time.monotonic() >= deadline:
                    timed_out = True
                    break

            trace.append(
                self._tool_trace(
                    step=step,
                    observations=observations,
                    started=started,
                    time_out=timed_out,
                )
            )
            if timed_out:
                return finish(TerminationReason.TIMEOUT)

        return finish(TerminationReason.STEP_LIMIT)
