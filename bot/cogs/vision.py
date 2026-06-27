"""Vision cog — image analysis using GPT-4o vision."""

import logging

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.formatters import make_embed

logger = logging.getLogger(__name__)


class VisionCog(commands.Cog):
    """Image analysis commands using GPT-4o vision."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="analyze", description="Analyze an image with AI vision")
    @app_commands.describe(
        image="Upload an image to analyze",
        prompt="What to analyze or ask about the image (default: describe the image)",
    )
    async def analyze(
        self,
        interaction: discord.Interaction,
        image: discord.Attachment,
        prompt: str = "Describe this image in detail. Note any text, objects, people, colors, and context.",
    ):
        """Analyze an uploaded image using GPT-4o vision."""
        await interaction.response.defer()

        # Validate it's an image
        if not image.content_type or not image.content_type.startswith("image/"):
            await interaction.followup.send(
                "Please upload an image file (PNG, JPG, GIF, WebP).",
                ephemeral=True,
            )
            return

        # Download image bytes
        image_bytes = await image.read()

        # Analyze with GPT-4o vision
        analysis = await self.bot.services.llm.chat_with_vision(
            prompt=prompt,
            image_bytes_list=[image_bytes],
        )

        embed = make_embed(
            title="Image Analysis",
            description=analysis,
            color=discord.Color.teal(),
            footer=f"Analyzed: {image.filename} ({image.size / 1024:.1f} KB)",
        )
        embed.set_thumbnail(url=image.url)
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="analyze-url", description="Analyze an image from a URL")
    @app_commands.describe(
        url="URL of the image to analyze",
        prompt="What to analyze or ask about the image",
    )
    async def analyze_url(
        self,
        interaction: discord.Interaction,
        url: str,
        prompt: str = "Describe this image in detail. Note any text, objects, people, colors, and context.",
    ):
        """Analyze an image from a URL using GPT-4o vision."""
        await interaction.response.defer()

        analysis = await self.bot.services.llm.chat_with_vision(
            prompt=prompt,
            image_urls=[url],
        )

        embed = make_embed(
            title="Image Analysis",
            description=analysis,
            color=discord.Color.teal(),
            footer=f"Source: {url[:80]}",
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(VisionCog(bot))
