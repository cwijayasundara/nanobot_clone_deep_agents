---
name: cron
description: "Schedule recurring tasks with cron expressions"
always: false
---

# Cron Scheduling Skill

You can schedule recurring tasks using the `cron` tool.

## Usage

- **Add a job**: `cron(action="add", name="daily-standup", schedule="0 9 * * *", prompt="Give me a morning briefing")`
- **List jobs**: `cron(action="list")`
- **Remove a job**: `cron(action="remove", name="daily-standup")`

## Cron Expression Format

```
┌───────────── minute (0-59)
│ ┌───────────── hour (0-23)
│ │ ┌───────────── day of month (1-31)
│ │ │ ┌───────────── month (1-12)
│ │ │ │ ┌───────────── day of week (0-6, Sun=0)
│ │ │ │ │
* * * * *
```

### Common Patterns
- `0 9 * * *` — Every day at 9:00 AM
- `0 9 * * 1-5` — Weekdays at 9:00 AM
- `*/15 * * * *` — Every 15 minutes
- `0 0 1 * *` — First day of each month at midnight
