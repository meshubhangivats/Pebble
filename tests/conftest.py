"""Shared test fixtures."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from bot.config import Settings


@pytest.fixture
def config():
    """Create a test configuration."""
    with patch.dict("os.environ", {
        "DISCORD_TOKEN": "test-token",
        "OPENAI_API_KEY": "test-openai-key",
        "PINECONE_API_KEY": "test-pinecone-key",
        "PINECONE_INDEX_NAME": "test-index",
    }):
        return Settings()


@pytest.fixture
def mock_openai_client():
    """Mock OpenAI async client."""
    client = AsyncMock()

    # Mock chat completion
    completion = MagicMock()
    completion.choices = [MagicMock()]
    completion.choices[0].message.content = "Test response"
    client.chat.completions.create = AsyncMock(return_value=completion)

    # Mock embeddings
    embedding_response = MagicMock()
    embedding_item = MagicMock()
    embedding_item.embedding = [0.1] * 1536
    embedding_response.data = [embedding_item]
    client.embeddings.create = AsyncMock(return_value=embedding_response)

    return client


@pytest.fixture
def mock_pinecone_index():
    """Mock Pinecone index."""
    index = MagicMock()
    index.upsert = MagicMock()
    index.query = MagicMock(return_value=MagicMock(matches=[]))
    index.delete = MagicMock()
    return index
