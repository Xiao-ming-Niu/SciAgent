import asyncio
import json
import os

import httpx
import pytest

from sciagent.runtime.provider import DeepSeekProvider, MockProvider, ProviderExhaustedError
from sciagent.runtime.types import ModelResponse, ToolCall


def test_mock_provider_returns_in_order():
    first = ModelResponse(content="first")
    second = ModelResponse(
        content=None, tool_calls=[ToolCall(id="call_1", name="add", arguments={"a": 2, "b": 3})]
    )
    provider = MockProvider([first, second])

    async def run():
        assert await provider.complete([], []) == first
        assert await provider.complete([], []) == second

        with pytest.raises(ProviderExhaustedError):
            await provider.complete([], [])

    asyncio.run(run())


def test_deepseek_provider_parses_tool_calls():
    messages = [{"role": "user", "content": "Calculate 2+3"}]
    tools = [
        {
            "type": "function",
            "function": {
                "name": "add",
                "description": "Add two integers",
                "parameters": {
                    "type": "object",
                    "properties": {"a": {"type": "integer"}, "b": {"type": "integer"}},
                    "required": ["a", "b"],
                },
            },
        }
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "POST"
        assert str(request.url) == "https://api.deepseek.com/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-key"
        assert json.loads(request.content) == {
            "model": "deepseek-chat",
            "messages": messages,
            "tools": tools,
        }

        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "call_1",
                                    "type": "function",
                                    "function": {
                                        "name": "add",
                                        "arguments": json.dumps({"a": 2, "b": 3}),
                                    },
                                }
                            ],
                        }
                    }
                ]
            },
        )

    async def run():
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            provider = DeepSeekProvider(api_key="test-key", client=client)
            response = await provider.complete(messages, tools)

            assert response.content is None
            assert response.tool_calls == [
                ToolCall(id="call_1", name="add", arguments={"a": 2, "b": 3})
            ]
            assert not client.is_closed

    asyncio.run(run())


def test_deepseek_provider_parses_content_only():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"role": "assistant", "content": "Hello!"}}]},
        )

    async def run():
        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            provider = DeepSeekProvider(api_key="test-key", client=client)
            response = await provider.complete(
                [{"role": "user", "content": "Hello"}],
                [],
            )
            assert response == ModelResponse(content="Hello!", tool_calls=[])

    asyncio.run(run())


@pytest.mark.live
@pytest.mark.skipif(
    os.getenv("RUN_LIVE_TESTS") != "1" or not os.getenv("DEEPSEEK_API_KEY"),
    reason="Live test requires explicit opt-in and DEEPSEEK_API_KEY",
)
def test_deepseek_provider_live():
    async def run():
        provider = DeepSeekProvider(api_key=os.environ["DEEPSEEK_API_KEY"])
        response = await provider.complete(
            [{"role": "user", "content": "Reply with hello."}],
            [],
        )
        assert response.content
        assert response.tool_calls == []

    asyncio.run(run())
