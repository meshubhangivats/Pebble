"""Tests for vector store service."""

from unittest.mock import MagicMock

import pytest

from bot.services.vector_store import VectorStoreService


@pytest.fixture
def vector_store(config, mock_pinecone_index):
    service = VectorStoreService(config)
    service._index = mock_pinecone_index
    return service


@pytest.mark.asyncio
async def test_upsert_stores_vectors(vector_store):
    """Test that upsert calls Pinecone with correct format."""
    await vector_store.upsert(
        ids=["id1", "id2"],
        embeddings=[[0.1] * 1536, [0.2] * 1536],
        texts=["hello", "world"],
        namespace="test-ns",
    )

    vector_store._index.upsert.assert_called_once()
    call_kwargs = vector_store._index.upsert.call_args.kwargs
    assert call_kwargs["namespace"] == "test-ns"
    assert len(call_kwargs["vectors"]) == 2


@pytest.mark.asyncio
async def test_query_returns_matches(vector_store):
    """Test that query returns properly formatted matches."""
    mock_match = MagicMock()
    mock_match.id = "id1"
    mock_match.score = 0.95
    mock_match.metadata = {"text": "hello world", "source": "test.pdf"}

    vector_store._index.query = MagicMock(
        return_value=MagicMock(matches=[mock_match])
    )

    results = await vector_store.query(
        embedding=[0.1] * 1536,
        namespace="test-ns",
        top_k=5,
    )

    assert len(results) == 1
    assert results[0].id == "id1"
    assert results[0].score == 0.95
    assert results[0].text == "hello world"
    assert results[0].metadata == {"source": "test.pdf"}


@pytest.mark.asyncio
async def test_delete_calls_pinecone(vector_store):
    """Test that delete passes through to Pinecone."""
    await vector_store.delete(ids=["id1", "id2"], namespace="test-ns")

    vector_store._index.delete.assert_called_once_with(ids=["id1", "id2"], namespace="test-ns")
