"""Tests for conversation memory."""

import pytest

from bot.services.conversation import ConversationMemory


@pytest.fixture
def memory(config):
    config.conversation_max_messages = 5
    return ConversationMemory(config)


def test_add_and_get_messages(memory):
    """Test basic add and retrieve."""
    memory.add_message(123, "user", "Hello")
    memory.add_message(123, "assistant", "Hi there!")

    history = memory.get_history(123)
    assert len(history) == 2
    assert history[0] == {"role": "user", "content": "Hello"}
    assert history[1] == {"role": "assistant", "content": "Hi there!"}


def test_sliding_window(memory):
    """Test that history is trimmed to max_messages."""
    for i in range(10):
        memory.add_message(123, "user", f"Message {i}")

    history = memory.get_history(123)
    assert len(history) == 5
    assert history[0]["content"] == "Message 5"


def test_separate_channels(memory):
    """Test that channels have independent histories."""
    memory.add_message(100, "user", "Channel A")
    memory.add_message(200, "user", "Channel B")

    assert len(memory.get_history(100)) == 1
    assert len(memory.get_history(200)) == 1
    assert memory.get_history(100)[0]["content"] == "Channel A"


def test_clear(memory):
    """Test clearing channel history."""
    memory.add_message(123, "user", "Hello")
    memory.clear(123)

    assert memory.get_history(123) == []


def test_get_stats(memory):
    """Test stats reporting."""
    memory.add_message(100, "user", "A")
    memory.add_message(100, "user", "B")
    memory.add_message(200, "user", "C")

    stats = memory.get_stats()
    assert stats["channels_tracked"] == 2
    assert stats["total_messages"] == 3
