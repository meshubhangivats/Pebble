"""Entry point for the Pebble Discord bot."""

import asyncio
import logging
import sys

from bot.config import Settings
from bot.core.bot import PebbleBot


def setup_logging(level: str):
    """Configure logging for the application."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )
    # Reduce noise from discord.py internals
    logging.getLogger("discord").setLevel(logging.WARNING)
    logging.getLogger("discord.http").setLevel(logging.WARNING)


def main():
    """Load config and start the bot."""
    config = Settings()
    setup_logging(config.bot_log_level)

    bot = PebbleBot(config)
    asyncio.run(bot.start(config.discord_token))


if __name__ == "__main__":
    main()
