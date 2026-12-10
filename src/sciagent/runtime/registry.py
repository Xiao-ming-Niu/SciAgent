import inspect
import json
from collections.abc import Callable
from typing import Any, get_type_hints

from sciagent.runtime.types import ToolCall, ToolResult, ToolSpec

TYPE_MAP: dict[type, str] = {
    int: "integer",
    str: "string",
    float: "number",
    bool: "boolean",
}

JSON_TYPE_TO_PYTHON: dict[str, tuple[type, ...]] = {
    "integer": (int,),
    "number": (int, float),
    "string": (str,),
    "boolean": (bool,),
}


def _matches_type(value: Any, json_type: str) -> bool:
    if json_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if json_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return isinstance(value, JSON_TYPE_TO_PYTHON[json_type])


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, tuple[Callable[..., Any], ToolSpec]] = {}

    def register(self, fn: Callable[..., Any]) -> None:
        name = fn.__name__
        if name in self._tools:
            raise ValueError(f"Tool {name} already registered")

        try:
            hints = get_type_hints(fn)
        except (NameError, TypeError) as exc:
            raise ValueError(f"Unsupported annotation for {name}: {exc}") from exc

        properties: dict[str, dict[str, str]] = {}
        required: list[str] = []

        for param_name, param in inspect.signature(fn).parameters.items():
            annotation = hints.get(param_name, param.annotation)
            if annotation not in TYPE_MAP:
                raise ValueError(f"Unsupported annotation for {param_name}:{annotation}")
            properties[param_name] = {"type": TYPE_MAP[annotation]}
            if param.default is inspect.Parameter.empty:
                required.append(param_name)

        spec = ToolSpec(
            name=name,
            description=(fn.__doc__ or "").strip(),
            parameters={
                "type": "object",
                "properties": properties,
                "required": required,
            },
        )
        self._tools[name] = (fn, spec)

    def specs(self) -> list[dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": spec.name,
                    "description": spec.description,
                    "parameters": spec.parameters,
                },
            }
            for _, spec in self._tools.values()
        ]

    def _validate(self, call: ToolCall, spec: ToolSpec) -> str | None:
        propetries = spec.parameters["properties"]
        required = spec.parameters["required"]

        missing = [name for name in required if name not in call.arguments]
        if missing:
            return f"Missing required arguments: {', '.join(missing)}"

        extra = [name for name in call.arguments if name not in propetries]
        if extra:
            return f"Unexpected arguments: {', '.join(extra)}"

        for name, value in call.arguments.items():
            json_type = propetries[name]["type"]
            if not _matches_type(value, json_type):
                return f"Invalid type for {name}: expected {json_type}, got {type(value).__name__}"
        return None

    def execute(self, call: ToolCall) -> ToolResult:
        if call.name not in self._tools:
            return ToolResult(
                call_id=call.id,
                content=f"Unknown tool {call.name}",
                is_error=True,
            )

        fn, spec = self._tools[call.name]
        error = self._validate(call, spec)
        if error is not None:
            return ToolResult(call_id=call.id, content=error, is_error=True)

        try:
            result = fn(**call.arguments)
        except Exception as exc:
            return ToolResult(
                call_id=call.id,
                content=f"Error :{type(exc).__name__}: {exc}",
                is_error=True,
            )

        content = json.dumps(result) if isinstance(result, (dict, list)) else str(result)

        return ToolResult(call_id=call.id, content=content, is_error=False)
