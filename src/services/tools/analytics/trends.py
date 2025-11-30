"""Trend analysis tool."""

from collections import Counter
from datetime import datetime

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache


@tool
async def analyze_trends(
    topic: str,
    time_range: str | None = None,
) -> str:
    """Analyze frequency trends for a topic over time.

    Use this tool for questions about trending topics, changes over time,
    or popularity of specific subjects.

    Args:
        topic: Topic to analyze (e.g., "private jets", "restaurants", "travel")
        time_range: Optional time range filter (e.g., "2024", "last 6 months").
            Currently supports year filtering.

    Returns:
        Trend analysis including total mentions, monthly breakdown,
        and trend direction (increasing/decreasing/stable).
    """
    cache = get_message_cache()
    messages = await cache.get_messages()

    if not messages:
        return "No messages found in the system."

    topic_lower = topic.lower()

    # Filter messages containing the topic
    topic_messages = []
    for m in messages:
        if topic_lower in m.message.lower():
            try:
                dt = datetime.fromisoformat(m.timestamp.replace("Z", "+00:00"))
                topic_messages.append((dt, m))
            except (ValueError, AttributeError):
                pass

    if not topic_messages:
        return f"No mentions of '{topic}' found in member messages."

    # Apply time range filter if specified
    if time_range:
        try:
            year = int(time_range)
            topic_messages = [(dt, m) for dt, m in topic_messages if dt.year == year]
        except ValueError:
            pass  # Ignore invalid time ranges

    if not topic_messages:
        return f"No mentions of '{topic}' found in the specified time range."

    # Group by month
    monthly_counts: Counter = Counter()
    for dt, _ in topic_messages:
        month_key = dt.strftime("%Y-%m")
        monthly_counts[month_key] += 1

    # Sort months chronologically
    sorted_months = sorted(monthly_counts.keys())

    # Calculate trend direction
    if len(sorted_months) >= 3:
        midpoint = len(sorted_months) // 2
        first_half = sum(monthly_counts[m] for m in sorted_months[:midpoint])
        second_half = sum(monthly_counts[m] for m in sorted_months[midpoint:])
        if second_half > first_half * 1.2:
            trend = "📈 INCREASING"
        elif first_half > second_half * 1.2:
            trend = "📉 DECREASING"
        else:
            trend = "➡️ STABLE"
    else:
        trend = "➡️ INSUFFICIENT DATA"

    # Format results
    result_lines = [
        f"Trend Analysis for '{topic}':",
        f"Total mentions: {len(topic_messages)}",
        f"Trend direction: {trend}",
        "",
        "Monthly breakdown:",
    ]

    for month in sorted_months[-12:]:  # Last 12 months
        result_lines.append(f"- {month}: {monthly_counts[month]} mention(s)")

    return "\n".join(result_lines)
