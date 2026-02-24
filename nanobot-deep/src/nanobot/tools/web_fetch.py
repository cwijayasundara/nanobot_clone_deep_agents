"""Web page fetcher tool - fetches and extracts content from URLs."""

from __future__ import annotations

import json
import logging
import re
from html import unescape
from urllib.parse import urlparse

import httpx
from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


class WebFetchInput(BaseModel):
    """Input for web fetch tool."""

    url: str = Field(description="URL to fetch (http or https)")
    extract_mode: str = Field(
        default="markdown",
        description="Extraction mode: 'markdown' (default) or 'text'",
    )
    max_chars: int = Field(
        default=50000,
        description="Maximum characters to return (default 50000)",
    )


def _strip_tags(html: str) -> str:
    """Remove HTML tags, returning plain text."""
    text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL)
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL)
    text = re.sub(r"<[^>]+>", "", text)
    text = unescape(text)
    # Collapse whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


def _html_to_markdown(html: str) -> str:
    """Convert HTML to simple markdown (headings, links, bold, italic, code, lists)."""
    # Remove script and style
    text = re.sub(r"<script[^>]*>.*?</script>", "", html, flags=re.DOTALL)
    text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL)

    # Code blocks
    text = re.sub(r"<pre[^>]*><code[^>]*>(.*?)</code></pre>", r"\n```\n\1\n```\n", text, flags=re.DOTALL)
    text = re.sub(r"<pre[^>]*>(.*?)</pre>", r"\n```\n\1\n```\n", text, flags=re.DOTALL)

    # Inline code
    text = re.sub(r"<code[^>]*>(.*?)</code>", r"`\1`", text, flags=re.DOTALL)

    # Headings
    for i in range(1, 7):
        text = re.sub(rf"<h{i}[^>]*>(.*?)</h{i}>", rf"\n{'#' * i} \1\n", text, flags=re.DOTALL)

    # Bold and italic
    text = re.sub(r"<(?:strong|b)[^>]*>(.*?)</(?:strong|b)>", r"**\1**", text, flags=re.DOTALL)
    text = re.sub(r"<(?:em|i)[^>]*>(.*?)</(?:em|i)>", r"*\1*", text, flags=re.DOTALL)

    # Links
    text = re.sub(r'<a[^>]*href="([^"]*)"[^>]*>(.*?)</a>', r"[\2](\1)", text, flags=re.DOTALL)

    # List items
    text = re.sub(r"<li[^>]*>(.*?)</li>", r"\n- \1", text, flags=re.DOTALL)

    # Paragraphs and line breaks
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<p[^>]*>(.*?)</p>", r"\n\1\n", text, flags=re.DOTALL)

    # Remove remaining tags
    text = re.sub(r"<[^>]+>", "", text)
    text = unescape(text)

    # Collapse whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r" {2,}", " ", text)
    return text.strip()


async def _web_fetch(
    url: str,
    extract_mode: str = "markdown",
    max_chars: int = 50000,
) -> str:
    """Fetch a web page and extract its content.

    Args:
        url: URL to fetch.
        extract_mode: 'markdown' or 'text'.
        max_chars: Maximum characters to return.

    Returns:
        JSON string with fetch results.
    """
    # Validate URL
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        return json.dumps({"error": f"Invalid URL scheme: {parsed.scheme!r}. Only http and https are supported."})

    if not parsed.netloc:
        return json.dumps({"error": "Invalid URL: missing host."})

    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            max_redirects=5,
            timeout=30.0,
        ) as client:
            response = await client.get(url, headers={
                "User-Agent": "Mozilla/5.0 (compatible; Nanobot/1.0)",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            })
            response.raise_for_status()
    except httpx.HTTPStatusError as e:
        return json.dumps({"error": f"HTTP {e.response.status_code}: {e.response.reason_phrase}"})
    except httpx.RequestError as e:
        return json.dumps({"error": f"Request failed: {e}"})

    content_type = response.headers.get("content-type", "")
    html = response.text
    final_url = str(response.url)

    # Extract content
    extractor = "regex"
    if "html" in content_type:
        try:
            from readability import Document
            doc = Document(html)
            html = doc.summary()
            extractor = "readability"
        except ImportError:
            logger.debug("readability-lxml not installed, using regex extraction")
        except Exception:
            logger.debug("readability extraction failed, falling back to regex")

    if extract_mode == "text":
        text = _strip_tags(html)
    else:
        text = _html_to_markdown(html)

    truncated = False
    if len(text) > max_chars:
        text = text[:max_chars]
        truncated = True

    return json.dumps({
        "url": url,
        "final_url": final_url,
        "status": response.status_code,
        "extractor": extractor,
        "truncated": truncated,
        "length": len(text),
        "text": text,
    })


def create_web_fetch_tool() -> StructuredTool:
    """Create a web page fetch tool."""
    return StructuredTool.from_function(
        coroutine=_web_fetch,
        name="web_fetch",
        description=(
            "Fetch and extract content from a web page URL. "
            "Returns the page content as markdown or plain text. "
            "Useful for reading articles, documentation, or any web page."
        ),
        args_schema=WebFetchInput,
    )
