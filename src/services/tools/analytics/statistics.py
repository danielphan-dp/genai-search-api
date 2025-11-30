"""System statistics tool."""

from datetime import datetime

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache
from src.services.tools.analytics.categorize import (
    CATEGORY_KEYWORDS,
    categorize_message,
)


@tool
async def get_system_statistics() -> str:
    """Get aggregate system statistics.

    Use this tool when asked for an overview, summary, or general statistics
    about the system data.

    Returns:
        System overview including total messages, unique members, category
        breakdown, date range of data, and most/least active members.
    """
    cache = get_message_cache()
    messages = await cache.get_messages()

    if not messages:
        return "No messages found in the system."

    total_messages = len(messages)

    # Count unique members and messages per member
    member_counts: dict[str, int] = {}
    for m in messages:
        member_counts[m.user_name] = member_counts.get(m.user_name, 0) + 1

    unique_members = len(member_counts)

    # Find most/least active members
    sorted_members = sorted(member_counts.items(), key=lambda x: x[1], reverse=True)
    most_active = sorted_members[0] if sorted_members else ("N/A", 0)
    least_active = sorted_members[-1] if sorted_members else ("N/A", 0)

    # Parse dates to find date range
    dates = []
    for m in messages:
        try:
            dt = datetime.fromisoformat(m.timestamp.replace("Z", "+00:00"))
            dates.append(dt)
        except (ValueError, AttributeError):
            pass

    if dates:
        earliest = min(dates).strftime("%b %Y")
        latest = max(dates).strftime("%b %Y")
        date_range = f"{earliest} - {latest}"
    else:
        date_range = "Unknown"

    # Categorize all messages
    category_counts: dict[str, int] = {cat: 0 for cat in CATEGORY_KEYWORDS}
    category_counts["Other"] = 0

    for m in messages:
        category = categorize_message(m.message)
        category_counts[category] += 1

    # Sort categories by count
    sorted_categories = sorted(
        category_counts.items(), key=lambda x: x[1], reverse=True
    )

    # Format results
    result_lines = [
        "System Statistics:",
        f"- Total Messages: {total_messages:,}",
        f"- Unique Members: {unique_members}",
        f"- Date Range: {date_range}",
        "",
        "Category Breakdown:",
    ]

    for category, count in sorted_categories:
        if count > 0:
            percentage = (count * 100) // total_messages
            result_lines.append(f"- {category}: {count:,} ({percentage}%)")

    result_lines.extend([
        "",
        "Member Activity:",
        f"- Most Active: {most_active[0]} ({most_active[1]:,} messages)",
        f"- Least Active: {least_active[0]} ({least_active[1]:,} messages)",
    ])

    return "\n".join(result_lines)
