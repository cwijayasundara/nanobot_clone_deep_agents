# Nanobot Deep

A personal AI assistant built on [LangChain Deep Agents](https://github.com/langchain-ai/deep-agents), with persistent memory, skills, MCP tool integration, web fetching, and Telegram gateway support.

## Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                          CLI / Gateway                              │
│  nanobot --message "..."    nanobot (interactive)    nanobot --gateway│
│         ▼                        ▼                        ▼         │
│    One-shot mode           REPL loop (/new)        Telegram polling  │
└────────────┬─────────────────────┬────────────────────────┬─────────┘
             │                     │                        │
             │                     │            ┌───────────▼──────────┐
             │                     │            │   Channel Manager    │
             │                     │            │  ┌────────────────┐  │
             │                     │            │  │ TelegramChannel│  │
             │                     │            │  └───────┬────────┘  │
             │                     │            └──────────┼──────────┘
             │                     │                       │
             │                     │            ┌──────────▼──────────┐
             │                     │            │     MessageBus      │
             │                     │            │  inbound ⇅ outbound │
             │                     │            └──────────┬──────────┘
             │                     │                       │
             │                     │            ┌──────────▼──────────┐
             │                     │            │    AgentBridge      │
             │                     │            │ session → thread_id │
             └─────────────────────┴────────────┴──────────┬──────────┘
                                                           │
                                          ┌────────────────▼────────────────┐
                                          │      Deep Agent (LangGraph)     │
                                          │                                 │
                                          │  ┌──────────┐  ┌────────────┐  │
                                          │  │ Middleware│  │  Subagents │  │
                                          │  │ - Persona │  │ - Researcher│ │
                                          │  │ - Security│  └────────────┘  │
                                          │  └──────────┘                   │
                                          │                                 │
                                          │  ┌──────────────────────────┐   │
                                          │  │         Tools            │   │
                                          │  │ brave_search  web_fetch  │   │
                                          │  │ cron          save_memory│   │
                                          │  │ MCP tools     execute    │   │
                                          │  │ read_file     write_file │   │
                                          │  └──────────────────────────┘   │
                                          │                                 │
                                          │  ┌──────────────────────────┐   │
                                          │  │    Skills (SKILL.md)     │   │
                                          │  │ memory  cron  weather    │   │
                                          │  │ summarize                │   │
                                          │  └──────────────────────────┘   │
                                          │                                 │
                                          │  ┌──────────────────────────┐   │
                                          │  │   Memory (auto-loaded)   │   │
                                          │  │ AGENTS.md  MEMORY.md     │   │
                                          │  └──────────────────────────┘   │
                                          └─────────────────────────────────┘
                                                           │
                                          ┌────────────────▼────────────────┐
                                          │   LocalShellBackend (workspace) │
                                          │                                 │
                                          │  workspace/                     │
                                          │  ├── SOUL.md      (personality) │
                                          │  ├── AGENTS.md    (long-term)   │
                                          │  ├── USER.md      (user info)   │
                                          │  ├── TOOLS.md     (tool guide)  │
                                          │  ├── HEARTBEAT.md (wake tasks)  │
                                          │  ├── memory/                    │
                                          │  │   ├── MEMORY.md (facts)      │
                                          │  │   └── HISTORY.md (log)       │
                                          │  └── skills/                    │
                                          │      ├── memory/SKILL.md        │
                                          │      ├── cron/SKILL.md          │
                                          │      ├── weather/SKILL.md       │
                                          │      └── summarize/SKILL.md     │
                                          └─────────────────────────────────┘
```

### Key Components

| Component | Location | Purpose |
|-----------|----------|---------|
| **Agent Factory** | `src/nanobot/agent/factory.py` | Assembles the Deep Agent with all tools, middleware, skills, and memory |
| **Config** | `src/nanobot/config/schema.py` | Pydantic schema for `~/.nanobot/config.json`, env var overrides |
| **CLI** | `src/nanobot/cli/main.py` | Interactive REPL, one-shot mode, and `--gateway` mode |
| **Tools** | `src/nanobot/tools/` | `brave_search`, `web_fetch`, `cron`, `save_memory`, MCP loader |
| **Middleware** | `src/nanobot/middleware/` | Dynamic persona injection, shell command security blocking |
| **Skills** | `workspace/skills/` | `SKILL.md` files auto-loaded by Deep Agents' SkillsMiddleware |
| **Memory** | `workspace/memory/` | `MEMORY.md` (facts, auto-loaded) + `HISTORY.md` (append-only log) |
| **Message Bus** | `src/nanobot/bus/` | Async inbound/outbound queues between channels and agent |
| **Channels** | `src/nanobot/channels/` | Abstract `Channel` base + `TelegramChannel` (long polling) |
| **Gateway** | `src/nanobot/gateway.py` | `AgentBridge` — routes bus messages to agent with session threading |
| **Services** | `src/nanobot/services/` | Background `CronService` + `HeartbeatService` |

### Data Flow

1. **Interactive/One-shot**: User input -> `_stream_response()` -> `agent.astream()` -> streamed to console
2. **Telegram Gateway**: Telegram update -> `TelegramChannel` -> `MessageBus.inbound` -> `AgentBridge` -> `agent.astream()` -> `MessageBus.outbound` -> `TelegramChannel.send()` -> Telegram API

## Prerequisites

- Python 3.11+
- An LLM provider API key (OpenAI, Anthropic, Google, Groq, or Ollama)

## Installation

```bash
# Clone
git clone <repo-url> nanobot-deep
cd nanobot-deep

# Install in editable mode with dev dependencies
pip install -e ".[dev]"
```

## Configuration

Nanobot reads config from `~/.nanobot/config.json` (auto-created on first run).

### Environment Variables

Copy the example and fill in your keys:

```bash
cp .env.example .env
```

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | OpenAI models (`openai/gpt-4o`, etc.) |
| `ANTHROPIC_API_KEY` | Anthropic models (`anthropic/claude-...`) |
| `GOOGLE_API_KEY` | Google models (`gemini/gemini-...`) |
| `GROQ_API_KEY` | Groq models (`groq/llama-...`) |
| `OLLAMA_API_KEY` | Ollama Cloud (`ollama/qwen3.5:397b`, etc.) |
| `BRAVE_API_KEY` | Brave Search tool |
| `TELEGRAM_BOT_TOKEN` | Telegram bot (for `--gateway` mode) |

### Config File

Edit `~/.nanobot/config.json` to change the model, workspace path, or add MCP servers:

```json
{
  "agent": {
    "model": "openai/gpt-4o",
    "temperature": 0.7,
    "max_tokens": 16384,
    "workspace": "/Users/you/.nanobot/workspace"
  },
  "tools": {
    "mcp_servers": {
      "filesystem": {
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"]
      },
      "remote-api": {
        "url": "http://localhost:8080/mcp",
        "headers": {"Authorization": "Bearer token"},
        "tool_timeout": 60
      }
    }
  },
  "telegram": {
    "enabled": true,
    "token": "",
    "allow_from": ["your_username"],
    "reply_to_message": false
  },
  "cron": {
    "enabled": true
  },
  "heartbeat": {
    "enabled": false,
    "interval_minutes": 30
  }
}
```

## Usage

### Interactive Mode

```bash
nanobot
```

```
Nanobot - Personal AI Assistant
Type your message (Ctrl+D or 'exit' to quit, '/new' for new session)

you> What can you do?
nanobot> I can search the web, fetch web pages, schedule tasks, remember things...

you> /new
New session started.

you> exit
Goodbye!
```

### One-Shot Mode

```bash
nanobot --message "Summarize the latest Python release notes"
```

### Gateway Mode (Telegram)

```bash
# Set your bot token
export TELEGRAM_BOT_TOKEN="your-bot-token"

# Run the gateway
nanobot --gateway
```

Then message your bot on Telegram. Commands:
- `/start` — Welcome message
- `/new` — Reset conversation
- `/help` — Show help
- Any text — Chat with the agent

### Debug Mode

```bash
nanobot --debug
nanobot --debug --message "test"
nanobot --debug --gateway
```

### Custom Config Path

```bash
nanobot --config /path/to/config.json
```

## Project Structure

```
nanobot-deep/
├── pyproject.toml                  # Build config, dependencies, entry point
├── .env.example                    # Environment variable template
│
├── src/nanobot/
│   ├── __init__.py
│   ├── __main__.py                 # python -m nanobot
│   │
│   ├── cli/
│   │   └── main.py                 # CLI: REPL, one-shot, --gateway
│   │
│   ├── agent/
│   │   ├── factory.py              # create_nanobot_agent() — async, returns (agent, mcp_stack)
│   │   ├── prompt.py               # Build system prompt from SOUL.md, AGENTS.md, etc.
│   │   └── subagents.py            # Researcher subagent definition
│   │
│   ├── config/
│   │   ├── schema.py               # Pydantic models, load/save, env overrides
│   │   └── provider.py             # LiteLLM model factory (multi-provider)
│   │
│   ├── tools/
│   │   ├── brave_search.py         # Brave Search API tool
│   │   ├── web_fetch.py            # Fetch + extract web pages (readability + markdown)
│   │   ├── cron_tool.py            # Cron job management tool
│   │   ├── memory_tool.py          # save_memory tool (HISTORY.md + MEMORY.md)
│   │   └── mcp.py                  # MCP server loader (stdio + HTTP, AsyncExitStack)
│   │
│   ├── middleware/
│   │   ├── persona.py              # Dynamic persona injection from workspace files
│   │   └── security.py             # Shell command deny-pattern blocking
│   │
│   ├── services/
│   │   ├── cron.py                 # Background cron scheduler
│   │   └── heartbeat.py            # Periodic wake-up service
│   │
│   ├── bus/
│   │   ├── events.py               # InboundMessage / OutboundMessage dataclasses
│   │   └── queue.py                # MessageBus (async inbound + outbound queues)
│   │
│   ├── channels/
│   │   ├── base.py                 # Abstract Channel base class
│   │   ├── telegram.py             # Telegram long-polling, markdown-to-HTML, chunking
│   │   └── manager.py              # ChannelManager — registers and dispatches channels
│   │
│   └── gateway.py                  # AgentBridge — bus-to-agent adapter with session threading
│
├── workspace/                      # Templates (copied to ~/.nanobot/workspace on first run)
│   ├── SOUL.md                     # Agent personality
│   ├── AGENTS.md                   # Long-term memory (legacy)
│   ├── USER.md                     # User profile
│   ├── TOOLS.md                    # Tool usage guidance
│   ├── HEARTBEAT.md                # Heartbeat trigger content
│   ├── memory/
│   │   ├── MEMORY.md               # Persistent facts (loaded into every conversation)
│   │   └── HISTORY.md              # Chronological interaction log (append-only)
│   └── skills/
│       ├── memory/SKILL.md         # always=true — teaches agent when to save memory
│       ├── cron/SKILL.md           # Cron scheduling guidance
│       ├── weather/SKILL.md        # Weather lookup via curl
│       └── summarize/SKILL.md      # Summarization strategy
│
└── tests/
    ├── conftest.py                 # Shared fixtures (tmp_workspace, config)
    ├── test_agent_creation.py      # System prompt, security middleware
    ├── test_brave_search.py        # Tool schema, input defaults
    ├── test_web_fetch.py           # HTML extraction, markdown conversion, URL validation
    ├── test_mcp.py                 # MCPServerConfig, empty servers, missing package fallback
    ├── test_memory.py              # save_memory append/overwrite, dir creation
    ├── test_skills.py              # SKILL.md existence, frontmatter validation
    ├── test_config.py              # Config defaults, roundtrip, auto-creation
    ├── test_cron_service.py        # Add/remove/list jobs, persistence, validation
    ├── test_bus.py                 # Queue publish/consume, FIFO order, session keys
    ├── test_telegram.py            # Markdown-to-HTML, chunking, access control
    └── test_gateway.py             # Thread ID mapping, session reset
```

## Testing

### Run All Tests

```bash
pytest tests/ -v
```

Expected output (78 tests):

```
tests/test_agent_creation.py     4 passed
tests/test_brave_search.py       2 passed
tests/test_bus.py                5 passed
tests/test_config.py             3 passed
tests/test_cron_service.py       5 passed
tests/test_gateway.py            4 passed
tests/test_mcp.py                6 passed
tests/test_memory.py             6 passed
tests/test_skills.py            18 passed
tests/test_telegram.py          12 passed
tests/test_web_fetch.py         13 passed
─────────────────────────────────────
78 passed
```

### Run Tests by Phase

```bash
# Phase 1: MCP
pytest tests/test_mcp.py -v

# Phase 2: Web Fetch
pytest tests/test_web_fetch.py -v

# Phase 3: Skills
pytest tests/test_skills.py -v

# Phase 4: Memory
pytest tests/test_memory.py -v

# Phase 5: Telegram + Gateway
pytest tests/test_bus.py tests/test_telegram.py tests/test_gateway.py -v
```

### Manual Verification

```bash
# 1. Interactive mode still works
nanobot --message "Hello, what tools do you have?"

# 2. Web fetch
nanobot --message "Fetch and summarize https://example.com"

# 3. Skills loaded (check system prompt mentions skills)
nanobot --debug --message "What skills do you have?"

# 4. Memory persistence
nanobot  # start interactive
you> Remember that I prefer Python over JavaScript
you> /new
you> What programming language do I prefer?
# Agent should recall "Python" from MEMORY.md

# 5. MCP tools (configure a server in ~/.nanobot/config.json first)
nanobot --debug --message "List your available tools"

# 6. Telegram gateway
export TELEGRAM_BOT_TOKEN="your-token"
nanobot --gateway
# Send a message to your bot on Telegram
```

## LLM Providers

Nanobot uses [LiteLLM](https://docs.litellm.ai/) for multi-provider support. Set the model in config:

| Provider | Model Format | Required Env Var |
|----------|-------------|-----------------|
| OpenAI | `openai/gpt-4o` | `OPENAI_API_KEY` |
| Anthropic | `anthropic/claude-sonnet-4-20250514` | `ANTHROPIC_API_KEY` |
| Google | `gemini/gemini-2.5-flash` | `GOOGLE_API_KEY` |
| Groq | `groq/llama-4-scout-17b-16e-instruct` | `GROQ_API_KEY` |
| Ollama Cloud | `ollama/qwen3.5:397b` | `OLLAMA_API_KEY` |
| Ollama Local | `ollama/llama3` | (none, runs locally) |

## License

MIT
