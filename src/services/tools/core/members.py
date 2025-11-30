"""Member listing and message retrieval tools."""

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache


@tool
async def list_members() -> str:
    """Get list of all unique member names in the system.

    Use this tool when you need to see what members are available in the
    data, or when the user asks about members without specifying a name.

    Returns:
        A formatted string listing all unique member names with count.
    """
    cache = get_message_cache()
    messages = await cache.get_messages()
    members = sorted(set(m.user_name for m in messages))
    return f"Members ({len(members)}): " + ", ".join(members)


@tool
async def get_member_messages(user_name: str, limit: int = 10) -> str:
    """Get all messages for a specific member.

    Use this tool when you need comprehensive information about a specific
    member. This does an exact name match (case-insensitive).

    Args:
        user_name: The member's name (exact match, case-insensitive).
        limit: Maximum number of messages to return (default 10).

    Returns:
        Formatted messages for the specified member, or a message
        indicating the member was not found.
    """
    cache = get_message_cache()
    messages = await cache.get_messages()

    # Exact match (case-insensitive)
    member_msgs = [
        m for m in messages if m.user_name.lower() == user_name.lower()
    ]

    if not member_msgs:
        return f"No messages found for member '{user_name}'."

    result_lines = [f"Found {len(member_msgs)} message(s) for {user_name}:"]
    for m in member_msgs[:limit]:
        result_lines.append(f"[{m.timestamp}] {m.message}")

    if len(member_msgs) > limit:
        result_lines.append(f"... and {len(member_msgs) - limit} more messages.")

    return "\n".join(result_lines)
