"""Tests for the agent bridge / gateway."""

from __future__ import annotations

import uuid

import pytest

from nanobot.bus.events import InboundMessage
from nanobot.bus.queue import MessageBus
from nanobot.gateway import AgentBridge


class FakeAgent:
    """Minimal fake agent for testing."""

    async def astream(self, input_msg, config=None, stream_mode=None):
        """Yield a simple response."""
        from langchain_core.messages import AIMessage
        yield AIMessage(content="test response"), {}


@pytest.fixture
def bus() -> MessageBus:
    return MessageBus()


@pytest.fixture
def bridge(bus: MessageBus) -> AgentBridge:
    return AgentBridge(FakeAgent(), bus)


def test_get_thread_id_creates_new(bridge: AgentBridge):
    """First call should create a new thread ID."""
    tid = bridge._get_thread_id("telegram:123")
    assert tid is not None
    assert len(tid) > 0


def test_get_thread_id_returns_same(bridge: AgentBridge):
    """Same session_key should return same thread ID."""
    tid1 = bridge._get_thread_id("telegram:123")
    tid2 = bridge._get_thread_id("telegram:123")
    assert tid1 == tid2


def test_different_sessions_different_threads(bridge: AgentBridge):
    """Different session keys should get different thread IDs."""
    tid1 = bridge._get_thread_id("telegram:123")
    tid2 = bridge._get_thread_id("telegram:456")
    assert tid1 != tid2


def test_reset_thread(bridge: AgentBridge):
    """Resetting should change the thread ID."""
    tid1 = bridge._get_thread_id("telegram:123")
    tid2 = bridge._reset_thread("telegram:123")
    assert tid1 != tid2
    assert bridge._get_thread_id("telegram:123") == tid2
