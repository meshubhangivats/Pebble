"""Google Docs cog — read and summarize documents."""

import logging
import re

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.formatters import make_embed, truncate

logger = logging.getLogger(__name__)

DOCS_EXPORT_URL = "https://docs.google.com/document/d/{doc_id}/export?format=txt"


def extract_doc_id(url_or_id: str) -> str:
    """Extract Google Doc ID from URL or return raw ID."""
    match = re.search(r"/document/d/([a-zA-Z0-9_-]+)", url_or_id)
    if match:
        return match.group(1)
    return url_or_id


class GDocsCog(commands.Cog):
    """Google Docs integration commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    async def _fetch_doc_text(self, doc_id: str) -> str:
        """Fetch document text via public export URL."""
        url = DOCS_EXPORT_URL.format(doc_id=doc_id)
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                if resp.status == 404:
                    raise ValueError("Document not found. Ensure it's shared publicly or with 'Anyone with the link'.")
                resp.raise_for_status()
                return await resp.text()

    @app_commands.command(name="gdocs-read", description="Read a Google Doc's content")
    @app_commands.describe(url="Google Docs URL or document ID")
    async def read(self, interaction: discord.Interaction, url: str):
        """Read and display a Google Doc's content."""
        await interaction.response.defer()

        doc_id = extract_doc_id(url)

        try:
            content = await self._fetch_doc_text(doc_id)
        except ValueError as e:
            await interaction.followup.send(str(e), ephemeral=True)
            return

        embed = make_embed(
            title="Google Doc Content",
            description=truncate(content, 4000),
            color=discord.Color.blue(),
            footer=f"Document ID: {doc_id} | {len(content)} chars",
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="gdocs-summarize", description="Summarize a Google Doc with AI")
    @app_commands.describe(url="Google Docs URL or document ID")
    async def summarize(self, interaction: discord.Interaction, url: str):
        """Fetch a Google Doc and generate an AI summary."""
        await interaction.response.defer()

        doc_id = extract_doc_id(url)

        try:
            content = await self._fetch_doc_text(doc_id)
        except ValueError as e:
            await interaction.followup.send(str(e), ephemeral=True)
            return

        # Use LLM to summarize
        messages = [
            {"role": "system", "content": "Summarize the following document concisely. Highlight key points, decisions, and action items."},
            {"role": "user", "content": truncate(content, 12000)},
        ]
        summary = await self.bot.services.llm.chat(messages)

        embed = make_embed(
            title="Document Summary",
            description=summary,
            color=discord.Color.blue(),
            fields=[
                ("Original Length", f"{len(content):,} chars", True),
                ("Document ID", f"`{doc_id[:12]}...`", True),
            ],
            footer="Summarized with GPT-4o",
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(GDocsCog(bot))
