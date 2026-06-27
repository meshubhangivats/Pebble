"""News cog — topic-based news search via NewsAPI."""

import logging

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.formatters import make_embed, truncate

logger = logging.getLogger(__name__)

NEWSAPI_URL = "https://newsapi.org/v2/everything"
NEWSAPI_TOP_URL = "https://newsapi.org/v2/top-headlines"


class NewsCog(commands.Cog):
    """News search and summary commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.api_key = bot.config.news_api_key

    @app_commands.command(name="news", description="Search for news on a topic")
    @app_commands.describe(topic="Topic to search for news about")
    async def news(self, interaction: discord.Interaction, topic: str):
        """Search for recent news articles on a topic."""
        await interaction.response.defer()

        if not self.api_key:
            await interaction.followup.send("News API not configured.", ephemeral=True)
            return

        params = {
            "q": topic,
            "apiKey": self.api_key,
            "sortBy": "relevancy",
            "pageSize": 5,
            "language": "en",
        }

        async with aiohttp.ClientSession() as session:
            async with session.get(NEWSAPI_URL, params=params) as resp:
                resp.raise_for_status()
                data = await resp.json()

        articles = data.get("articles", [])
        if not articles:
            await interaction.followup.send(f"No news found for '{topic}'.")
            return

        news_items = []
        for article in articles[:5]:
            title = article.get("title", "Untitled")
            source = article.get("source", {}).get("name", "Unknown")
            url = article.get("url", "")
            description = truncate(article.get("description") or "", 100)
            news_items.append(f"**[{title}]({url})**\n*{source}* — {description}")

        embed = make_embed(
            title=f"News: {topic}",
            description="\n\n".join(news_items),
            color=discord.Color.red(),
            footer=f"{data.get('totalResults', 0)} total results | Powered by NewsAPI",
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="headlines", description="Get top headlines")
    @app_commands.describe(
        country="Country code (e.g., 'us', 'gb', 'in')",
        category="News category",
    )
    @app_commands.choices(category=[
        app_commands.Choice(name="General", value="general"),
        app_commands.Choice(name="Technology", value="technology"),
        app_commands.Choice(name="Business", value="business"),
        app_commands.Choice(name="Science", value="science"),
    ])
    async def headlines(
        self,
        interaction: discord.Interaction,
        country: str = "us",
        category: app_commands.Choice[str] | None = None,
    ):
        """Get top headlines by country and category."""
        await interaction.response.defer()

        if not self.api_key:
            await interaction.followup.send("News API not configured.", ephemeral=True)
            return

        params = {
            "country": country,
            "apiKey": self.api_key,
            "pageSize": 5,
        }
        if category:
            params["category"] = category.value

        async with aiohttp.ClientSession() as session:
            async with session.get(NEWSAPI_TOP_URL, params=params) as resp:
                resp.raise_for_status()
                data = await resp.json()

        articles = data.get("articles", [])
        if not articles:
            await interaction.followup.send("No headlines found.")
            return

        news_items = []
        for article in articles[:5]:
            title = article.get("title", "Untitled")
            source = article.get("source", {}).get("name", "Unknown")
            url = article.get("url", "")
            news_items.append(f"• **[{title}]({url})**\n  *{source}*")

        cat_name = category.value.title() if category else "General"
        embed = make_embed(
            title=f"Top Headlines — {country.upper()} / {cat_name}",
            description="\n\n".join(news_items),
            color=discord.Color.red(),
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(NewsCog(bot))
