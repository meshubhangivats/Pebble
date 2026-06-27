"""Tests for LLM service."""

import pytest

from bot.services.llm import LLMService


@pytest.fixture
def llm_service(config, mock_openai_client):
    service = LLMService(config)
    service.client = mock_openai_client
    return service


@pytest.mark.asyncio
async def test_chat_returns_response(llm_service):
    """Test that chat returns the completion content."""
    messages = [{"role": "user", "content": "Hello"}]
    result = await llm_service.chat(messages)

    assert result == "Test response"
    llm_service.client.chat.completions.create.assert_called_once()


@pytest.mark.asyncio
async def test_chat_passes_model(llm_service):
    """Test that custom model is passed through."""
    messages = [{"role": "user", "content": "Hello"}]
    await llm_service.chat(messages, model="gpt-4o-mini")

    call_kwargs = llm_service.client.chat.completions.create.call_args.kwargs
    assert call_kwargs["model"] == "gpt-4o-mini"


@pytest.mark.asyncio
async def test_chat_with_vision_image_urls(llm_service):
    """Test vision with image URLs."""
    result = await llm_service.chat_with_vision(
        prompt="Describe this",
        image_urls=["https://example.com/img.png"],
    )

    assert result == "Test response"
    call_kwargs = llm_service.client.chat.completions.create.call_args.kwargs
    messages = call_kwargs["messages"]
    content = messages[0]["content"]
    assert any(c["type"] == "image_url" for c in content)


@pytest.mark.asyncio
async def test_chat_with_vision_image_bytes(llm_service):
    """Test vision with image bytes."""
    fake_image = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100

    result = await llm_service.chat_with_vision(
        prompt="What is this?",
        image_bytes_list=[fake_image],
    )

    assert result == "Test response"
    call_kwargs = llm_service.client.chat.completions.create.call_args.kwargs
    messages = call_kwargs["messages"]
    content = messages[0]["content"]
    image_parts = [c for c in content if c["type"] == "image_url"]
    assert len(image_parts) == 1
    assert image_parts[0]["image_url"]["url"].startswith("data:image/png;base64,")
