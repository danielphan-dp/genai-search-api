"""Search messages tool."""

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache


@tool
async def search_messages(
    user_name: str | None = None,
    keywords: list[str] | None = None,
) -> str:
    """Search messages by member name and/or keywords.

    Use this tool to find specific information about members. You can filter
    by member name (partial match) and/or keywords in the message content.

    Args:
        user_name: Filter by member name (case-insensitive partial match).
            Example: "Layla" matches "Layla Smith" and "layla".
        keywords: Filter by keywords in message content (case-insensitive).
            Example: ["trip", "London"] finds messages containing both words.

    Returns:
        Formatted messages matching the criteria, or a message indicating
        no matches were found. Limited to 20 results to avoid token overflow.
    """
    cache = get_message_cache()
    messages = await cache.get_messages()

    # Filter by user_name (partial, case-insensitive)
    if user_name:
        messages = [
            m for m in messages if user_name.lower() in m.user_name.lower()
        ]

    # Filter by keywords (all must match, case-insensitive)
    if keywords:
        messages = [
            m
            for m in messages
            if all(kw.lower() in m.message.lower() for kw in keywords)
        ]

    if not messages:
        filters = []
        if user_name:
            filters.append(f"user_name containing '{user_name}'")
        if keywords:
            filters.append(f"keywords {keywords}")
        filter_desc = " and ".join(filters) if filters else "the criteria"
        return f"No messages found matching {filter_desc}."

    # Format results (limit to 20 to avoid token overflow)
    result_lines = [f"Found {len(messages)} message(s):"]
    for m in messages[:20]:
        result_lines.append(f"[{m.timestamp}] {m.user_name}: {m.message}")

    if len(messages) > 20:
        result_lines.append(f"... and {len(messages) - 20} more messages.")

    return "\n".join(result_lines)
