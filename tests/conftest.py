"""Pytest fixtures for the Member Data Q&A API tests."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.models.message import Message, PaginatedMessages
from src.services.messages_client import MessagesClient


@pytest.fixture
def sample_messages() -> list[Message]:
    """Create sample messages for testing."""
    return [
        Message(
            id="msg-1",
            user_id="user-1",
            user_name="Layla Kawaguchi",
            timestamp="2025-03-10T10:00:00+00:00",
            message="I'm planning a trip to London on March 15, 2025.",
        ),
        Message(
            id="msg-2",
            user_id="user-2",
            user_name="Vikram Desai",
            timestamp="2025-03-10T11:00:00+00:00",
            message="I just bought my third car, a Tesla Model S.",
        ),
        Message(
            id="msg-3",
            user_id="user-3",
            user_name="Amira Hassan",
            timestamp="2025-03-10T12:00:00+00:00",
            message="My favorite restaurants are Nobu, The French Laundry.",
        ),
    ]


@pytest.fixture
def mock_messages_client(sample_messages) -> MessagesClient:
    """Create a mock MessagesClient."""
    client = MagicMock(spec=MessagesClient)
    client.fetch_all_messages = AsyncMock(return_value=sample_messages)
    client.fetch_messages = AsyncMock(
        return_value=PaginatedMessages(
            total=len(sample_messages), items=sample_messages
        )
    )
    client.check_connectivity = AsyncMock(return_value=True)
    return client


