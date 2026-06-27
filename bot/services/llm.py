"""OpenAI LLM service for chat and vision."""

import base64
import logging
from typing import AsyncIterator

from openai import AsyncOpenAI

from bot.config import Settings

logger = logging.getLogger(__name__)


class LLMService:
    """Async OpenAI client for chat completions and vision analysis."""

    def __init__(self, config: Settings):
        self.client = AsyncOpenAI(api_key=config.openai_api_key)
        self.default_model = "gpt-4o"

    async def chat(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 2000,
    ) -> str:
        """Generate a chat completion."""
        response = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content

    async def chat_with_vision(
        self,
        prompt: str,
        image_urls: list[str] | None = None,
        image_bytes_list: list[bytes] | None = None,
        model: str | None = None,
    ) -> str:
        """Analyze images using GPT-4o vision capabilities."""
        content = [{"type": "text", "text": prompt}]

        if image_urls:
            for url in image_urls:
                content.append({
                    "type": "image_url",
                    "image_url": {"url": url},
                })

        if image_bytes_list:
            for image_bytes in image_bytes_list:
                b64 = base64.b64encode(image_bytes).decode("utf-8")
                content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/png;base64,{b64}"},
                })

        messages = [{"role": "user", "content": content}]
        response = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            max_tokens=2000,
        )
        return response.choices[0].message.content

    async def chat_stream(
        self,
        messages: list[dict],
        model: str | None = None,
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        """Stream a chat completion token by token."""
        stream = await self.client.chat.completions.create(
            model=model or self.default_model,
            messages=messages,
            temperature=temperature,
            max_tokens=2000,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
