"""Heartbeat service that periodically wakes the agent."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path

logger = logging.getLogger(__name__)


class HeartbeatService:
    """Periodic heartbeat that reads HEARTBEAT.md and triggers the agent.

    If HEARTBEAT.md has actionable content (non-empty, not just whitespace),
    the on_trigger callback is invoked with the content.
    """

    def __init__(
        self,
        workspace: str | Path,
        interval_minutes: int = 30,
        on_trigger: Callable[[str], Awaitable[None]] | None = None,
    ) -> None:
        self._workspace = Path(workspace)
        self._interval = interval_minutes * 60
        self._on_trigger = on_trigger
        self._task: asyncio.Task[None] | None = None

    def _read_heartbeat(self) -> str | None:
        """Read HEARTBEAT.md content if it exists and is non-empty."""
        heartbeat_path = self._workspace / "HEARTBEAT.md"
        if not heartbeat_path.exists():
            return None
        content = heartbeat_path.read_text().strip()
        return content if content else None

    async def _run_loop(self) -> None:
        """Main heartbeat loop."""
        while True:
            await asyncio.sleep(self._interval)
            try:
                content = self._read_heartbeat()
                if content and self._on_trigger:
                    logger.info("Heartbeat triggered with content from HEARTBEAT.md")
                    await self._on_trigger(content)
            except Exception:
                logger.exception("Error in heartbeat loop")

    def start(self) -> None:
        """Start the heartbeat as a background task."""
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run_loop())
            logger.info(
                "Heartbeat service started (interval=%dm)",
                self._interval // 60,
            )

    def stop(self) -> None:
        """Stop the heartbeat service."""
        if self._task and not self._task.done():
            self._task.cancel()
            logger.info("Heartbeat service stopped")
