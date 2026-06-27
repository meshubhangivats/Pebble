"""GitHub cog — repository, issues, and PR integration."""

import logging

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.formatters import make_embed, truncate

logger = logging.getLogger(__name__)

GITHUB_API = "https://api.github.com"


class GitHubCog(commands.Cog):
    """GitHub integration commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.token = bot.config.github_token

    def _headers(self) -> dict:
        headers = {"Accept": "application/vnd.github.v3+json"}
        if self.token:
            headers["Authorization"] = f"token {self.token}"
        return headers

    async def _get(self, path: str) -> dict | list:
        """Make an authenticated GET request to GitHub API."""
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{GITHUB_API}{path}", headers=self._headers()) as resp:
                resp.raise_for_status()
                return await resp.json()

    @app_commands.command(name="github-issues", description="List recent issues for a repository")
    @app_commands.describe(
        repo="Repository in owner/name format (e.g., microsoft/vscode)",
        state="Issue state filter",
    )
    @app_commands.choices(state=[
        app_commands.Choice(name="Open", value="open"),
        app_commands.Choice(name="Closed", value="closed"),
        app_commands.Choice(name="All", value="all"),
    ])
    async def issues(
        self,
        interaction: discord.Interaction,
        repo: str,
        state: app_commands.Choice[str] | None = None,
    ):
        """List recent issues for a GitHub repository."""
        await interaction.response.defer()

        state_val = state.value if state else "open"
        data = await self._get(f"/repos/{repo}/issues?state={state_val}&per_page=10")

        if not data:
            await interaction.followup.send(f"No {state_val} issues found for `{repo}`.")
            return

        issues_list = []
        for issue in data[:10]:
            if "pull_request" in issue:
                continue
            labels = " ".join(f"`{lbl['name']}`" for lbl in issue.get("labels", [])[:3])
            issues_list.append(
                f"• [#{issue['number']}]({issue['html_url']}) {issue['title']} {labels}"
            )

        embed = make_embed(
            title=f"Issues — {repo}",
            description="\n".join(issues_list) or "No issues found.",
            color=discord.Color.dark_gray(),
            footer=f"State: {state_val} | Showing up to 10 issues",
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="github-pr", description="Get details about a pull request")
    @app_commands.describe(
        repo="Repository in owner/name format",
        number="Pull request number",
    )
    async def pr(self, interaction: discord.Interaction, repo: str, number: int):
        """Get details about a specific pull request."""
        await interaction.response.defer()

        pr_data = await self._get(f"/repos/{repo}/pulls/{number}")

        state_emoji = "🟢" if pr_data["state"] == "open" else "🟣"
        if pr_data.get("merged"):
            state_emoji = "🔵"

        description = truncate(pr_data.get("body") or "No description.", 1000)

        embed = make_embed(
            title=f"{state_emoji} PR #{number}: {pr_data['title']}",
            description=description,
            color=discord.Color.green() if pr_data["state"] == "open" else discord.Color.purple(),
            fields=[
                ("Author", pr_data["user"]["login"], True),
                ("State", pr_data["state"].title(), True),
                ("Changes", f"+{pr_data['additions']} / -{pr_data['deletions']}", True),
                ("Branch", f"`{pr_data['head']['ref']}` → `{pr_data['base']['ref']}`", False),
            ],
            footer=f"Created: {pr_data['created_at'][:10]}",
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="github-repo", description="Get repository information")
    @app_commands.describe(repo="Repository in owner/name format")
    async def repo(self, interaction: discord.Interaction, repo: str):
        """Get basic repository information."""
        await interaction.response.defer()

        data = await self._get(f"/repos/{repo}")

        embed = make_embed(
            title=data["full_name"],
            description=data.get("description") or "No description.",
            color=discord.Color.dark_gray(),
            fields=[
                ("Stars", f"⭐ {data['stargazers_count']:,}", True),
                ("Forks", f"🍴 {data['forks_count']:,}", True),
                ("Language", data.get("language") or "N/A", True),
                ("Open Issues", str(data["open_issues_count"]), True),
                ("Default Branch", f"`{data['default_branch']}`", True),
                ("Visibility", data["visibility"].title(), True),
            ],
            footer=f"Last updated: {data['updated_at'][:10]}",
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(GitHubCog(bot))
