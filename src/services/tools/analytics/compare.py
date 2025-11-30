"""Member comparison tool."""

from collections import Counter

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache


@tool
async def compare_members(member1: str, member2: str) -> str:
    """Compare two members side-by-side on activity and preferences.

    Use this tool when asked to compare two specific members or identify
    differences/similarities between them.

    Args:
        member1: Name of the first member to compare.
        member2: Name of the second member to compare.

    Returns:
        Side-by-side comparison including activity levels, preferences,
        and key differences.
    """
    cache = get_message_cache()
    messages = await cache.get_messages()

    member1_lower = member1.lower()
    member2_lower = member2.lower()

    msgs1 = [m for m in messages if member1_lower in m.user_name.lower()]
    msgs2 = [m for m in messages if member2_lower in m.user_name.lower()]

    if not msgs1:
        return f"No messages found for member '{member1}'."
    if not msgs2:
        return f"No messages found for member '{member2}'."

    # Get actual member names
    name1 = msgs1[0].user_name
    name2 = msgs2[0].user_name

    # Extract preferences from each member's messages
    preference_keywords = [
        "Paris",
        "London",
        "Dubai",
        "yacht",
        "jet",
        "spa",
        "golf",
        "wine",
        "restaurant",
        "hotel",
        "travel",
        "ski",
        "beach",
    ]

    prefs1: Counter = Counter()
    prefs2: Counter = Counter()

    for m in msgs1:
        msg_lower = m.message.lower()
        for kw in preference_keywords:
            if kw.lower() in msg_lower:
                prefs1[kw] += 1

    for m in msgs2:
        msg_lower = m.message.lower()
        for kw in preference_keywords:
            if kw.lower() in msg_lower:
                prefs2[kw] += 1

    # Find common and unique preferences
    prefs1_set = set(prefs1.keys())
    prefs2_set = set(prefs2.keys())
    common = prefs1_set & prefs2_set
    unique1 = prefs1_set - prefs2_set
    unique2 = prefs2_set - prefs1_set

    top1 = ", ".join([k for k, _ in prefs1.most_common(5)]) or "None identified"
    top2 = ", ".join([k for k, _ in prefs2.most_common(5)]) or "None identified"

    result_lines = [
        f"Comparison: {name1} vs {name2}",
        "",
        "ACTIVITY:",
        f"- {name1}: {len(msgs1)} messages",
        f"- {name2}: {len(msgs2)} messages",
        "",
        "TOP PREFERENCES:",
        f"- {name1}: {top1}",
        f"- {name2}: {top2}",
        "",
        f"COMMON INTERESTS: {', '.join(common) or 'None'}",
        f"UNIQUE TO {name1}: {', '.join(unique1) or 'None'}",
        f"UNIQUE TO {name2}: {', '.join(unique2) or 'None'}",
    ]

    return "\n".join(result_lines)
