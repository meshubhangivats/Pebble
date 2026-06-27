"""Weather cog — current conditions and forecasts via OpenWeatherMap."""

import logging

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.formatters import make_embed

logger = logging.getLogger(__name__)

OWM_CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
OWM_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


class WeatherCog(commands.Cog):
    """Weather information commands."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.api_key = bot.config.openweather_api_key

    @app_commands.command(name="weather", description="Get current weather for a location")
    @app_commands.describe(location="City name (e.g., 'San Francisco' or 'London, UK')")
    async def weather(self, interaction: discord.Interaction, location: str):
        """Get current weather conditions."""
        await interaction.response.defer()

        if not self.api_key:
            await interaction.followup.send("Weather API not configured.", ephemeral=True)
            return

        params = {"q": location, "appid": self.api_key, "units": "metric"}

        async with aiohttp.ClientSession() as session:
            async with session.get(OWM_CURRENT_URL, params=params) as resp:
                if resp.status == 404:
                    await interaction.followup.send(f"Location '{location}' not found.", ephemeral=True)
                    return
                resp.raise_for_status()
                data = await resp.json()

        weather = data["weather"][0]
        main = data["main"]
        wind = data["wind"]

        temp_f = main["temp"] * 9 / 5 + 32

        embed = make_embed(
            title=f"Weather in {data['name']}, {data.get('sys', {}).get('country', '')}",
            description=f"**{weather['description'].title()}**",
            color=discord.Color.orange(),
            fields=[
                ("Temperature", f"{main['temp']:.1f}°C / {temp_f:.1f}°F", True),
                ("Feels Like", f"{main['feels_like']:.1f}°C", True),
                ("Humidity", f"{main['humidity']}%", True),
                ("Wind", f"{wind['speed']} m/s", True),
                ("Pressure", f"{main['pressure']} hPa", True),
                ("Visibility", f"{data.get('visibility', 0) / 1000:.1f} km", True),
            ],
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="forecast", description="Get 5-day weather forecast")
    @app_commands.describe(location="City name (e.g., 'San Francisco' or 'London, UK')")
    async def forecast(self, interaction: discord.Interaction, location: str):
        """Get a 5-day weather forecast (3-hour intervals summarized daily)."""
        await interaction.response.defer()

        if not self.api_key:
            await interaction.followup.send("Weather API not configured.", ephemeral=True)
            return

        params = {"q": location, "appid": self.api_key, "units": "metric"}

        async with aiohttp.ClientSession() as session:
            async with session.get(OWM_FORECAST_URL, params=params) as resp:
                if resp.status == 404:
                    await interaction.followup.send(f"Location '{location}' not found.", ephemeral=True)
                    return
                resp.raise_for_status()
                data = await resp.json()

        # Group by day and take noon reading
        daily = {}
        for entry in data["list"]:
            date = entry["dt_txt"][:10]
            hour = entry["dt_txt"][11:13]
            if date not in daily or hour == "12":
                daily[date] = entry

        forecast_lines = []
        for date, entry in list(daily.items())[:5]:
            weather = entry["weather"][0]["description"].title()
            temp = entry["main"]["temp"]
            forecast_lines.append(f"**{date}**: {weather}, {temp:.0f}°C")

        embed = make_embed(
            title=f"5-Day Forecast — {data['city']['name']}",
            description="\n".join(forecast_lines),
            color=discord.Color.orange(),
        )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot):
    await bot.add_cog(WeatherCog(bot))
