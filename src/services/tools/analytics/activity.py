"""Member activity analysis tool."""

from datetime import datetime

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache


@tool
async def analyze_member_activity(user_name: str | None = None) -> str:
    """Analyze member activity statistics including message counts and date ranges.

    Use this tool for questions about member engagement, activity levels, or
    to identify the most/least active members.

    Args:
        user_name: Optional member name to analyze. If not provided,
            returns statistics for all members.

    Returns:
        Formatted activity statistics including message counts, date ranges,
        and average activity frequency.
    """
    cache = get_message_cache()
    messages = await cache.get_messages()

    if not messages:
        return "No messages found in the system."

    # Group messages by member
    member_messages: dict[str, list] = {}
    for m in messages:
        if m.user_name not in member_messages:
            member_messages[m.user_name] = []
        member_messages[m.user_name].append(m)

    # Filter to specific member if requested
    if user_name:
        user_name_lower = user_name.lower()
        member_messages = {
            name: msgs
            for name, msgs in member_messages.items()
            if user_name_lower in name.lower()
        }
        if not member_messages:
            return f"No member found matching '{user_name}'."

    # Calculate statistics for each member
    stats = []
    for name, msgs in sorted(
        member_messages.items(), key=lambda x: len(x[1]), reverse=True
    ):
        count = len(msgs)

        # Parse timestamps to find date range
        dates = []
        for m in msgs:
            try:
                dt = datetime.fromisoformat(m.timestamp.replace("Z", "+00:00"))
                dates.append(dt)
            except (ValueError, AttributeError):
                pass

        if dates:
            first_date = min(dates).strftime("%b %Y")
            last_date = max(dates).strftime("%b %Y")
            months_span = max(1, (max(dates) - min(dates)).days // 30 + 1)
            avg_per_month = count / months_span
            stats.append(
                f"- {name}: {count} messages ({first_date} - {last_date}), "
                f"~{avg_per_month:.1f}/month"
            )
        else:
            stats.append(f"- {name}: {count} messages")

    title = (
        f"Activity for '{user_name}':"
        if user_name
        else f"Member Activity Statistics ({len(member_messages)} members):"
    )
    return title + "\n" + "\n".join(stats[:20])
