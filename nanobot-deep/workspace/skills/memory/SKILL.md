---
name: memory
description: "Persistent memory management - save important facts and conversation history"
always: true
---

# Memory Skill

You have access to a persistent memory system. Use it to remember important information across conversations.

## When to Save Memory

- When the user shares personal preferences, facts about themselves, or important context
- When you learn something important about the project or codebase
- After completing significant tasks (save a summary)
- When the user explicitly asks you to remember something

## How to Use

Call the `save_memory` tool with:
- `history_entry`: A timestamped summary of what happened (always required)
  - Format: `[YYYY-MM-DD HH:MM] Brief summary of the interaction or decision`
- `memory_update`: Updated MEMORY.md content (only when adding/changing persistent facts)
  - Keep MEMORY.md concise - it's loaded into every conversation
  - Organize by topic (preferences, project info, key decisions)
  - Remove outdated information when updating

## Memory Files

- `memory/MEMORY.md` — Long-term facts and preferences (always loaded into context)
- `memory/HISTORY.md` — Chronological log of interactions (append-only)
