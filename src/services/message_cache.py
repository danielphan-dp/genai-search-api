"""TTL-based message cache for agentic architecture.

This module provides a cache layer that stores member messages in memory
with time-based expiration. This avoids repeated fetches from the external
API within the TTL window, significantly reducing latency for the agent tools.
"""

import asyncio
from datetime import datetime, timedelta

from src.config import get_settings
from src.models.message import Message
from src.services.messages_client import MessagesClient


class MessageCache:
    """TTL-based cache for member messages.

    This cache stores all messages from the external API and refreshes
    them when the TTL expires. It is thread-safe using asyncio.Lock.

    Attributes:
        ttl_seconds: Time-to-live in seconds before cache expires
    """

    def __init__(
        self,
        ttl_seconds: int | None = None,
        messages_client: MessagesClient | None = None,
    ):
        """Initialize the message cache.

        Args:
            ttl_seconds: Cache TTL in seconds. Defaults to config value.
            messages_client: Optional client for fetching messages.
        """
        settings = get_settings()
        self.ttl_seconds = ttl_seconds or settings.message_cache_ttl
        self._ttl = timedelta(seconds=self.ttl_seconds)
        self._cache: list[Message] = []
        self._last_fetch: datetime | None = None
        self._lock = asyncio.Lock()
        self._client = messages_client or MessagesClient()

    def _is_expired(self) -> bool:
        """Check if the cache has expired.

        Returns:
            True if cache is expired or never fetched, False otherwise.
        """
        if self._last_fetch is None:
            return True
        return datetime.now() - self._last_fetch > self._ttl

    async def get_messages(self) -> list[Message]:
        """Get cached messages, refreshing if TTL expired.

        This method is thread-safe and will only fetch from the external
        API if the cache has expired.

        Returns:
            List of all Message objects from the cache.
        """
        async with self._lock:
            if self._is_expired():
                self._cache = await self._client.fetch_all_messages()
                self._last_fetch = datetime.now()
        return self._cache

    def invalidate(self) -> None:
        """Force cache refresh on next access.

        This sets the last fetch time to None, causing the next
        get_messages() call to refresh from the external API.
        """
        self._last_fetch = None

    @property
    def is_cached(self) -> bool:
        """Check if data is currently cached and valid.

        Returns:
            True if cache contains valid data, False otherwise.
        """
        return self._last_fetch is not None and not self._is_expired()

    @property
    def cache_age_seconds(self) -> float | None:
        """Get the age of the cache in seconds.

        Returns:
            Age in seconds if cached, None if not cached.
        """
        if self._last_fetch is None:
            return None
        return (datetime.now() - self._last_fetch).total_seconds()


# Global singleton instance
_message_cache: MessageCache | None = None


def get_message_cache() -> MessageCache:
    """Get the global message cache singleton.

    Returns:
        The global MessageCache instance.
    """
    global _message_cache
    if _message_cache is None:
        _message_cache = MessageCache()
    return _message_cache


def reset_message_cache() -> None:
    """Reset the global message cache singleton.

    This is primarily useful for testing to ensure a fresh cache.
    """
    global _message_cache
    _message_cache = None
