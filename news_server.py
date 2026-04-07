"""
News MCP Server
Exposes get_news as an MCP tool.
Uses NewsAPI.
"""

import os
import json
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("News Server")

NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")


@mcp.tool()
def get_news(topics: str = "world", count: int = 5) -> str:
    """
    Get the latest news headlines for given topics or keywords.
    Use this when the user asks for news, headlines, current events,
    or mentions specific topics they want to read about.
    The 'topics' parameter can be any keyword like 'technology', 'sports',
    'business', 'world', or a combination like 'AI technology'.
    Returns article titles, descriptions, sources, and URLs.
    """
    if not NEWS_API_KEY:
        return "Error: NEWS_API_KEY not configured."
    count = max(1, min(count, 10))
    try:
        resp = httpx.get(
            "https://newsapi.org/v2/everything",
            params={
                "q": topics or "world",
                "sortBy": "publishedAt",
                "pageSize": count,
                "language": "en",
                "apiKey": NEWS_API_KEY,
            },
            timeout=10,
        )
        resp.raise_for_status()
        articles = resp.json().get("articles", [])[:count]
        results = []
        for a in articles:
            results.append({
                "title": a["title"],
                "description": (a.get("description") or "")[:150],
                "source": a["source"]["name"],
                "url": a["url"],
                "published": a["publishedAt"][:10],
            })
        return json.dumps({"topics": topics, "articles": results})
    except Exception as e:
        return f"Error fetching news for '{topics}': {str(e)}"


if __name__ == "__main__":
    mcp.run()
