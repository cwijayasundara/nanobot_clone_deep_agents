"""Cron job management tool for the agent."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Literal

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from nanobot.services.cron import CronService


class CronToolInput(BaseModel):
    """Input for cron job management."""

    action: Literal["add", "list", "remove"] = Field(
        description="Action to perform: add, list, or remove a cron job"
    )
    name: str | None = Field(
        default=None, description="Job name (required for add/remove)"
    )
    schedule: str | None = Field(
        default=None,
        description="Cron expression, e.g. '0 9 * * *' for 9am daily (required for add)",
    )
    prompt: str | None = Field(
        default=None,
        description="Message to send to the agent when the job triggers (required for add)",
    )


def create_cron_tool(cron_service: CronService) -> StructuredTool:
    """Create a cron management tool backed by CronService."""

    async def manage_cron(
        action: str,
        name: str | None = None,
        schedule: str | None = None,
        prompt: str | None = None,
    ) -> str:
        if action == "list":
            jobs = await cron_service.list_jobs()
            if not jobs:
                return "No cron jobs configured."
            return json.dumps(jobs, indent=2)

        if action == "add":
            if not all([name, schedule, prompt]):
                return "Error: 'add' requires name, schedule, and prompt."
            await cron_service.add_job(name=name, schedule=schedule, prompt=prompt)  # type: ignore[arg-type]
            return f"Cron job '{name}' added: {schedule}"

        if action == "remove":
            if not name:
                return "Error: 'remove' requires a job name."
            removed = await cron_service.remove_job(name)
            if removed:
                return f"Cron job '{name}' removed."
            return f"No cron job named '{name}' found."

        return f"Unknown action: {action}"

    return StructuredTool.from_function(
        coroutine=manage_cron,
        name="cron",
        description="Manage scheduled cron jobs. Actions: add (schedule recurring tasks), list (show all jobs), remove (delete a job).",
        args_schema=CronToolInput,
    )
