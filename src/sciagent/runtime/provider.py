import json
from collections import deque
from typing import Any, Protocol

import httpx

from sciagent.runtime.types import ModelResponse, ToolCall


class ModelProvider(Protocol):
    async def complete(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> ModelResponse: ...


class ProviderExhaustedError(Exception):
    pass


class MockProvider:
    def __init__(self, responses: list[ModelResponse]) -> None:
        self._response = deque(responses)

    async def complete(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> ModelResponse:
        if not self._response:
            raise ProviderExhaustedError("No more mock responses")
        return self._response.popleft()


class DeepSeekProvider:
    def __init__(
        self,
        api_key: str,
        model: str = "deepseek-chat",
        base_url: str = "https://api.deepseek.com",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._api_key = api_key
        self._model = model
        self._base_url = base_url.rstrip("/")
        self._client = client

    async def complete(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> ModelResponse:
        if self._client is not None:
            return await self._complete(self._client, messages, tools)

        async with httpx.AsyncClient(timeout=60.0) as client:
            return await self._complete(client, messages, tools)

    async def _complete(
        self,
        clinent: httpx.AsyncClient,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> ModelResponse:
        response = await clinent.post(
            f"{self._base_url}/v1/chat/completions",
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "model": self._model,
                "messages": messages,
                "tools": tools,
            },
        )

        message = response.json()["choices"][0]["message"]
        tool_calls = [
            ToolCall(
                id=call["id"],
                name=call["function"]["name"],
                arguments=json.loads(call["function"]["arguments"]),
            )
            for call in (message.get("tool_calls") or [])
        ]

        return ModelResponse(content=message.get("content"), tool_calls=tool_calls)
