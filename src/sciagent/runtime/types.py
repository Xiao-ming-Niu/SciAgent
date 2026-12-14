from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass(frozen=True)
class ToolResult:
    call_id: str
    content: str
    is_error: bool = False


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class ModelResponse:
    content: str | None
    tool_calls: list[ToolCall] = field(default_factory=list)


class TerminationReason(StrEnum):
    FINAL_ANSWER = "final_answer"
    STEP_LIMIT = "step_limit"
    TIMEOUT = "timeout"
    BUDGET_EXHAUSTED = "budget_exhausted"
    UNRECOVERABLE_ERROR = "unrecoverable_error"


@dataclass(frozen=True)
class TraceEntry:
    step: int
    tool_name: str | None
    arguments: dict[str, Any] | None
    result: str | None
    is_error: bool
    duration_s: float


@dataclass(frozen=True)
class AgentResult:
    answer: str | None
    termination: TerminationReason
    trace: list[TraceEntry]
    messages: list[dict[str, Any]]
