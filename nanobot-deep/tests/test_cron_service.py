"""Tests for CronService."""

from __future__ import annotations

from pathlib import Path

import pytest

from nanobot.services.cron import CronService


@pytest.fixture
def cron_service(tmp_path: Path) -> CronService:
    return CronService(jobs_path=tmp_path / "jobs.json")


@pytest.mark.asyncio
async def test_add_and_list_job(cron_service: CronService):
    """Adding a job should make it appear in the list."""
    await cron_service.add_job(
        name="test-job",
        schedule="0 9 * * *",
        prompt="Good morning!",
    )
    jobs = await cron_service.list_jobs()
    assert len(jobs) == 1
    assert jobs[0]["name"] == "test-job"
    assert jobs[0]["schedule"] == "0 9 * * *"


@pytest.mark.asyncio
async def test_remove_job(cron_service: CronService):
    """Removing a job should work."""
    await cron_service.add_job(name="to-remove", schedule="*/5 * * * *", prompt="ping")
    removed = await cron_service.remove_job("to-remove")
    assert removed is True

    jobs = await cron_service.list_jobs()
    assert len(jobs) == 0


@pytest.mark.asyncio
async def test_remove_nonexistent(cron_service: CronService):
    """Removing a job that doesn't exist returns False."""
    removed = await cron_service.remove_job("nope")
    assert removed is False


@pytest.mark.asyncio
async def test_invalid_cron_expression(cron_service: CronService):
    """Invalid cron expression should raise ValueError."""
    with pytest.raises(ValueError, match="Invalid cron expression"):
        await cron_service.add_job(
            name="bad", schedule="not-a-cron", prompt="bad"
        )


@pytest.mark.asyncio
async def test_persistence(tmp_path: Path):
    """Jobs should persist across CronService instances."""
    path = tmp_path / "jobs.json"

    svc1 = CronService(jobs_path=path)
    await svc1.add_job(name="persistent", schedule="0 0 * * *", prompt="midnight")

    svc2 = CronService(jobs_path=path)
    jobs = await svc2.list_jobs()
    assert len(jobs) == 1
    assert jobs[0]["name"] == "persistent"
