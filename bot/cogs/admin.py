"""Admin cog — bot health, status, and management commands."""

import logging
import time

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.formatters import make_embed

logger = logging.getLogger(__name__)


class AdminCog(commands.Cog):
    """Bot administration and utility commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.start_time = time.time()

    @app_commands.command(name="ping", description="Check if Pebble is alive")
    async def ping(self, interaction: discord.Interaction):
        """Health check — responds with latency."""
        latency_ms = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"🏓 Pong! Latency: **{latency_ms}ms**")

    @app_commands.command(name="status", description="Show Pebble's current status")
    async def status(self, interaction: discord.Interaction):
        """Display bot status including uptime and stats."""
        await interaction.response.defer()

        uptime_seconds = int(time.time() - self.start_time)
        hours, remainder = divmod(uptime_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        memory_stats = self.bot.services.conversation.get_stats()

        embed = make_embed(
            title="Pebble Status",
            description="All systems operational.",
            color=discord.Color.green(),
            fields=[
                ("Uptime", f"{hours}h {minutes}m {seconds}s", True),
                ("Latency", f"{round(self.bot.latency * 1000)}ms", True),
                ("Guilds", str(len(self.bot.guilds)), True),
                ("Conversations", str(memory_stats["channels_tracked"]), True),
                ("Messages Tracked", str(memory_stats["total_messages"]), True),
                ("Cogs Loaded", str(len(self.bot.cogs)), True),
            ],
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="clear", description="Clear conversation history for this channel")
    async def clear(self, interaction: discord.Interaction):
        """Clear the bot's conversation memory for the current channel."""
        self.bot.services.conversation.clear(interaction.channel_id)
        await interaction.response.send_message(
            "Conversation history cleared for this channel.", ephemeral=True
        )


async def setup(bot: commands.Bot):
    await bot.add_cog(AdminCog(bot))
