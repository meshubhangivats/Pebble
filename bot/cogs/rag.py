"""RAG cog — document ingestion and retrieval-augmented Q&A."""

import logging

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.formatters import make_embed, sources_footer

logger = logging.getLogger(__name__)


class RAGCog(commands.Cog):
    """Document retrieval and RAG-powered Q&A commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="ingest", description="Ingest a document for RAG retrieval")
    @app_commands.describe(
        url="URL of the document to ingest (optional if attaching a file)",
    )
    async def ingest(
        self,
        interaction: discord.Interaction,
        url: str | None = None,
    ):
        """Ingest a document (attachment or URL) into the vector store."""
        await interaction.response.defer()

        namespace = str(interaction.guild_id or interaction.user.id)
        pipeline = self.bot.services.rag_pipeline

        # Check for attachment first
        if interaction.data and "resolved" in interaction.data:
            # Handle resolved attachments from message
            pass

        # Try attachment from the message (slash commands don't natively support file uploads,
        # so we check the channel's recent messages)
        if url:
            num_chunks = await pipeline.ingest_url(url, namespace)
            embed = make_embed(
                title="Document Ingested",
                description=f"Successfully processed and stored **{num_chunks}** chunks from:\n{url}",
                color=discord.Color.green(),
            )
            await interaction.followup.send(embed=embed)
        else:
            await interaction.followup.send(
                "Please provide a URL with `/ingest url:<link>` or use `/ingest-file` to upload a file.",
                ephemeral=True,
            )

    @app_commands.command(name="ingest-file", description="Upload and ingest a file for RAG")
    @app_commands.describe(file="The file to ingest")
    async def ingest_file(
        self,
        interaction: discord.Interaction,
        file: discord.Attachment,
    ):
        """Ingest an uploaded file into the vector store."""
        await interaction.response.defer()

        namespace = str(interaction.guild_id or interaction.user.id)
        pipeline = self.bot.services.rag_pipeline

        # Download file content
        data = await file.read()
        num_chunks = await pipeline.ingest_bytes(data, file.filename, namespace)

        embed = make_embed(
            title="File Ingested",
            description=f"Successfully processed **{file.filename}** → **{num_chunks}** chunks stored.",
            color=discord.Color.green(),
            fields=[
                ("File Size", f"{file.size / 1024:.1f} KB", True),
                ("Chunks", str(num_chunks), True),
            ],
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="query", description="Ask a question about ingested documents")
    @app_commands.describe(question="Your question about the documents")
    async def query(self, interaction: discord.Interaction, question: str):
        """Answer a question using RAG over ingested documents."""
        await interaction.response.defer()

        namespace = str(interaction.guild_id or interaction.user.id)
        pipeline = self.bot.services.rag_pipeline

        result = await pipeline.query(question, namespace)

        footer = sources_footer(result.sources)
        embed = make_embed(
            title="RAG Answer",
            description=result.answer,
            color=discord.Color.purple(),
            footer=footer or "No specific sources found — answered from general knowledge.",
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="sources", description="List ingested document sources")
    async def sources(self, interaction: discord.Interaction):
        """Show what documents have been ingested for this server."""
        await interaction.response.defer(ephemeral=True)

        namespace = str(interaction.guild_id or interaction.user.id)

        # Query with a generic embedding to see what's stored
        dummy_embedding = await self.bot.services.embeddings.embed("document source list")
        matches = await self.bot.services.vector_store.query(
            embedding=dummy_embedding,
            namespace=namespace,
            top_k=50,
        )

        # Extract unique sources
        unique_sources = {}
        for match in matches:
            source = match.metadata.get("source", "unknown")
            if source not in unique_sources:
                unique_sources[source] = match.metadata.get("total_chunks", "?")

        if not unique_sources:
            await interaction.followup.send("No documents ingested yet. Use `/ingest` to add some!")
            return

        source_list = "\n".join(
            f"• **{source}** ({chunks} chunks)" for source, chunks in unique_sources.items()
        )

        embed = make_embed(
            title="Ingested Sources",
            description=source_list,
            color=discord.Color.blue(),
            footer=f"{len(unique_sources)} document(s) in this server's knowledge base",
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(RAGCog(bot))
