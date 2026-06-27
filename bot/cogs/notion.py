"""Notion cog — search, read, and create pages."""

import logging

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.formatters import make_embed, truncate

logger = logging.getLogger(__name__)

NOTION_API = "https://api.notion.com/v1"
NOTION_VERSION = "2022-06-28"


class NotionCog(commands.Cog):
    """Notion workspace integration commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.token = bot.config.notion_token

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.token}",
            "Notion-Version": NOTION_VERSION,
            "Content-Type": "application/json",
        }

    async def _post(self, path: str, json_data: dict) -> dict:
        """Make an authenticated POST request to Notion API."""
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{NOTION_API}{path}", headers=self._headers(), json=json_data
            ) as resp:
                resp.raise_for_status()
                return await resp.json()

    async def _get(self, path: str) -> dict:
        """Make an authenticated GET request to Notion API."""
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{NOTION_API}{path}", headers=self._headers()) as resp:
                resp.raise_for_status()
                return await resp.json()

    @app_commands.command(name="notion-search", description="Search Notion workspace")
    @app_commands.describe(query="Search query for Notion pages and databases")
    async def search(self, interaction: discord.Interaction, query: str):
        """Search for pages and databases in Notion."""
        await interaction.response.defer()

        if not self.token:
            await interaction.followup.send("Notion integration not configured.", ephemeral=True)
            return

        data = await self._post("/search", {"query": query, "page_size": 10})

        results = data.get("results", [])
        if not results:
            await interaction.followup.send(f"No results found for '{query}'.")
            return

        items = []
        for result in results[:10]:
            obj_type = result["object"]
            if obj_type == "page":
                title_parts = result.get("properties", {}).get("title", {}).get("title", [])
                title = title_parts[0]["plain_text"] if title_parts else "Untitled"
                url = result.get("url", "")
                items.append(f"📄 [{title}]({url})")
            elif obj_type == "database":
                title_parts = result.get("title", [])
                title = title_parts[0]["plain_text"] if title_parts else "Untitled DB"
                url = result.get("url", "")
                items.append(f"🗄️ [{title}]({url})")

        embed = make_embed(
            title=f"Notion Search: {query}",
            description="\n".join(items),
            color=discord.Color.dark_grey(),
            footer=f"{len(results)} result(s) found",
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="notion-page", description="Read a Notion page's content")
    @app_commands.describe(page_id="The Notion page ID (from URL)")
    async def page(self, interaction: discord.Interaction, page_id: str):
        """Read the content blocks of a Notion page."""
        await interaction.response.defer()

        if not self.token:
            await interaction.followup.send("Notion integration not configured.", ephemeral=True)
            return

        # Get page metadata
        page_data = await self._get(f"/pages/{page_id}")

        # Get page blocks (content)
        blocks_data = await self._get(f"/blocks/{page_id}/children?page_size=50")

        # Extract text content from blocks
        content_parts = []
        for block in blocks_data.get("results", []):
            block_type = block["type"]
            rich_texts = block.get(block_type, {}).get("rich_text", [])
            text = "".join(rt["plain_text"] for rt in rich_texts)
            if text:
                content_parts.append(text)

        content = "\n".join(content_parts) or "No text content found."

        # Get title
        props = page_data.get("properties", {})
        title = "Untitled"
        for prop in props.values():
            if prop.get("type") == "title":
                title_parts = prop.get("title", [])
                if title_parts:
                    title = title_parts[0]["plain_text"]
                break

        embed = make_embed(
            title=f"📄 {title}",
            description=truncate(content, 4000),
            color=discord.Color.dark_grey(),
            footer=f"Page ID: {page_id}",
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="notion-create", description="Create a new Notion page")
    @app_commands.describe(
        title="Title of the new page",
        content="Content/body of the page",
        parent_page_id="Parent page ID (creates as a subpage)",
    )
    async def create(
        self,
        interaction: discord.Interaction,
        title: str,
        content: str = "",
        parent_page_id: str | None = None,
    ):
        """Create a new page in Notion."""
        await interaction.response.defer()

        if not self.token:
            await interaction.followup.send("Notion integration not configured.", ephemeral=True)
            return

        # Build page payload
        children = []
        if content:
            children.append({
                "object": "block",
                "type": "paragraph",
                "paragraph": {
                    "rich_text": [{"type": "text", "text": {"content": content}}]
                },
            })

        payload = {
            "parent": {"page_id": parent_page_id} if parent_page_id else {"type": "workspace", "workspace": True},
            "properties": {
                "title": {"title": [{"type": "text", "text": {"content": title}}]}
            },
            "children": children,
        }

        result = await self._post("/pages", payload)

        embed = make_embed(
            title="Page Created",
            description=f"**{title}**\n\n[Open in Notion]({result.get('url', '')})",
            color=discord.Color.green(),
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(NotionCog(bot))
