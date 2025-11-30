"""Date filtering tool."""

from datetime import datetime, timedelta

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache


def parse_date(date_str: str | None, is_end_date: bool = False) -> datetime | None:
    """Parse a date string (ISO format or relative).

    Args:
        date_str: Date string to parse, or None.
        is_end_date: If True and no date provided, defaults to today.

    Returns:
        Parsed datetime or None if unparseable.
    """
    if not date_str:
        if is_end_date:
            return datetime.now()
        return None

    date_str_lower = date_str.lower().strip()
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # Handle relative dates
    relative_mappings = {
        "today": today,
        "yesterday": today - timedelta(days=1),
        "last week": today - timedelta(days=7),
        "last 7 days": today - timedelta(days=7),
        "last month": today - timedelta(days=30),
        "last 30 days": today - timedelta(days=30),
        "last year": today - timedelta(days=365),
        "last 365 days": today - timedelta(days=365),
    }

    if date_str_lower in relative_mappings:
        return relative_mappings[date_str_lower]

    # Try ISO format (YYYY-MM-DD)
    try:
        return datetime.fromisoformat(date_str)
    except ValueError:
        pass

    # Try YYYY-MM format
    try:
        return datetime.strptime(date_str, "%Y-%m")
    except ValueError:
        pass

    return None


@tool
async def filter_messages_by_date(
    start_date: str | None = None,
    end_date: str | None = None,
    user_name: str | None = None,
) -> str:
    """Filter messages by date range.

    Use this tool for questions about activity during specific time periods,
    like "last week", "last month", or specific date ranges.

    Args:
        start_date: Start date (ISO format YYYY-MM-DD or relative like
            "last week", "last month", "last year").
        end_date: End date (ISO format or relative). Defaults to today.
        user_name: Optional member name to filter (partial match).

    Returns:
        Formatted list of messages within the date range.
    """
    cache = get_message_cache()
    messages = await cache.get_messages()

    if not messages:
        return "No messages found in the system."

    # Filter by user_name if specified
    if user_name:
        user_name_lower = user_name.lower()
        messages = [m for m in messages if user_name_lower in m.user_name.lower()]
        if not messages:
            return f"No messages found for member matching '{user_name}'."

    # Parse date range
    start_dt = parse_date(start_date, is_end_date=False)
    end_dt = parse_date(end_date, is_end_date=True)

    if not start_dt and not end_dt:
        return (
            "Please specify at least one date parameter. "
            "Examples: start_date='last week', end_date='2025-01-15'"
        )

    # Filter messages by date range
    filtered_messages = []
    for m in messages:
        try:
            msg_dt = datetime.fromisoformat(m.timestamp.replace("Z", "+00:00"))
            msg_dt_naive = msg_dt.replace(tzinfo=None)

            # Check if within range
            if start_dt and msg_dt_naive < start_dt:
                continue
            if end_dt and msg_dt_naive > end_dt:
                continue

            filtered_messages.append((msg_dt, m))
        except (ValueError, AttributeError):
            pass

    if not filtered_messages:
        date_desc = []
        if start_dt:
            date_desc.append(f"from {start_dt.strftime('%Y-%m-%d')}")
        if end_dt:
            date_desc.append(f"to {end_dt.strftime('%Y-%m-%d')}")
        return f"No messages found {' '.join(date_desc)}."

    # Sort by timestamp (most recent first)
    filtered_messages.sort(key=lambda x: x[0], reverse=True)

    # Get unique members count
    unique_members = len(set(m.user_name for _, m in filtered_messages))

    # Format date range for display
    date_range_parts = []
    if start_dt:
        date_range_parts.append(start_dt.strftime("%Y-%m-%d"))
    else:
        date_range_parts.append("beginning")
    if end_dt:
        date_range_parts.append(end_dt.strftime("%Y-%m-%d"))
    else:
        date_range_parts.append("now")

    # Format results
    result_lines = [
        f"Messages from {date_range_parts[0]} to {date_range_parts[1]}:",
        f"Found {len(filtered_messages)} messages from {unique_members} member(s)",
        "",
    ]

    # Limit to 20 messages
    for i, (msg_dt, m) in enumerate(filtered_messages[:20], 1):
        formatted_date = msg_dt.strftime("%Y-%m-%d")
        msg_preview = m.message[:80] + "..." if len(m.message) > 80 else m.message
        result_lines.append(f"{i}. [{formatted_date}] {m.user_name}: {msg_preview}")

    if len(filtered_messages) > 20:
        result_lines.append(f"\n... and {len(filtered_messages) - 20} more messages.")

    return "\n".join(result_lines)
