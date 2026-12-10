from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any


def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b


def multiply(a: int, b: int) -> int:
    """Multiply two integers."""
    return a * b


TOOLS: dict[str, Callable[..., Any]] = {"add": add, "multiply": multiply}

PARAMETERS: dict[str, dict[str, Any]] = {
    "add": {
        "type": "object",
        "properties": {
            "a": {"type": "integer"},
            "b": {"type": "integer"},
        },
        "required": ["a", "b"],
    },
    "multiply": {
        "type": "object",
        "properties": {
            "a": {"type": "integer"},
            "b": {"type": "integer"},
        },
        "required": ["a", "b"],
    },
}

SPECS = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": fn.__doc__ or "",
            "parameters": PARAMETERS[name],
        },
    }
    for name, fn in TOOLS.items()
]


def execute(name: str, arguments: dict[str, Any]) -> str:
    if name not in TOOLS:
        return f"Error: unknown tool {name}"

    parameters = PARAMETERS[name]
    properties = parameters["properties"]

    missing = [key for key in parameters["required"] if key not in arguments]
    if missing:
        return f"Error: missing required argument(s): {', '.join(missing)}"

    extra = [key for key in arguments if key not in properties]
    if extra:
        return f"Error: unexpected argument(s): {', '.join(extra)}"

    for key, value in arguments.items():
        expected = properties[key]["type"]
        if expected == "integer" and not isinstance(value, int):
            return f"Error: argument {key} must be integer"
        if expected == "string" and not isinstance(value, str):
            return f"Error: argument {key} must be string"

    result = TOOLS[name](**arguments)
    if isinstance(result, (dict, list)):
        return json.dumps(result)
    return str(result)


def main() -> None:
    print("--- what the model sees ---")
    print(json.dumps(SPECS, indent=2))
    print("--- calls ---")
    print(execute("add", {"a": 2, "b": 3}))
    print(execute("add", {"a": 2}))
    print(execute("add", {"a": 2, "b": 3, "c": 4}))
    print(execute("add", {"a": "two", "b": 3}))
    print(execute("missing", {}))

    print(execute("multiply", {"a": 2, "b": 3}))
    print(execute("multiply", {"a": 2}))
    print(execute("multiply", {"a": 2, "b": "x"}))


if __name__ == "__main__":
    main()
