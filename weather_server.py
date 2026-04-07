"""
Weather MCP Server
Exposes get_weather and get_forecast as MCP tools.
Uses OpenWeatherMap API.
"""

import os
import json
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Weather Server")

WEATHER_API_KEY = os.getenv("WEATHER_API_KEY", "")
BASE_URL = "https://api.openweathermap.org/data/2.5"


@mcp.tool()
def get_weather(city: str) -> str:
    """
    Get the current weather for a city.
    Use this when the user asks about weather, temperature, conditions,
    humidity, or wind in a specific location.
    Returns temperature in Celsius, weather description, humidity, and wind speed.
    """
    if not WEATHER_API_KEY:
        return "Error: WEATHER_API_KEY not configured."
    try:
        resp = httpx.get(
            f"{BASE_URL}/weather",
            params={"q": city, "appid": WEATHER_API_KEY, "units": "metric"},
            timeout=10,
        )
        resp.raise_for_status()
        d = resp.json()
        return json.dumps({
            "city": d["name"],
            "country": d["sys"]["country"],
            "temperature_c": round(d["main"]["temp"]),
            "feels_like_c": round(d["main"]["feels_like"]),
            "description": d["weather"][0]["description"],
            "humidity_percent": d["main"]["humidity"],
            "wind_kmh": round(d["wind"]["speed"] * 3.6),
            "icon": d["weather"][0]["icon"],
        })
    except Exception as e:
        return f"Error fetching weather for '{city}': {str(e)}"


@mcp.tool()
def get_forecast(city: str, days: int = 3) -> str:
    """
    Get a multi-day weather forecast for a city (1 to 5 days).
    Use this when the user wants to know what the weather will be like
    over the coming days, wants to plan ahead, or asks about the forecast.
    """
    if not WEATHER_API_KEY:
        return "Error: WEATHER_API_KEY not configured."
    days = max(1, min(days, 5))
    try:
        resp = httpx.get(
            f"{BASE_URL}/forecast",
            params={"q": city, "appid": WEATHER_API_KEY, "units": "metric", "cnt": days * 8},
            timeout=10,
        )
        resp.raise_for_status()
        data = resp.json()
        # Pick one reading per day (noon)
        seen_days = {}
        for item in data["list"]:
            date = item["dt_txt"].split(" ")[0]
            hour = item["dt_txt"].split(" ")[1]
            if date not in seen_days and hour == "12:00:00":
                seen_days[date] = {
                    "date": date,
                    "description": item["weather"][0]["description"],
                    "high_c": round(item["main"]["temp_max"]),
                    "low_c": round(item["main"]["temp_min"]),
                }
            if len(seen_days) >= days:
                break
        return json.dumps({"city": city, "forecast": list(seen_days.values())})
    except Exception as e:
        return f"Error fetching forecast for '{city}': {str(e)}"


if __name__ == "__main__":
    mcp.run()
