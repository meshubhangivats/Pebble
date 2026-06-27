"""Tests for chat cog."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from bot.cogs.chat import ChatCog


@pytest.fixture
def chat_cog():
    bot = MagicMock()
    bot.services = MagicMock()
    bot.services.llm = AsyncMock()
    bot.services.llm.chat = AsyncMock(return_value="I'm Pebble, hello!")
    bot.services.conversation = MagicMock()
    bot.services.conversation.get_history = MagicMock(return_value=[
        {"role": "user", "content": "Hi"}
    ])
    return ChatCog(bot)


@pytest.mark.asyncio
async def test_ask_sends_response(chat_cog):
    """Test that /ask generates and sends a response."""
    interaction = AsyncMock()
    interaction.channel_id = 123
    interaction.response = AsyncMock()
    interaction.followup = AsyncMock()

    await chat_cog.ask.callback(chat_cog, interaction, "Hi there")

    interaction.response.defer.assert_called_once()
    interaction.followup.send.assert_called_once()
    chat_cog.bot.services.conversation.add_message.assert_called()


@pytest.mark.asyncio
async def test_summarize_returns_embed(chat_cog):
    """Test that /summarize returns an embed."""
    chat_cog.bot.services.llm.chat = AsyncMock(return_value="This is a summary.")

    interaction = AsyncMock()
    interaction.response = AsyncMock()
    interaction.followup = AsyncMock()

    await chat_cog.summarize.callback(chat_cog, interaction, "Long text here...")

    interaction.followup.send.assert_called_once()
    call_kwargs = interaction.followup.send.call_args.kwargs
    assert "embed" in call_kwargs
