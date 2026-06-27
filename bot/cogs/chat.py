"""Chat cog — natural language conversation with GPT-4o."""

import logging

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.formatters import make_embed

logger = logging.getLogger(__name__)

SYSTEM_MESSAGE = {
    "role": "system",
    "content": (
        "You are Pebble, a helpful and friendly Discord assistant. "
        "Be concise, informative, and engaging. Use markdown formatting when helpful."
    ),
}


class ChatCog(commands.Cog):
    """Natural language conversation commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="ask", description="Ask Pebble a question")
    @app_commands.describe(question="Your question or message")
    async def ask(self, interaction: discord.Interaction, question: str):
        """General-purpose AI conversation with context memory."""
        await interaction.response.defer()

        services = self.bot.services
        channel_id = interaction.channel_id

        # Add user message to memory
        services.conversation.add_message(channel_id, "user", question)

        # Build messages with history
        history = services.conversation.get_history(channel_id)
        messages = [SYSTEM_MESSAGE] + history

        # Generate response
        response = await services.llm.chat(messages)

        # Store assistant response in memory
        services.conversation.add_message(channel_id, "assistant", response)

        # Send response (handle long messages)
        if len(response) > 2000:
            embed = make_embed(
                title="Pebble's Response",
                description=response,
                color=discord.Color.green(),
            )
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send(response)

    @app_commands.command(name="summarize", description="Summarize provided text")
    @app_commands.describe(text="The text to summarize")
    async def summarize(self, interaction: discord.Interaction, text: str):
        """Summarize a block of text."""
        await interaction.response.defer()

        messages = [
            {"role": "system", "content": "Provide a clear, concise summary of the following text. Highlight key points."},
            {"role": "user", "content": text},
        ]

        summary = await self.bot.services.llm.chat(messages)

        embed = make_embed(
            title="Summary",
            description=summary,
            color=discord.Color.gold(),
            footer=f"Original: {len(text)} chars → Summary: {len(summary)} chars",
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(ChatCog(bot))
