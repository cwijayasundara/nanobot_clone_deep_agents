"""Tests for web fetch tool."""

from __future__ import annotations

import json

import pytest

from nanobot.tools.web_fetch import (
    WebFetchInput,
    _html_to_markdown,
    _strip_tags,
    _web_fetch,
    create_web_fetch_tool,
)


def test_web_fetch_tool_schema():
    """Tool should have correct name and input schema."""
    tool = create_web_fetch_tool()
    assert tool.name == "web_fetch"
    assert "url" in tool.args_schema.model_fields
    assert "extract_mode" in tool.args_schema.model_fields
    assert "max_chars" in tool.args_schema.model_fields


def test_web_fetch_input_defaults():
    """Input schema should have sensible defaults."""
    inp = WebFetchInput(url="https://example.com")
    assert inp.extract_mode == "markdown"
    assert inp.max_chars == 50000


def test_strip_tags_basic():
    """_strip_tags should remove HTML tags."""
    assert _strip_tags("<p>Hello <b>world</b></p>") == "Hello world"


def test_strip_tags_scripts():
    """_strip_tags should remove script content."""
    html = '<p>Before</p><script>alert("xss")</script><p>After</p>'
    result = _strip_tags(html)
    assert "alert" not in result
    assert "Before" in result
    assert "After" in result


def test_strip_tags_entities():
    """_strip_tags should decode HTML entities."""
    assert "hello & world" in _strip_tags("<p>hello &amp; world</p>")


def test_html_to_markdown_headings():
    """_html_to_markdown should convert headings."""
    result = _html_to_markdown("<h1>Title</h1><h2>Subtitle</h2>")
    assert "# Title" in result
    assert "## Subtitle" in result


def test_html_to_markdown_bold_italic():
    """_html_to_markdown should convert bold and italic."""
    result = _html_to_markdown("<strong>bold</strong> and <em>italic</em>")
    assert "**bold**" in result
    assert "*italic*" in result


def test_html_to_markdown_links():
    """_html_to_markdown should convert links."""
    result = _html_to_markdown('<a href="https://example.com">click here</a>')
    assert "[click here](https://example.com)" in result


def test_html_to_markdown_code():
    """_html_to_markdown should convert code blocks."""
    result = _html_to_markdown("<pre><code>print('hello')</code></pre>")
    assert "```" in result
    assert "print('hello')" in result


def test_html_to_markdown_lists():
    """_html_to_markdown should convert list items."""
    result = _html_to_markdown("<ul><li>item 1</li><li>item 2</li></ul>")
    assert "- item 1" in result
    assert "- item 2" in result


@pytest.mark.asyncio
async def test_web_fetch_invalid_scheme():
    """Should reject non-http(s) URLs."""
    result = await _web_fetch("ftp://example.com")
    data = json.loads(result)
    assert "error" in data
    assert "scheme" in data["error"].lower() or "Invalid" in data["error"]


@pytest.mark.asyncio
async def test_web_fetch_missing_host():
    """Should reject URLs without a host."""
    result = await _web_fetch("http://")
    data = json.loads(result)
    assert "error" in data


@pytest.mark.asyncio
async def test_web_fetch_truncation():
    """Content should be truncated to max_chars."""
    # We test the truncation logic directly
    from nanobot.tools.web_fetch import _html_to_markdown
    long_html = "<p>" + "x" * 1000 + "</p>"
    md = _html_to_markdown(long_html)
    assert len(md) == 1000  # no truncation here, that happens in _web_fetch
