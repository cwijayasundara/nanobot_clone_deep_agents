"""Tests for Brave Search tool."""

from __future__ import annotations

from nanobot.tools.brave_search import BraveSearchInput, create_brave_search_tool


def test_brave_search_tool_schema():
    """Tool should have correct name and input schema."""
    tool = create_brave_search_tool("fake-key")
    assert tool.name == "brave_search"
    assert "query" in tool.args_schema.model_fields
    assert "count" in tool.args_schema.model_fields


def test_brave_search_input_defaults():
    """Input schema should have sensible defaults."""
    inp = BraveSearchInput(query="test")
    assert inp.count == 5
