"""Tests for vision cog."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from bot.cogs.vision import VisionCog


@pytest.fixture
def vision_cog():
    bot = MagicMock()
    bot.services = MagicMock()
    bot.services.llm = AsyncMock()
    bot.services.llm.chat_with_vision = AsyncMock(return_value="I see a cat in the image.")
    return VisionCog(bot)


@pytest.mark.asyncio
async def test_analyze_image(vision_cog):
    """Test /analyze with an image attachment."""
    interaction = AsyncMock()
    interaction.response = AsyncMock()
    interaction.followup = AsyncMock()

    attachment = AsyncMock()
    attachment.content_type = "image/png"
    attachment.filename = "cat.png"
    attachment.size = 1024
    attachment.url = "https://cdn.discord.com/cat.png"
    attachment.read = AsyncMock(return_value=b"\x89PNG fake image data")

    await vision_cog.analyze.callback(vision_cog, interaction, attachment)

    interaction.followup.send.assert_called_once()
    vision_cog.bot.services.llm.chat_with_vision.assert_called_once()


@pytest.mark.asyncio
async def test_analyze_rejects_non_image(vision_cog):
    """Test /analyze rejects non-image files."""
    interaction = AsyncMock()
    interaction.response = AsyncMock()
    interaction.followup = AsyncMock()

    attachment = AsyncMock()
    attachment.content_type = "application/pdf"

    await vision_cog.analyze.callback(vision_cog, interaction, attachment)

    call_kwargs = interaction.followup.send.call_args.kwargs
    assert call_kwargs.get("ephemeral") is True


@pytest.mark.asyncio
async def test_analyze_url(vision_cog):
    """Test /analyze-url with an image URL."""
    interaction = AsyncMock()
    interaction.response = AsyncMock()
    interaction.followup = AsyncMock()

    await vision_cog.analyze_url.callback(
        vision_cog, interaction, "https://example.com/img.png"
    )

    interaction.followup.send.assert_called_once()
    vision_cog.bot.services.llm.chat_with_vision.assert_called_once()
