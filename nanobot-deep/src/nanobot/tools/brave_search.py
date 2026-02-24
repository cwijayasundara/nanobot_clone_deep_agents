"""Brave Search API tool."""

from __future__ import annotations

import json

import httpx
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

BRAVE_SEARCH_URL = "https://api.search.brave.com/res/v1/web/search"


class BraveSearchInput(BaseModel):
    """Input for Brave Search."""

    query: str = Field(description="The search query")
    count: int = Field(default=5, description="Number of results to return (1-20)")


async def _brave_search(query: str, count: int = 5, *, api_key: str) -> str:
    """Execute a Brave Search query and return formatted results."""
    headers = {
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "X-Subscription-Token": api_key,
    }
    params = {"q": query, "count": min(count, 20)}

    async with httpx.AsyncClient() as client:
        response = await client.get(
            BRAVE_SEARCH_URL, headers=headers, params=params, timeout=15.0
        )
        response.raise_for_status()
        data = response.json()

    results = []
    for item in data.get("web", {}).get("results", []):
        results.append(
            {
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "description": item.get("description", ""),
            }
        )

    if not results:
        return "No results found."

    return json.dumps(results, indent=2)


def create_brave_search_tool(api_key: str) -> StructuredTool:
    """Create a Brave Search tool with the given API key."""

    async def search(query: str, count: int = 5) -> str:
        return await _brave_search(query, count, api_key=api_key)

    return StructuredTool.from_function(
        coroutine=search,
        name="brave_search",
        description="Search the web using Brave Search. Returns a list of results with title, URL, and description.",
        args_schema=BraveSearchInput,
    )
