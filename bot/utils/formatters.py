"""Discord message formatting utilities."""

import discord

DISCORD_MSG_LIMIT = 2000
EMBED_DESC_LIMIT = 4096


def truncate(text: str, limit: int = DISCORD_MSG_LIMIT, suffix: str = "...") -> str:
    """Truncate text to fit Discord message limits."""
    if len(text) <= limit:
        return text
    return text[: limit - len(suffix)] + suffix


def make_embed(
    title: str,
    description: str,
    color: discord.Color = discord.Color.blue(),
    fields: list[tuple[str, str, bool]] | None = None,
    footer: str | None = None,
) -> discord.Embed:
    """Create a Discord embed with common formatting."""
    embed = discord.Embed(
        title=title,
        description=truncate(description, EMBED_DESC_LIMIT),
        color=color,
    )

    if fields:
        for name, value, inline in fields:
            embed.add_field(name=name, value=truncate(value, 1024), inline=inline)

    if footer:
        embed.set_footer(text=footer)

    return embed


def sources_footer(sources: list[dict]) -> str:
    """Format source citations as a footer string."""
    if not sources:
        return ""

    unique_sources = []
    seen = set()
    for s in sources:
        name = s.get("source", "unknown")
        if name not in seen:
            unique_sources.append(name)
            seen.add(name)

    return "Sources: " + ", ".join(unique_sources[:5])
