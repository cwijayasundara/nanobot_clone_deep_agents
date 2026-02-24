"""Tests for Telegram channel utilities."""

from __future__ import annotations

import pytest

from nanobot.channels.telegram import chunk_message, markdown_to_telegram_html


class TestMarkdownToTelegramHtml:
    """Test markdown-to-HTML conversion."""

    def test_bold(self):
        assert "<b>bold</b>" in markdown_to_telegram_html("**bold**")

    def test_italic(self):
        assert "<i>italic</i>" in markdown_to_telegram_html("*italic*")

    def test_inline_code(self):
        assert "<code>code</code>" in markdown_to_telegram_html("`code`")

    def test_code_block(self):
        result = markdown_to_telegram_html("```python\nprint('hi')\n```")
        assert "<pre>" in result
        assert "print('hi')" in result

    def test_link(self):
        result = markdown_to_telegram_html("[click](https://example.com)")
        assert '<a href="https://example.com">click</a>' in result

    def test_plain_text_unchanged(self):
        assert markdown_to_telegram_html("hello world") == "hello world"


class TestChunkMessage:
    """Test message chunking."""

    def test_short_message_single_chunk(self):
        chunks = chunk_message("hello", max_length=100)
        assert chunks == ["hello"]

    def test_long_message_splits(self):
        text = "line\n" * 1000
        chunks = chunk_message(text, max_length=100)
        assert len(chunks) > 1
        assert all(len(c) <= 100 for c in chunks)

    def test_respects_max_length(self):
        text = "a" * 500
        chunks = chunk_message(text, max_length=200)
        assert all(len(c) <= 200 for c in chunks)

    def test_prefers_newline_breaks(self):
        text = "first line\nsecond line\nthird line"
        chunks = chunk_message(text, max_length=20)
        # Should break at newlines, not mid-word
        assert chunks[0] in ("first line", "first line\n")


class TestAccessControl:
    """Test Telegram access control."""

    def test_allow_from_empty_allows_all(self):
        from nanobot.config.schema import TelegramConfig
        from nanobot.bus.queue import MessageBus
        from nanobot.channels.telegram import TelegramChannel

        config = TelegramConfig(enabled=True, token="fake")
        channel = TelegramChannel(config, MessageBus())
        assert channel._is_allowed("anyone") is True
        assert channel._is_allowed(None) is True

    def test_allow_from_restricts(self):
        from nanobot.config.schema import TelegramConfig
        from nanobot.bus.queue import MessageBus
        from nanobot.channels.telegram import TelegramChannel

        config = TelegramConfig(enabled=True, token="fake", allow_from=["admin"])
        channel = TelegramChannel(config, MessageBus())
        assert channel._is_allowed("admin") is True
        assert channel._is_allowed("stranger") is False
        assert channel._is_allowed(None) is False
