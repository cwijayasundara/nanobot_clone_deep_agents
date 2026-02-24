"""Async message bus with inbound/outbound queues."""

from __future__ import annotations

import asyncio

from nanobot.bus.events import InboundMessage, OutboundMessage


class MessageBus:
    """Two-queue async message bus: channels <-> agent."""

    def __init__(self) -> None:
        self._inbound: asyncio.Queue[InboundMessage] = asyncio.Queue()
        self._outbound: asyncio.Queue[OutboundMessage] = asyncio.Queue()

    async def publish_inbound(self, msg: InboundMessage) -> None:
        """Channel publishes a message for the agent."""
        await self._inbound.put(msg)

    async def consume_inbound(self) -> InboundMessage:
        """Agent consumes the next inbound message."""
        return await self._inbound.get()

    async def publish_outbound(self, msg: OutboundMessage) -> None:
        """Agent publishes a response for a channel."""
        await self._outbound.put(msg)

    async def consume_outbound(self) -> OutboundMessage:
        """Channel manager consumes the next outbound message."""
        return await self._outbound.get()
