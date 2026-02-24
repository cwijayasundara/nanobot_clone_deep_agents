"""Channel manager - registers and dispatches across channels."""

from __future__ import annotations

import asyncio
import logging

from nanobot.bus.queue import MessageBus
from nanobot.channels.base import Channel
from nanobot.config.schema import NanobotConfig

logger = logging.getLogger(__name__)


class ChannelManager:
    """Manages all enabled chat channels."""

    def __init__(self, config: NanobotConfig, bus: MessageBus) -> None:
        self._config = config
        self._bus = bus
        self._channels: dict[str, Channel] = {}
        self._dispatch_task: asyncio.Task | None = None
        self._register_channels()

    def _register_channels(self) -> None:
        """Register enabled channels from config."""
        if self._config.telegram.enabled and self._config.telegram.token:
            from nanobot.channels.telegram import TelegramChannel
            channel = TelegramChannel(self._config.telegram, self._bus)
            self._channels[channel.name] = channel
            logger.info("Registered Telegram channel")

    async def start_all(self) -> None:
        """Start all registered channels and the outbound dispatcher."""
        for name, channel in self._channels.items():
            logger.info("Starting channel: %s", name)
            await channel.start()

        # Start outbound dispatch loop
        self._dispatch_task = asyncio.create_task(self._dispatch_outbound())

        # Keep running
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            pass

    async def stop_all(self) -> None:
        """Stop all channels and the dispatcher."""
        if self._dispatch_task:
            self._dispatch_task.cancel()

        for name, channel in self._channels.items():
            logger.info("Stopping channel: %s", name)
            await channel.stop()

    async def _dispatch_outbound(self) -> None:
        """Consume outbound messages and route to the correct channel."""
        while True:
            try:
                msg = await self._bus.consume_outbound()
                channel = self._channels.get(msg.channel)
                if channel:
                    await channel.send(msg)
                else:
                    logger.warning("No channel registered for: %s", msg.channel)
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Error dispatching outbound message")
