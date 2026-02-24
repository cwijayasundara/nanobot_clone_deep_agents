"""Tests for message bus."""

from __future__ import annotations

import asyncio

import pytest

from nanobot.bus.events import InboundMessage, OutboundMessage
from nanobot.bus.queue import MessageBus


def test_inbound_message_session_key():
    """Session key should be channel:chat_id."""
    msg = InboundMessage(channel="telegram", sender_id="user1", chat_id="12345", content="hi")
    assert msg.session_key == "telegram:12345"


def test_outbound_message_defaults():
    """OutboundMessage should have sensible defaults."""
    msg = OutboundMessage(channel="telegram", chat_id="123", content="hello")
    assert msg.reply_to is None
    assert msg.media == []
    assert msg.metadata == {}


@pytest.mark.asyncio
async def test_bus_inbound_roundtrip():
    """Publish/consume inbound should round-trip."""
    bus = MessageBus()
    msg = InboundMessage(channel="telegram", sender_id="u1", chat_id="c1", content="test")
    await bus.publish_inbound(msg)
    received = await bus.consume_inbound()
    assert received.content == "test"
    assert received.channel == "telegram"


@pytest.mark.asyncio
async def test_bus_outbound_roundtrip():
    """Publish/consume outbound should round-trip."""
    bus = MessageBus()
    msg = OutboundMessage(channel="telegram", chat_id="c1", content="response")
    await bus.publish_outbound(msg)
    received = await bus.consume_outbound()
    assert received.content == "response"


@pytest.mark.asyncio
async def test_bus_fifo_order():
    """Messages should be delivered in FIFO order."""
    bus = MessageBus()
    for i in range(3):
        await bus.publish_inbound(
            InboundMessage(channel="t", sender_id="u", chat_id="c", content=f"msg-{i}")
        )

    for i in range(3):
        msg = await bus.consume_inbound()
        assert msg.content == f"msg-{i}"
