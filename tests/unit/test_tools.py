"""Unit tests for the agent tools."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.models.message import Message
from src.services.tools import (
    analyze_member_activity,
    analyze_trends,
    categorize_requests,
    compare_members,
    extract_entities,
    filter_messages_by_date,
    get_member_messages,
    get_recent_messages,
    get_system_statistics,
    list_members,
    search_messages,
    sentiment_analysis,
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
            message="I'm planning a trip to London on March 15.",
        ),
        Message(
            id="msg-2",
            user_id="user-1",
            user_name="Layla Kawaguchi",
            timestamp="2025-03-10T11:00:00+00:00",
            message="I also want to visit Paris next month.",
        ),
        Message(
            id="msg-3",
            user_id="user-2",
            user_name="Vikram Desai",
            timestamp="2025-03-10T11:00:00+00:00",
            message="I just bought my third car, a Tesla Model S.",
        ),
        Message(
            id="msg-4",
            user_id="user-3",
            user_name="Amira Hassan",
            timestamp="2025-03-10T12:00:00+00:00",
            message="My favorite restaurants are Nobu and The French Laundry.",
        ),
    ]


@pytest.fixture
def mock_cache(sample_messages):
    """Create a mock MessageCache."""
    cache = MagicMock()
    cache.get_messages = AsyncMock(return_value=sample_messages)
    return cache


class TestSearchMessages:
    """Tests for search_messages tool."""

    async def test_search_by_user_name(self, mock_cache, sample_messages):
        """Test searching messages by user name."""
        with patch(
            "src.services.tools.core.search.get_message_cache",
            return_value=mock_cache,
        ):
            result = await search_messages.ainvoke({"user_name": "Layla"})

        assert "Layla Kawaguchi" in result
        assert "trip to London" in result
        assert "Paris" in result
        assert "Vikram" not in result

    async def test_search_by_keywords(self, mock_cache, sample_messages):
        """Test searching messages by keywords."""
        with patch(
            "src.services.tools.core.search.get_message_cache",
            return_value=mock_cache,
        ):
            result = await search_messages.ainvoke({"keywords": ["trip"]})

        assert "Layla Kawaguchi" in result
        assert "trip to London" in result
        assert "Vikram" not in result

    async def test_search_by_user_name_and_keywords(
        self, mock_cache, sample_messages
    ):
        """Test searching with both user_name and keywords."""
        with patch(
            "src.services.tools.core.search.get_message_cache",
            return_value=mock_cache,
        ):
            result = await search_messages.ainvoke({
                "user_name": "Layla",
                "keywords": ["London"],
            })

        assert "Layla Kawaguchi" in result
        assert "trip to London" in result
        # Should NOT include Paris message (doesn't match London keyword)
        assert "Paris" not in result

    async def test_search_no_matches(self, mock_cache, sample_messages):
        """Test search with no matching results."""
        with patch(
            "src.services.tools.core.search.get_message_cache",
            return_value=mock_cache,
        ):
            result = await search_messages.ainvoke({
                "user_name": "NonExistent"
            })

        assert "No messages found" in result

    async def test_search_case_insensitive(self, mock_cache, sample_messages):
        """Test that search is case-insensitive."""
        with patch(
            "src.services.tools.core.search.get_message_cache",
            return_value=mock_cache,
        ):
            result = await search_messages.ainvoke({"user_name": "layla"})

        assert "Layla Kawaguchi" in result


class TestListMembers:
    """Tests for list_members tool."""

    async def test_list_members_returns_unique_names(
        self, mock_cache, sample_messages
    ):
        """Test that list_members returns unique sorted names."""
        with patch(
            "src.services.tools.core.members.get_message_cache",
            return_value=mock_cache,
        ):
            result = await list_members.ainvoke({})

        assert "Members (3):" in result
        assert "Amira Hassan" in result
        assert "Layla Kawaguchi" in result
        assert "Vikram Desai" in result

    async def test_list_members_empty_cache(self, mock_cache):
        """Test list_members with empty cache."""
        mock_cache.get_messages = AsyncMock(return_value=[])

        with patch(
            "src.services.tools.core.members.get_message_cache",
            return_value=mock_cache,
        ):
            result = await list_members.ainvoke({})

        assert "Members (0):" in result


class TestGetMemberMessages:
    """Tests for get_member_messages tool."""

    async def test_get_member_messages_exact_match(
        self, mock_cache, sample_messages
    ):
        """Test getting messages for a specific member."""
        with patch(
            "src.services.tools.core.members.get_message_cache",
            return_value=mock_cache,
        ):
            result = await get_member_messages.ainvoke({
                "user_name": "Layla Kawaguchi"
            })

        assert "Layla Kawaguchi" in result
        assert "trip to London" in result
        assert "Paris" in result
        assert "2 message(s)" in result

    async def test_get_member_messages_case_insensitive(
        self, mock_cache, sample_messages
    ):
        """Test that get_member_messages is case-insensitive."""
        with patch(
            "src.services.tools.core.members.get_message_cache",
            return_value=mock_cache,
        ):
            result = await get_member_messages.ainvoke({
                "user_name": "layla kawaguchi"
            })

        assert "2 message(s)" in result

    async def test_get_member_messages_with_limit(
        self, mock_cache, sample_messages
    ):
        """Test get_member_messages with limit parameter."""
        with patch(
            "src.services.tools.core.members.get_message_cache",
            return_value=mock_cache,
        ):
            result = await get_member_messages.ainvoke({
                "user_name": "Layla Kawaguchi",
                "limit": 1,
            })

        assert "2 message(s)" in result  # Total count shown
        assert "and 1 more" in result  # Indicates more messages

    async def test_get_member_messages_not_found(
        self, mock_cache, sample_messages
    ):
        """Test get_member_messages for non-existent member."""
        with patch(
            "src.services.tools.core.members.get_message_cache",
            return_value=mock_cache,
        ):
            result = await get_member_messages.ainvoke({
                "user_name": "NonExistent Person"
            })

        assert "No messages found" in result
        assert "NonExistent Person" in result


# ============================================================================
# ANALYTICS TOOLS TESTS (US8)
# ============================================================================


class TestAnalyzeMemberActivity:
    """Tests for analyze_member_activity tool."""

    async def test_analyze_all_members(self, mock_cache, sample_messages):
        """Test analyzing activity for all members."""
        with patch(
            "src.services.tools.analytics.activity.get_message_cache",
            return_value=mock_cache,
        ):
            result = await analyze_member_activity.ainvoke({})

        assert "Member Activity Statistics" in result
        assert "Layla Kawaguchi" in result
        assert "2 messages" in result  # Layla has 2 messages
        assert "Vikram Desai" in result

    async def test_analyze_single_member(self, mock_cache, sample_messages):
        """Test analyzing activity for a specific member."""
        with patch(
            "src.services.tools.analytics.activity.get_message_cache",
            return_value=mock_cache,
        ):
            result = await analyze_member_activity.ainvoke({"user_name": "Layla"})

        assert "Layla Kawaguchi" in result
        assert "2 messages" in result
        assert "Vikram" not in result

    async def test_analyze_member_not_found(self, mock_cache, sample_messages):
        """Test analyzing activity for non-existent member."""
        with patch(
            "src.services.tools.analytics.activity.get_message_cache",
            return_value=mock_cache,
        ):
            result = await analyze_member_activity.ainvoke({
                "user_name": "NonExistent"
            })

        assert "No member found" in result


class TestExtractEntities:
    """Tests for extract_entities tool."""

    async def test_extract_locations(self, mock_cache, sample_messages):
        """Test extracting locations from messages."""
        with patch(
            "src.services.tools.analytics.entities.get_message_cache",
            return_value=mock_cache,
        ):
            result = await extract_entities.ainvoke({"entity_type": "locations"})

        assert "Locations" in result
        assert "London" in result
        assert "Paris" in result

    async def test_extract_entities_for_member(self, mock_cache, sample_messages):
        """Test extracting entities for a specific member."""
        with patch(
            "src.services.tools.analytics.entities.get_message_cache",
            return_value=mock_cache,
        ):
            result = await extract_entities.ainvoke({
                "entity_type": "locations",
                "user_name": "Layla",
            })

        assert "London" in result
        assert "Paris" in result

    async def test_extract_invalid_entity_type(self, mock_cache, sample_messages):
        """Test with invalid entity type."""
        with patch(
            "src.services.tools.analytics.entities.get_message_cache",
            return_value=mock_cache,
        ):
            result = await extract_entities.ainvoke({"entity_type": "invalid"})

        assert "Unknown entity type" in result
        assert "Valid types" in result


class TestAnalyzeTrends:
    """Tests for analyze_trends tool."""

    async def test_analyze_trend_found(self, mock_cache, sample_messages):
        """Test trend analysis for a topic that exists."""
        with patch(
            "src.services.tools.analytics.trends.get_message_cache",
            return_value=mock_cache,
        ):
            result = await analyze_trends.ainvoke({"topic": "trip"})

        assert "Trend Analysis" in result
        assert "trip" in result.lower()

    async def test_analyze_trend_not_found(self, mock_cache, sample_messages):
        """Test trend analysis for a topic that doesn't exist."""
        with patch(
            "src.services.tools.analytics.trends.get_message_cache",
            return_value=mock_cache,
        ):
            result = await analyze_trends.ainvoke({"topic": "nonexistent"})

        assert "No mentions" in result


class TestSentimentAnalysis:
    """Tests for sentiment_analysis tool."""

    async def test_sentiment_all_members(self, mock_cache, sample_messages):
        """Test sentiment analysis for all members."""
        with patch(
            "src.services.tools.analytics.sentiment.get_message_cache",
            return_value=mock_cache,
        ):
            result = await sentiment_analysis.ainvoke({})

        assert "Sentiment Analysis" in result
        assert "4 messages" in result
        assert "Positive" in result or "Neutral" in result or "Negative" in result

    async def test_sentiment_single_member(self, mock_cache, sample_messages):
        """Test sentiment analysis for a specific member."""
        with patch(
            "src.services.tools.analytics.sentiment.get_message_cache",
            return_value=mock_cache,
        ):
            result = await sentiment_analysis.ainvoke({"user_name": "Layla"})

        assert "Sentiment Analysis" in result
        assert "Layla" in result


class TestCompareMembers:
    """Tests for compare_members tool."""

    async def test_compare_two_members(self, mock_cache, sample_messages):
        """Test comparing two members."""
        with patch(
            "src.services.tools.analytics.compare.get_message_cache",
            return_value=mock_cache,
        ):
            result = await compare_members.ainvoke({
                "member1": "Layla",
                "member2": "Vikram",
            })

        assert "Comparison" in result
        assert "Layla Kawaguchi" in result
        assert "Vikram Desai" in result
        assert "ACTIVITY" in result

    async def test_compare_member_not_found(self, mock_cache, sample_messages):
        """Test comparing with non-existent member."""
        with patch(
            "src.services.tools.analytics.compare.get_message_cache",
            return_value=mock_cache,
        ):
            result = await compare_members.ainvoke({
                "member1": "Layla",
                "member2": "NonExistent",
            })

        assert "No messages found" in result


# ============================================================================
# NEW TOOLS TESTS (US9)
# ============================================================================


class TestGetRecentMessages:
    """Tests for get_recent_messages tool."""

    async def test_get_recent_messages_default(self, mock_cache, sample_messages):
        """Test getting recent messages with default parameters."""
        with patch(
            "src.services.tools.core.recent.get_message_cache",
            return_value=mock_cache,
        ):
            result = await get_recent_messages.ainvoke({})

        assert "Recent Messages" in result
        # All 4 messages should be included
        assert "Layla" in result
        assert "Vikram" in result
        assert "Amira" in result

    async def test_get_recent_messages_with_limit(self, mock_cache, sample_messages):
        """Test get_recent_messages with limit parameter."""
        with patch(
            "src.services.tools.core.recent.get_message_cache",
            return_value=mock_cache,
        ):
            result = await get_recent_messages.ainvoke({"limit": 2})

        assert "Recent Messages" in result
        assert "last 2" in result

    async def test_get_recent_messages_with_user_filter(
        self, mock_cache, sample_messages
    ):
        """Test get_recent_messages filtered by user."""
        with patch(
            "src.services.tools.core.recent.get_message_cache",
            return_value=mock_cache,
        ):
            result = await get_recent_messages.ainvoke({"user_name": "Layla"})

        assert "Layla" in result
        assert "Vikram" not in result


class TestCategorizeRequests:
    """Tests for categorize_requests tool."""

    async def test_categorize_all_messages(self, mock_cache, sample_messages):
        """Test categorizing all messages."""
        with patch(
            "src.services.tools.analytics.categorize.get_message_cache",
            return_value=mock_cache,
        ):
            result = await categorize_requests.ainvoke({})

        assert "Request Categories" in result
        assert "all members" in result
        assert "Total:" in result

    async def test_categorize_for_member(self, mock_cache, sample_messages):
        """Test categorizing messages for a specific member."""
        with patch(
            "src.services.tools.analytics.categorize.get_message_cache",
            return_value=mock_cache,
        ):
            result = await categorize_requests.ainvoke({"user_name": "Layla"})

        assert "Request Categories" in result
        assert "Layla" in result


class TestFilterMessagesByDate:
    """Tests for filter_messages_by_date tool."""

    async def test_filter_by_date_range(self, mock_cache, sample_messages):
        """Test filtering messages by date range."""
        with patch(
            "src.services.tools.analytics.date_filter.get_message_cache",
            return_value=mock_cache,
        ):
            result = await filter_messages_by_date.ainvoke({
                "start_date": "2025-03-01",
                "end_date": "2025-03-31",
            })

        # All test messages are from March 2025
        assert "Messages" in result or "messages" in result


class TestGetSystemStatistics:
    """Tests for get_system_statistics tool."""

    async def test_get_statistics(self, mock_cache, sample_messages):
        """Test getting system statistics."""
        with patch(
            "src.services.tools.analytics.statistics.get_message_cache",
            return_value=mock_cache,
        ):
            result = await get_system_statistics.ainvoke({})

        assert "System Statistics" in result
        assert "Total Messages" in result
        assert "4" in result  # 4 sample messages
        assert "Unique Members" in result
        assert "3" in result  # 3 unique members
