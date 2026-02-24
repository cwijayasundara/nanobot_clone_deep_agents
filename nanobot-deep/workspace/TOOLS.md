# Tools Guide

## Built-in Tools (from Deep Agents)
- `ls` - List directory contents
- `read_file` - Read file contents
- `write_file` - Create or overwrite files
- `edit_file` - Edit existing files with search/replace
- `glob` - Find files by pattern
- `grep` - Search file contents
- `execute` - Run shell commands
- `write_todos` - Manage a todo list
- `task` - Delegate work to subagents

## Custom Tools
- `brave_search` - Search the web via Brave Search API
- `cron` - Manage scheduled tasks (add/list/remove cron jobs)

## Tool Usage Guidelines
- Always read files before editing them
- Use `execute` for system commands; prefer built-in file tools for file operations
- Use `brave_search` for up-to-date web information
- Use `task` to delegate complex research to the researcher subagent
