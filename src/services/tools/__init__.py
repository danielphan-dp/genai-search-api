"""Tools module for the QA agent.

This module provides a centralized registry of all available tools
organized into submodules:
- core: Member data lookup and search tools
- analytics: Data analysis and visualization tools
- external: Third-party API integration tools
"""

from src.services.tools.analytics import (
    analyze_member_activity,
    analyze_trends,
    categorize_requests,
    compare_members,
    extract_entities,
    filter_messages_by_date,
    get_system_statistics,
    sentiment_analysis,
)
from src.services.tools.core import (
    get_member_messages,
    get_recent_messages,
    list_members,
    search_messages,
)
from src.services.tools.external import get_movies

# All available tools for the agent
AGENT_TOOLS = [
    # Core tools
    search_messages,
    list_members,
    get_member_messages,
    get_recent_messages,
    # Analytics tools
    analyze_member_activity,
    extract_entities,
    analyze_trends,
    sentiment_analysis,
    compare_members,
    categorize_requests,
    filter_messages_by_date,
    get_system_statistics,
    # External tools
    get_movies,
]


def get_all_tools() -> list:
    """Return all available tools for the agent.

    Returns:
        List of tool functions decorated with @tool.
    """
    return AGENT_TOOLS.copy()


__all__ = [
    # Core
    "search_messages",
    "list_members",
    "get_member_messages",
    "get_recent_messages",
    # Analytics
    "analyze_member_activity",
    "extract_entities",
    "analyze_trends",
    "sentiment_analysis",
    "compare_members",
    "categorize_requests",
    "filter_messages_by_date",
    "get_system_statistics",
    # External
    "get_movies",
    # Functions
    "get_all_tools",
    "AGENT_TOOLS",
]
