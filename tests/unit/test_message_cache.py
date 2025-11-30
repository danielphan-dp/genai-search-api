"""Unit tests for the MessageCache service."""

import asyncio
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.models.message import Message
from src.services.message_cache import (
    MessageCache,
    get_message_cache,
    reset_message_cache,
)


@pytest.fixture
def sample_messages() -> list[Message]:
    """Create sample messages for testing."""
    return [
        Message(
            id="msg-1",
            user_id="user-1",
            user_name="Layla Kawaguchi",
            timestamp="2025-03-10T10:00:00+00:00",
            message="I'm planning a trip to London.",
        ),
        Message(
            id="msg-2",
            user_id="user-2",
            user_name="Vikram Desai",
            timestamp="2025-03-10T11:00:00+00:00",
            message="I have three cars.",
        ),
    ]


@pytest.fixture
def mock_messages_client(sample_messages):
    """Create a mock MessagesClient."""
    client = MagicMock()
    client.fetch_all_messages = AsyncMock(return_value=sample_messages)
    return client


class TestMessageCache:
    """Tests for MessageCache class."""

    async def test_get_messages_fetches_on_first_call(
        self, mock_messages_client, sample_messages
    ):
        """Test that get_messages fetches from API on first call."""
        cache = MessageCache(
            ttl_seconds=300, messages_client=mock_messages_client
        )

        result = await cache.get_messages()

        assert result == sample_messages
        mock_messages_client.fetch_all_messages.assert_called_once()

    async def test_get_messages_returns_cached_within_ttl(
        self, mock_messages_client, sample_messages
    ):
        """Test that get_messages returns cached data within TTL."""
        cache = MessageCache(
            ttl_seconds=300, messages_client=mock_messages_client
        )

        # First call - should fetch
        await cache.get_messages()

        # Second call - should use cache
        result = await cache.get_messages()

        assert result == sample_messages
        # Should only have called fetch once
        assert mock_messages_client.fetch_all_messages.call_count == 1

    async def test_get_messages_refreshes_after_ttl_expires(
        self, mock_messages_client, sample_messages
    ):
        """Test that cache refreshes after TTL expires."""
        cache = MessageCache(
            ttl_seconds=1, messages_client=mock_messages_client
        )

        # First call
        await cache.get_messages()

        # Wait for TTL to expire
        await asyncio.sleep(1.1)

        # Second call - should fetch again
        await cache.get_messages()

        assert mock_messages_client.fetch_all_messages.call_count == 2

    async def test_invalidate_forces_refresh(
        self, mock_messages_client, sample_messages
    ):
        """Test that invalidate() forces refresh on next access."""
        cache = MessageCache(
            ttl_seconds=300, messages_client=mock_messages_client
        )

        # First call
        await cache.get_messages()

        # Invalidate
        cache.invalidate()

        # Second call - should fetch again due to invalidation
        await cache.get_messages()

        assert mock_messages_client.fetch_all_messages.call_count == 2

    async def test_is_cached_property(
        self, mock_messages_client, sample_messages
    ):
        """Test is_cached property returns correct status."""
        cache = MessageCache(
            ttl_seconds=300, messages_client=mock_messages_client
        )

        # Before first fetch
        assert cache.is_cached is False

        # After fetch
        await cache.get_messages()
        assert cache.is_cached is True

        # After invalidation
        cache.invalidate()
        assert cache.is_cached is False

    async def test_cache_age_seconds_property(
        self, mock_messages_client, sample_messages
    ):
        """Test cache_age_seconds property."""
        cache = MessageCache(
            ttl_seconds=300, messages_client=mock_messages_client
        )

        # Before first fetch
        assert cache.cache_age_seconds is None

        # After fetch
        await cache.get_messages()
        age = cache.cache_age_seconds

        assert age is not None
        assert age >= 0
        assert age < 1  # Should be very small

    async def test_thread_safety_with_concurrent_access(
        self, mock_messages_client, sample_messages
    ):
        """Test thread safety with concurrent get_messages calls."""
        cache = MessageCache(
            ttl_seconds=300, messages_client=mock_messages_client
        )

        # Simulate concurrent access
        tasks = [cache.get_messages() for _ in range(10)]
        results = await asyncio.gather(*tasks)

        # All results should be the same
        for result in results:
            assert result == sample_messages

        # Should only fetch once due to locking
        assert mock_messages_client.fetch_all_messages.call_count == 1


class TestMessageCacheSingleton:
    """Tests for the global singleton pattern."""

    def test_get_message_cache_returns_singleton(self):
        """Test that get_message_cache returns the same instance."""
        reset_message_cache()

        cache1 = get_message_cache()
        cache2 = get_message_cache()

        assert cache1 is cache2

    def test_reset_message_cache_clears_singleton(self):
        """Test that reset_message_cache clears the singleton."""
        cache1 = get_message_cache()
        reset_message_cache()
        cache2 = get_message_cache()

        assert cache1 is not cache2
