"""Global error handling for slash commands."""

import logging
import traceback

import discord
from discord import app_commands
from discord.ext import commands

logger = logging.getLogger(__name__)


class ErrorHandler(commands.Cog):
    """Global error handler for application commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        bot.tree.on_error = self.on_app_command_error

    async def on_app_command_error(
        self, interaction: discord.Interaction, error: app_commands.AppCommandError
    ):
        """Handle errors from slash commands."""
        if isinstance(error, app_commands.CommandOnCooldown):
            await interaction.response.send_message(
                f"Command on cooldown. Try again in {error.retry_after:.1f}s.",
                ephemeral=True,
            )
        elif isinstance(error, app_commands.MissingPermissions):
            await interaction.response.send_message(
                "You don't have permission to use this command.",
                ephemeral=True,
            )
        elif isinstance(error, app_commands.CommandInvokeError):
            logger.error(f"Command error: {error.original}")
            logger.error(traceback.format_exception(type(error.original), error.original, error.original.__traceback__))

            if interaction.response.is_done():
                await interaction.followup.send(
                    "An error occurred while processing your request. Please try again.",
                    ephemeral=True,
                )
            else:
                await interaction.response.send_message(
                    "An error occurred while processing your request. Please try again.",
                    ephemeral=True,
                )
        else:
            logger.error(f"Unhandled command error: {error}")


async def setup(bot: commands.Bot):
    await bot.add_cog(ErrorHandler(bot))
