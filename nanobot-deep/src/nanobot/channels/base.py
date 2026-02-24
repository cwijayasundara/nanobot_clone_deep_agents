"""Abstract base class for chat channels."""

from __future__ import annotations

from abc import ABC, abstractmethod

from nanobot.bus.events import OutboundMessage
from nanobot.bus.queue import MessageBus


class Channel(ABC):
    """Base class for all chat channels (Telegram, Discord, etc.)."""

    def __init__(self, bus: MessageBus) -> None:
        self.bus = bus

    @property
    @abstractmethod
    def name(self) -> str:
        """Channel identifier, e.g. 'telegram'."""

    @abstractmethod
    async def start(self) -> None:
        """Start receiving messages."""

    @abstractmethod
    async def stop(self) -> None:
        """Stop the channel gracefully."""

    @abstractmethod
    async def send(self, msg: OutboundMessage) -> None:
        """Send a message to the channel."""
