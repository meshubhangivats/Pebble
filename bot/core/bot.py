"""PebbleBot — main bot class with service container and cog loading."""

import logging

import discord
from discord.ext import commands

from bot.config import Settings

logger = logging.getLogger(__name__)

COGS = [
    "bot.cogs.admin",
    "bot.cogs.chat",
    "bot.cogs.rag",
    "bot.cogs.vision",
    "bot.cogs.github",
    "bot.cogs.notion",
    "bot.cogs.gdocs",
    "bot.cogs.weather",
    "bot.cogs.news",
]


class ServiceContainer:
    """Holds all initialized service instances."""

    def __init__(self, config: Settings):
        self.config = config
        self.llm = None
        self.embeddings = None
        self.vector_store = None
        self.rag_pipeline = None
        self.conversation = None

    async def initialize(self):
        """Initialize all services asynchronously."""
        from bot.services.conversation import ConversationMemory
        from bot.services.embeddings import EmbeddingsService
        from bot.services.llm import LLMService
        from bot.services.rag_pipeline import RAGPipeline
        from bot.services.vector_store import VectorStoreService

        self.llm = LLMService(self.config)
        self.embeddings = EmbeddingsService(self.config)
        self.vector_store = VectorStoreService(self.config)
        self.conversation = ConversationMemory(self.config)
        self.rag_pipeline = RAGPipeline(
            llm=self.llm,
            embeddings=self.embeddings,
            vector_store=self.vector_store,
            config=self.config,
        )

        await self.vector_store.initialize()
        logger.info("All services initialized")

    async def close(self):
        """Cleanup service resources."""
        if self.vector_store:
            await self.vector_store.close()


class PebbleBot(commands.Bot):
    """Discord bot with integrated AI services."""

    def __init__(self, config: Settings):
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(command_prefix="!", intents=intents)
        self.config = config
        self.services = ServiceContainer(config)

    async def setup_hook(self):
        """Called when bot is starting up — initialize services and load cogs."""
        await self.services.initialize()

        for cog in COGS:
            try:
                await self.load_extension(cog)
                logger.info(f"Loaded cog: {cog}")
            except Exception as e:
                logger.error(f"Failed to load cog {cog}: {e}")

        await self.tree.sync()
        logger.info("Slash commands synced")

    async def on_ready(self):
        """Called when bot is connected and ready."""
        logger.info(f"Pebble is online as {self.user} (ID: {self.user.id})")
        logger.info(f"Connected to {len(self.guilds)} guild(s)")

    async def close(self):
        """Cleanup on shutdown."""
        await self.services.close()
        await super().close()
