"""Tests for RAG pipeline."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from bot.services.rag_pipeline import RAGPipeline, RAGResponse
from bot.services.vector_store import Match


@pytest.fixture
def rag_pipeline(config):
    llm = AsyncMock()
    llm.chat = AsyncMock(return_value="Generated answer based on context.")

    embeddings = AsyncMock()
    embeddings.embed = AsyncMock(return_value=[0.1] * 1536)
    embeddings.embed_batch = AsyncMock(return_value=[[0.1] * 1536, [0.2] * 1536])

    vector_store = AsyncMock()
    vector_store.upsert = AsyncMock()
    vector_store.query = AsyncMock(return_value=[
        Match(id="1", score=0.92, text="Context chunk 1", metadata={"source": "doc.pdf"}),
        Match(id="2", score=0.85, text="Context chunk 2", metadata={"source": "doc.pdf"}),
    ])

    pipeline = RAGPipeline(
        llm=llm,
        embeddings=embeddings,
        vector_store=vector_store,
        config=config,
    )
    return pipeline


@pytest.mark.asyncio
async def test_query_retrieves_and_generates(rag_pipeline):
    """Test that query embeds, retrieves, and generates an answer."""
    result = await rag_pipeline.query("What is the process?", namespace="test")

    assert isinstance(result, RAGResponse)
    assert result.answer == "Generated answer based on context."
    assert len(result.sources) == 2
    assert result.sources[0]["source"] == "doc.pdf"

    # Verify the pipeline called each service
    rag_pipeline.embeddings.embed.assert_called_once_with("What is the process?")
    rag_pipeline.vector_store.query.assert_called_once()
    rag_pipeline.llm.chat.assert_called_once()


@pytest.mark.asyncio
async def test_query_with_no_matches(rag_pipeline):
    """Test that query falls back gracefully when no matches found."""
    rag_pipeline.vector_store.query = AsyncMock(return_value=[])

    result = await rag_pipeline.query("Random question", namespace="test")

    assert result.sources == []
    rag_pipeline.llm.chat.assert_called_once()


@pytest.mark.asyncio
async def test_ingest_url(rag_pipeline):
    """Test URL ingestion flow."""
    with patch("bot.services.document_loader.aiohttp.ClientSession") as mock_session:
        mock_resp = AsyncMock()
        mock_resp.read = AsyncMock(return_value=b"Document content here.")
        mock_resp.headers = {"content-type": "text/plain"}
        mock_resp.raise_for_status = MagicMock()
        mock_resp.__aenter__ = AsyncMock(return_value=mock_resp)
        mock_resp.__aexit__ = AsyncMock()

        mock_session_instance = AsyncMock()
        mock_session_instance.get = MagicMock(return_value=mock_resp)
        mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
        mock_session_instance.__aexit__ = AsyncMock()
        mock_session.return_value = mock_session_instance

        num_chunks = await rag_pipeline.ingest_url("https://example.com/doc.txt", "test")

    assert num_chunks >= 1
    rag_pipeline.embeddings.embed_batch.assert_called_once()
    rag_pipeline.vector_store.upsert.assert_called_once()
