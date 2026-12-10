import json

import pytest

from sciagent.runtime.registry import ToolRegistry
from sciagent.runtime.types import ToolCall


def add(a: int, b: int) -> int:
    "Add two integers."
    return a + b


def test_valid_call_returns_result():
    registry = ToolRegistry()
    registry.register(add)

    result = registry.execute(ToolCall(id="1", name="add", arguments={"a": 2, "b": 3}))

    assert result.is_error is False
    assert result.content == "5"


def test_unknown_tool_returns_error_result():
    registry = ToolRegistry()
    result = registry.execute(ToolCall(id="1", name="missing", arguments={}))

    assert result.is_error is True
    assert "Unknown tool" in result.content


def test_spec_expose_schema():
    registry = ToolRegistry()
    registry.register(add)

    spec = registry.specs()[0]["function"]

    assert spec["name"] == "add"
    assert spec["description"] == "Add two integers."
    assert spec["parameters"]["properties"]["a"]["type"] == "integer"
    assert spec["parameters"]["properties"]["b"]["type"] == "integer"
    assert spec["parameters"]["required"] == ["a", "b"]


def greet(name: str, times: int = 1) -> str:
    """Greet someone."""
    return f"Hello {name}!" * times


def test_greet():
    registry = ToolRegistry()
    registry.register(greet)

    assert registry.specs()[0]["function"]["parameters"]["required"] == ["name"]


def test_missing_argument_returns_error_without_calling_tool():
    calls: list[tuple[int, int]] = []

    def add(a: int, b: int) -> int:
        calls.append((a, b))
        return a + b

    registry = ToolRegistry()
    registry.register(add)

    result = registry.execute(ToolCall(id="1", name="add", arguments={"a": 2}))

    assert result.is_error is True
    assert "missing" in result.content.lower()
    assert calls == []


def test_extra_argument_returns_error_without_calling_tool():
    calls: list[tuple[int, int]] = []

    def add(a: int, b: int) -> int:
        calls.append((a, b))
        return a + b

    registry = ToolRegistry()
    registry.register(add)

    result = registry.execute(ToolCall(id="1", name="add", arguments={"a": 2, "b": 3, "c": 4}))

    assert result.is_error is True
    assert "unexpected" in result.content.lower()
    assert calls == []


def test_wrong_type_returns_error_without_calling_tool():
    calls: list[tuple[int, int]] = []

    def add(a: int, b: int) -> int:
        calls.append((a, b))
        return a + b

    registry = ToolRegistry()
    registry.register(add)

    result = registry.execute(ToolCall(id="1", name="add", arguments={"a": "two", "b": "3"}))

    assert result.is_error is True
    assert "invalid" in result.content.lower()
    assert calls == []


def test_duplicate_registration_raises():
    registry = ToolRegistry()
    registry.register(add)

    with pytest.raises(ValueError):
        registry.register(add)


def test_unresolvable_annotation_raises():
    def broken(x: "MissingType") -> None:  # noqa: F821
        pass

    registry = ToolRegistry()

    with pytest.raises(ValueError):
        registry.register(broken)


def test_dict_result_is_json_string():
    def stats() -> dict[str, int]:
        """Return some stats."""
        return {"ok": 1}

    registry = ToolRegistry()
    registry.register(stats)

    result = registry.execute(ToolCall(id="1", name="stats", arguments={}))

    assert result.is_error is False
    assert json.loads(result.content) == {"ok": 1}
