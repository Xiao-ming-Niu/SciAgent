from sciagent.runtime.types import ToolCall, ToolResult


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, object] = {}

    def execute(self, call: ToolCall) -> ToolResult:
        if call.name not in self._tools:
            return ToolResult(call_id=call.id, content=f"Unknown tool {call.name}", is_error=True)
        raise NotImplementedError("tool execution not implemented yet")
