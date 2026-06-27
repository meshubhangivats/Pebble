"""Tests for RAG cog."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from bot.cogs.rag import RAGCog
from bot.services.rag_pipeline import RAGResponse


@pytest.fixture
def rag_cog():
    bot = MagicMock()
    bot.services = MagicMock()
    bot.services.rag_pipeline = AsyncMock()
    bot.services.rag_pipeline.ingest_url = AsyncMock(return_value=5)
    bot.services.rag_pipeline.ingest_bytes = AsyncMock(return_value=3)
    bot.services.rag_pipeline.query = AsyncMock(
        return_value=RAGResponse(
            answer="The answer is 42.",
            sources=[{"source": "guide.pdf", "score": 0.9, "chunk_index": 0}],
        )
    )
    bot.services.embeddings = AsyncMock()
    bot.services.embeddings.embed = AsyncMock(return_value=[0.1] * 1536)
    bot.services.vector_store = AsyncMock()
    bot.services.vector_store.query = AsyncMock(return_value=[])
    return RAGCog(bot)


@pytest.mark.asyncio
async def test_ingest_url(rag_cog):
    """Test /ingest with a URL."""
    interaction = AsyncMock()
    interaction.guild_id = 999
    interaction.user = MagicMock(id=1)
    interaction.response = AsyncMock()
    interaction.followup = AsyncMock()
    interaction.data = {}

    await rag_cog.ingest.callback(rag_cog, interaction, url="https://example.com/doc.pdf")

    interaction.followup.send.assert_called_once()
    call_kwargs = interaction.followup.send.call_args.kwargs
    assert "embed" in call_kwargs


@pytest.mark.asyncio
async def test_query_returns_answer(rag_cog):
    """Test /query returns RAG answer with sources."""
    interaction = AsyncMock()
    interaction.guild_id = 999
    interaction.user = MagicMock(id=1)
    interaction.response = AsyncMock()
    interaction.followup = AsyncMock()

    await rag_cog.query.callback(rag_cog, interaction, "What is the meaning of life?")

    interaction.followup.send.assert_called_once()
    call_kwargs = interaction.followup.send.call_args.kwargs
    assert "embed" in call_kwargs
