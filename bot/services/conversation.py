"""Conversation memory — sliding window per channel."""

import logging
from collections import defaultdict

from bot.config import Settings

logger = logging.getLogger(__name__)


class ConversationMemory:
    """In-memory sliding window conversation history per channel."""

    def __init__(self, config: Settings):
        self.max_messages = config.conversation_max_messages
        self._history: dict[int, list[dict]] = defaultdict(list)

    def add_message(self, channel_id: int, role: str, content: str):
        """Add a message to channel history."""
        history = self._history[channel_id]
        history.append({"role": role, "content": content})

        # Trim to sliding window
        if len(history) > self.max_messages:
            self._history[channel_id] = history[-self.max_messages :]

    def get_history(self, channel_id: int) -> list[dict]:
        """Get conversation history for a channel."""
        return list(self._history[channel_id])

    def clear(self, channel_id: int):
        """Clear history for a channel."""
        self._history.pop(channel_id, None)

    def get_stats(self) -> dict:
        """Get memory usage stats."""
        return {
            "channels_tracked": len(self._history),
            "total_messages": sum(len(h) for h in self._history.values()),
        }
