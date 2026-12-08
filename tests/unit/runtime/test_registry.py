from sciagent.runtime.registry import ToolRegistry
from sciagent.runtime.types import ToolCall


def test_unknown_tool_returns_error_result():
    registry = ToolRegistry()
    result = registry.execute(ToolCall(id="1", name="missing", arguments={}))

    assert result.is_error is True
    assert "Unknown tool" in result.content
