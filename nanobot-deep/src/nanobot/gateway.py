"""Agent bridge - connects the message bus to the Deep Agent."""

from __future__ import annotations

import asyncio
import logging
import uuid

from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from langgraph.graph.state import CompiledStateGraph

from nanobot.bus.events import InboundMessage, OutboundMessage
from nanobot.bus.queue import MessageBus

logger = logging.getLogger(__name__)


class AgentBridge:
    """Bridges the MessageBus to a Deep Agent, maintaining per-session threads."""

    def __init__(self, agent: CompiledStateGraph, bus: MessageBus) -> None:
        self._agent = agent
        self._bus = bus
        self._sessions: dict[str, str] = {}  # session_key -> thread_id
        self._running = True

    def _get_thread_id(self, session_key: str) -> str:
        """Get or create a thread ID for a session."""
        if session_key not in self._sessions:
            self._sessions[session_key] = str(uuid.uuid4())
        return self._sessions[session_key]

    def _reset_thread(self, session_key: str) -> str:
        """Reset a session's thread ID (for /new command)."""
        new_id = str(uuid.uuid4())
        self._sessions[session_key] = new_id
        return new_id

    async def run(self) -> None:
        """Main loop: consume inbound messages, call agent, publish responses."""
        logger.info("AgentBridge started")
        while self._running:
            try:
                msg = await self._bus.consume_inbound()
                asyncio.create_task(self._handle_message(msg))
            except asyncio.CancelledError:
                break
            except Exception:
                logger.exception("Error in AgentBridge main loop")

    async def _handle_message(self, msg: InboundMessage) -> None:
        """Process a single inbound message."""
        session_key = msg.session_key

        # Handle /new command
        if msg.content.strip().lower() == "/new":
            self._reset_thread(session_key)
            logger.info("Session reset for %s", session_key)
            return

        thread_id = self._get_thread_id(session_key)
        config = {"configurable": {"thread_id": thread_id}}
        input_msg = {"messages": [HumanMessage(content=msg.content)]}

        try:
            full_response = ""
            async for chunk, metadata in self._agent.astream(
                input_msg, config=config, stream_mode="messages"
            ):
                if isinstance(chunk, (AIMessage, AIMessageChunk)) and chunk.content:
                    text = chunk.content if isinstance(chunk.content, str) else str(chunk.content)
                    full_response += text

            if full_response:
                await self._bus.publish_outbound(OutboundMessage(
                    channel=msg.channel,
                    chat_id=msg.chat_id,
                    content=full_response,
                    reply_to=msg.metadata.get("message_id"),
                ))
        except Exception:
            logger.exception("Error processing message from %s", session_key)
            await self._bus.publish_outbound(OutboundMessage(
                channel=msg.channel,
                chat_id=msg.chat_id,
                content="Sorry, I encountered an error processing your message.",
            ))

    async def stop(self) -> None:
        """Stop the bridge."""
        self._running = False
