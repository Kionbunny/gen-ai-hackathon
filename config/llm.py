"""
LLM Factory — Returns a configured chat model for the selected provider.
Supported providers:
- azure: Azure AI Foundry (Anthropic models)
"""
from dataclasses import dataclass
from typing import Any

from config.settings import settings


@dataclass
class _SimpleResponse:
    content: str


class AzureFoundryChatClient:
    """
    Minimal adapter so Azure AI Foundry Anthropic models behave like
    `llm.invoke(messages)` used by the current agents.
    """

    def __init__(self, endpoint: str, api_key: str, deployment: str, temperature: float = 0.0):
        self.endpoint = endpoint
        self.api_key = api_key
        self.deployment = deployment
        self.temperature = temperature

    def invoke(self, messages: list[Any]) -> _SimpleResponse:
        from anthropic import AnthropicFoundry

        payload: list[dict[str, str]] = []
        for msg in messages:
            msg_type = getattr(msg, "type", "human")
            role = "user" if msg_type in ("human", "user", "system") else "assistant"

            payload.append({"role": role, "content": str(getattr(msg, "content", ""))})

        host = self.endpoint.replace("https://", "").split("/")[0]
        resource = host.split(".")[0]
        client = AnthropicFoundry(resource=resource, api_key=self.api_key)

        response = client.messages.create(
            model=self.deployment,
            max_tokens=4096,
            messages=payload,
        )

        text_parts = []
        for block in getattr(response, "content", []):
            if getattr(block, "type", None) == "text":
                text_parts.append(getattr(block, "text", ""))

        return _SimpleResponse(content="".join(text_parts).strip())


def get_llm(temperature: float = 0):
    """
    Returns an Azure AI Foundry Anthropic client.
    """
    if not settings.azure_ai_endpoint or not settings.azure_ai_api_key:
        raise ValueError(
            "AZURE_AI_ENDPOINT or AZURE_AI_API_KEY is missing."
        )

    return AzureFoundryChatClient(
        endpoint=settings.azure_ai_endpoint,
        api_key=settings.azure_ai_api_key,
        deployment=settings.azure_ai_deployment,
        temperature=temperature,
    )
