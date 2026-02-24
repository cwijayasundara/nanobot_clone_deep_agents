"""Cron scheduling service with JSON persistence."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from croniter import croniter

logger = logging.getLogger(__name__)


class CronService:
    """Asyncio-based cron scheduler.

    Jobs are persisted to a JSON file and checked at a configurable interval.
    When a job triggers, the on_trigger callback is invoked with the job's prompt.
    """

    def __init__(
        self,
        jobs_path: str | Path,
        check_interval: int = 60,
        on_trigger: Callable[[str, str], Awaitable[None]] | None = None,
    ) -> None:
        self._jobs_path = Path(jobs_path)
        self._check_interval = check_interval
        self._on_trigger = on_trigger
        self._task: asyncio.Task[None] | None = None
        self._jobs: list[dict[str, Any]] = []
        self._load_jobs()

    def _load_jobs(self) -> None:
        """Load jobs from disk."""
        if self._jobs_path.exists():
            self._jobs = json.loads(self._jobs_path.read_text())
        else:
            self._jobs = []

    def _save_jobs(self) -> None:
        """Persist jobs to disk."""
        self._jobs_path.parent.mkdir(parents=True, exist_ok=True)
        self._jobs_path.write_text(json.dumps(self._jobs, indent=2))

    async def add_job(self, *, name: str, schedule: str, prompt: str) -> None:
        """Add a new cron job."""
        if not croniter.is_valid(schedule):
            raise ValueError(f"Invalid cron expression: {schedule}")

        # Remove existing job with same name
        self._jobs = [j for j in self._jobs if j["name"] != name]

        self._jobs.append(
            {
                "name": name,
                "schedule": schedule,
                "prompt": prompt,
                "last_run": None,
            }
        )
        self._save_jobs()

    async def remove_job(self, name: str) -> bool:
        """Remove a job by name. Returns True if found."""
        before = len(self._jobs)
        self._jobs = [j for j in self._jobs if j["name"] != name]
        if len(self._jobs) < before:
            self._save_jobs()
            return True
        return False

    async def list_jobs(self) -> list[dict[str, Any]]:
        """List all configured jobs."""
        return [
            {
                "name": j["name"],
                "schedule": j["schedule"],
                "prompt": j["prompt"],
                "last_run": j.get("last_run"),
            }
            for j in self._jobs
        ]

    async def _check_and_trigger(self) -> None:
        """Check all jobs and trigger any that are due."""
        now = datetime.now(timezone.utc)

        for job in self._jobs:
            cron = croniter(job["schedule"], now)
            prev_time = cron.get_prev(datetime)

            last_run_str = job.get("last_run")
            if last_run_str:
                last_run = datetime.fromisoformat(last_run_str)
            else:
                last_run = datetime.min.replace(tzinfo=timezone.utc)

            if prev_time > last_run:
                job["last_run"] = now.isoformat()
                self._save_jobs()
                logger.info("Triggering cron job: %s", job["name"])
                if self._on_trigger:
                    try:
                        await self._on_trigger(job["name"], job["prompt"])
                    except Exception:
                        logger.exception("Error in cron trigger for %s", job["name"])

    async def _run_loop(self) -> None:
        """Main scheduler loop."""
        while True:
            try:
                await self._check_and_trigger()
            except Exception:
                logger.exception("Error in cron check loop")
            await asyncio.sleep(self._check_interval)

    def start(self) -> None:
        """Start the cron scheduler as a background task."""
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run_loop())
            logger.info("Cron service started (interval=%ds)", self._check_interval)

    def stop(self) -> None:
        """Stop the cron scheduler."""
        if self._task and not self._task.done():
            self._task.cancel()
            logger.info("Cron service stopped")
