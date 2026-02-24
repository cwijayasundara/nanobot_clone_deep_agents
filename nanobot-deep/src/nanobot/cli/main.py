"""CLI entry point with streaming interactive loop."""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import uuid

from dotenv import load_dotenv

from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from prompt_toolkit import PromptSession
from prompt_toolkit.history import InMemoryHistory
from rich.console import Console
from rich.markdown import Markdown

from nanobot.config.schema import NanobotConfig, load_config
from nanobot.agent.factory import create_nanobot_agent
from nanobot.services.cron import CronService
from nanobot.services.heartbeat import HeartbeatService

logger = logging.getLogger(__name__)
console = Console()


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="nanobot",
        description="Nanobot - Personal AI assistant built on Deep Agents",
    )
    parser.add_argument(
        "-m", "--message",
        type=str,
        help="One-shot mode: send a single message and exit",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=None,
        help="Path to config file (default: ~/.nanobot/config.json)",
    )
    parser.add_argument(
        "--gateway",
        action="store_true",
        help="Run in gateway mode (Telegram + other channels)",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging",
    )
    return parser.parse_args()


async def _stream_response(agent, message: str, thread_id: str) -> None:
    """Stream agent response to console."""
    config = {
        "configurable": {"thread_id": thread_id},
    }
    input_msg = {"messages": [HumanMessage(content=message)]}

    full_response = ""
    async for chunk, metadata in agent.astream(input_msg, config=config, stream_mode="messages"):
        if isinstance(chunk, (AIMessage, AIMessageChunk)) and chunk.content:
            text = chunk.content if isinstance(chunk.content, str) else str(chunk.content)
            print(text, end="", flush=True)
            full_response += text

    if full_response:
        print()  # newline after streaming


async def _run_interactive(agent, thread_id: str) -> None:
    """Run the interactive prompt loop."""
    session: PromptSession[str] = PromptSession(history=InMemoryHistory())

    console.print("[bold cyan]Nanobot[/bold cyan] - Personal AI Assistant")
    console.print("Type your message (Ctrl+D or 'exit' to quit, '/new' for new session)\n")

    while True:
        try:
            user_input = await asyncio.get_event_loop().run_in_executor(
                None, lambda: session.prompt("you> ")
            )
        except (EOFError, KeyboardInterrupt):
            console.print("\n[dim]Goodbye![/dim]")
            break

        user_input = user_input.strip()
        if not user_input:
            continue
        if user_input.lower() in ("exit", "quit"):
            console.print("[dim]Goodbye![/dim]")
            break
        if user_input.strip().lower() == "/new":
            thread_id = str(uuid.uuid4())
            console.print("[dim]New session started.[/dim]")
            continue

        console.print("[bold green]nanobot>[/bold green] ", end="")
        try:
            await _stream_response(agent, user_input, thread_id)
        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")


async def _async_main() -> None:
    args = _parse_args()

    # Load .env file (API keys, etc.) before anything else
    load_dotenv()

    # Configure logging
    log_level = logging.DEBUG if args.debug else logging.WARNING
    logging.basicConfig(level=log_level, format="%(name)s - %(message)s")

    # Load config
    config_path = None
    if args.config:
        from pathlib import Path
        config_path = Path(args.config)
    config = load_config(config_path)

    # Create cron service
    cron_service = None
    if config.cron.enabled:
        cron_service = CronService(
            jobs_path=config.cron.jobs_path,
            check_interval=config.cron.check_interval_seconds,
        )

    # Create agent
    agent, mcp_stack = await create_nanobot_agent(config, cron_service=cron_service)

    # Session thread ID
    thread_id = str(uuid.uuid4())

    # Start background services
    if cron_service and config.cron.enabled:
        cron_service.start()

    heartbeat = None
    if config.heartbeat.enabled:
        heartbeat = HeartbeatService(
            workspace=config.agent.workspace,
            interval_minutes=config.heartbeat.interval_minutes,
        )
        heartbeat.start()

    if args.gateway:
        from nanobot.bus.queue import MessageBus
        from nanobot.channels.manager import ChannelManager
        from nanobot.gateway import AgentBridge

        bus = MessageBus()
        bridge = AgentBridge(agent, bus)
        channels = ChannelManager(config, bus)
        console.print("[bold cyan]Nanobot Gateway[/bold cyan] - Running channel services...")
        try:
            await asyncio.gather(bridge.run(), channels.start_all())
        finally:
            await bridge.stop()
            await channels.stop_all()
            if mcp_stack:
                await mcp_stack.aclose()
            if cron_service:
                cron_service.stop()
            if heartbeat:
                heartbeat.stop()
        return

    try:
        if args.message:
            # One-shot mode
            await _stream_response(agent, args.message, thread_id)
        else:
            # Interactive mode
            await _run_interactive(agent, thread_id)
    finally:
        if mcp_stack:
            await mcp_stack.aclose()
        if cron_service:
            cron_service.stop()
        if heartbeat:
            heartbeat.stop()


def main() -> None:
    """Main entry point."""
    asyncio.run(_async_main())


if __name__ == "__main__":
    main()
