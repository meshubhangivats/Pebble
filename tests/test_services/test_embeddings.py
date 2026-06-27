"""Tests for embeddings service."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from bot.services.embeddings import EmbeddingsService


@pytest.fixture
def embeddings_service(config, mock_openai_client):
    service = EmbeddingsService(config)
    service.client = mock_openai_client
    return service


@pytest.mark.asyncio
async def test_embed_single_text(embeddings_service):
    """Test single text embedding."""
    result = await embeddings_service.embed("Hello world")

    assert len(result) == 1536
    embeddings_service.client.embeddings.create.assert_called_once()


@pytest.mark.asyncio
async def test_embed_batch(embeddings_service):
    """Test batch embedding."""
    # Mock multiple embeddings in response
    items = [MagicMock(embedding=[0.1] * 1536) for _ in range(3)]
    response = MagicMock()
    response.data = items
    embeddings_service.client.embeddings.create = AsyncMock(return_value=response)

    texts = ["text 1", "text 2", "text 3"]
    result = await embeddings_service.embed_batch(texts)

    assert len(result) == 3
    assert all(len(e) == 1536 for e in result)


@pytest.mark.asyncio
async def test_embed_batch_large(embeddings_service):
    """Test that large batches are split correctly."""
    num_texts = 250

    call_count = 0

    async def mock_create(**kwargs):
        nonlocal call_count
        call_count += 1
        batch = kwargs["input"]
        items = [MagicMock(embedding=[0.1] * 1536) for _ in batch]
        return MagicMock(data=items)

    embeddings_service.client.embeddings.create = mock_create

    texts = [f"text {i}" for i in range(num_texts)]
    result = await embeddings_service.embed_batch(texts)

    assert len(result) == num_texts
    assert call_count == 3  # 100 + 100 + 50
