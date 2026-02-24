"""Telegram channel using python-telegram-bot with long polling."""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any

from nanobot.bus.events import InboundMessage, OutboundMessage
from nanobot.bus.queue import MessageBus
from nanobot.channels.base import Channel
from nanobot.config.schema import TelegramConfig

logger = logging.getLogger(__name__)

# Telegram message limit
MAX_MESSAGE_LENGTH = 4000


def markdown_to_telegram_html(text: str) -> str:
    """Convert markdown-style text to Telegram-safe HTML.

    Handles: bold, italic, code blocks, inline code, links.
    """
    # Protect code blocks first
    code_blocks: list[str] = []

    def _save_code_block(match: re.Match) -> str:
        code_blocks.append(match.group(1))
        return f"__CODE_BLOCK_{len(code_blocks) - 1}__"

    text = re.sub(r"```(?:\w+)?\n?(.*?)```", _save_code_block, text, flags=re.DOTALL)

    # Inline code
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)

    # Bold: **text**
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text, flags=re.DOTALL)

    # Italic: *text*
    text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text, flags=re.DOTALL)

    # Links: [text](url)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)

    # Restore code blocks
    for i, block in enumerate(code_blocks):
        text = text.replace(f"__CODE_BLOCK_{i}__", f"<pre>{block}</pre>")

    return text


def chunk_message(text: str, max_length: int = MAX_MESSAGE_LENGTH) -> list[str]:
    """Split a long message into chunks, preferring line breaks."""
    if len(text) <= max_length:
        return [text]

    chunks: list[str] = []
    while text:
        if len(text) <= max_length:
            chunks.append(text)
            break

        # Try to break at a newline
        break_at = text.rfind("\n", 0, max_length)
        if break_at == -1:
            # No newline found, break at space
            break_at = text.rfind(" ", 0, max_length)
        if break_at == -1:
            # No space found, hard break
            break_at = max_length

        chunks.append(text[:break_at])
        text = text[break_at:].lstrip("\n")

    return chunks


class TelegramChannel(Channel):
    """Telegram channel using long polling."""

    def __init__(self, config: TelegramConfig, bus: MessageBus) -> None:
        super().__init__(bus)
        self._config = config
        self._app: Any = None
        self._typing_tasks: dict[str, asyncio.Task] = {}

    @property
    def name(self) -> str:
        return "telegram"

    def _is_allowed(self, username: str | None) -> bool:
        """Check if sender is in the allow list."""
        if not self._config.allow_from:
            return True  # No allowlist = allow all
        return username in self._config.allow_from if username else False

    async def start(self) -> None:
        """Start the Telegram bot with long polling."""
        try:
            from telegram import Update
            from telegram.ext import (
                Application,
                CommandHandler,
                MessageHandler,
                filters,
            )
        except ImportError:
            logger.error("python-telegram-bot not installed. Run: pip install 'python-telegram-bot>=22.0'")
            return

        builder = Application.builder().token(self._config.token)
        if self._config.proxy:
            builder = builder.proxy(self._config.proxy).get_updates_proxy(self._config.proxy)

        self._app = builder.build()

        # Register handlers
        self._app.add_handler(CommandHandler("start", self._handle_start))
        self._app.add_handler(CommandHandler("new", self._handle_new))
        self._app.add_handler(CommandHandler("help", self._handle_help))
        self._app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self._handle_message))

        logger.info("Starting Telegram bot with long polling...")
        await self._app.initialize()
        await self._app.start()
        await self._app.updater.start_polling(drop_pending_updates=True)

    async def stop(self) -> None:
        """Stop the Telegram bot."""
        # Cancel typing tasks
        for task in self._typing_tasks.values():
            task.cancel()
        self._typing_tasks.clear()

        if self._app:
            await self._app.updater.stop()
            await self._app.stop()
            await self._app.shutdown()

    async def send(self, msg: OutboundMessage) -> None:
        """Send a message to a Telegram chat."""
        if not self._app:
            return

        html_text = markdown_to_telegram_html(msg.content)
        chunks = chunk_message(html_text)

        for chunk in chunks:
            kwargs: dict[str, Any] = {
                "chat_id": int(msg.chat_id),
                "text": chunk,
                "parse_mode": "HTML",
            }
            if msg.reply_to and self._config.reply_to_message:
                kwargs["reply_to_message_id"] = int(msg.reply_to)

            try:
                await self._app.bot.send_message(**kwargs)
            except Exception:
                # Fallback: send without HTML parsing if it fails
                kwargs.pop("parse_mode", None)
                kwargs["text"] = msg.content if len(chunks) == 1 else chunk
                try:
                    await self._app.bot.send_message(**kwargs)
                except Exception:
                    logger.exception("Failed to send Telegram message to %s", msg.chat_id)

    async def _handle_start(self, update: Any, context: Any) -> None:
        """Handle /start command."""
        if not self._check_access(update):
            return
        await update.message.reply_text(
            "Hello! I'm Nanobot, your personal AI assistant.\n\n"
            "Commands:\n"
            "/new - Start a new conversation\n"
            "/help - Show this help message\n\n"
            "Just type a message to chat!"
        )

    async def _handle_new(self, update: Any, context: Any) -> None:
        """Handle /new command - signals session reset via bus."""
        if not self._check_access(update):
            return
        chat_id = str(update.effective_chat.id)
        await self.bus.publish_inbound(InboundMessage(
            channel="telegram",
            sender_id=str(update.effective_user.id),
            chat_id=chat_id,
            content="/new",
        ))
        await update.message.reply_text("New conversation started!")

    async def _handle_help(self, update: Any, context: Any) -> None:
        """Handle /help command."""
        if not self._check_access(update):
            return
        await update.message.reply_text(
            "Nanobot - Personal AI Assistant\n\n"
            "Commands:\n"
            "/new - Start a new conversation\n"
            "/help - Show this help message\n\n"
            "Just type any message to chat with me!"
        )

    async def _handle_message(self, update: Any, context: Any) -> None:
        """Handle incoming text messages."""
        if not self._check_access(update):
            return

        chat_id = str(update.effective_chat.id)
        message_id = str(update.message.message_id)

        # Start typing indicator
        self._start_typing(chat_id)

        await self.bus.publish_inbound(InboundMessage(
            channel="telegram",
            sender_id=str(update.effective_user.id),
            chat_id=chat_id,
            content=update.message.text,
            metadata={"message_id": message_id},
        ))

    def _check_access(self, update: Any) -> bool:
        """Check if the user has access."""
        username = update.effective_user.username if update.effective_user else None
        if not self._is_allowed(username):
            logger.warning("Access denied for user: %s", username)
            return False
        return True

    def _start_typing(self, chat_id: str) -> None:
        """Start sending typing indicators."""
        if chat_id in self._typing_tasks:
            return  # Already typing

        async def _typing_loop() -> None:
            try:
                while True:
                    await self._app.bot.send_chat_action(
                        chat_id=int(chat_id), action="typing"
                    )
                    await asyncio.sleep(4)
            except asyncio.CancelledError:
                pass
            except Exception:
                logger.debug("Typing indicator error for %s", chat_id)

        self._typing_tasks[chat_id] = asyncio.create_task(_typing_loop())

    def stop_typing(self, chat_id: str) -> None:
        """Stop the typing indicator for a chat."""
        task = self._typing_tasks.pop(chat_id, None)
        if task:
            task.cancel()
