"""Recent messages tool."""

from datetime import datetime

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache


@tool
async def get_recent_messages(
    limit: int = 10,
    user_name: str | None = None,
) -> str:
    """Get the most recent messages chronologically.

    Use this tool when asked about recent activity, latest requests,
    or what has been happening lately.

    Args:
        limit: Maximum number of messages to return (default 10, max 50).
        user_name: Optional member name to filter (partial match).

    Returns:
        Formatted list of recent messages with timestamps, sorted by
        most recent first.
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

    # Parse and sort by timestamp (most recent first)
    messages_with_dt = []
    for m in messages:
        try:
            dt = datetime.fromisoformat(m.timestamp.replace("Z", "+00:00"))
            messages_with_dt.append((dt, m))
        except (ValueError, AttributeError):
            pass

    if not messages_with_dt:
        return "No messages with valid timestamps found."

    # Sort by timestamp descending (most recent first)
    messages_with_dt.sort(key=lambda x: x[0], reverse=True)

    # Apply limit (max 50)
    effective_limit = min(limit, 50)
    recent = messages_with_dt[:effective_limit]

    # Format results
    filter_desc = f" for {user_name}" if user_name else ""
    result_lines = [f"Recent Messages{filter_desc} (last {len(recent)}):"]

    for i, (dt, m) in enumerate(recent, 1):
        formatted_date = dt.strftime("%Y-%m-%d %H:%M")
        # Truncate long messages
        msg_preview = m.message[:100] + "..." if len(m.message) > 100 else m.message
        result_lines.append(f"{i}. [{formatted_date}] {m.user_name}: {msg_preview}")

    return "\n".join(result_lines)
