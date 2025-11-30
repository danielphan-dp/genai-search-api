"""Request categorization tool."""

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache

# Category definitions with keywords
CATEGORY_KEYWORDS: dict[str, list[str]] = {
    "Travel": [
        "jet",
        "flight",
        "airport",
        "transfer",
        "yacht",
        "charter",
        "aviation",
        "fly",
        "plane",
        "helicopter",
        "airline",
        "luggage",
        "passport",
    ],
    "Dining": [
        "restaurant",
        "chef",
        "wine",
        "dinner",
        "lunch",
        "reservation",
        "cuisine",
        "dining",
        "menu",
        "sommelier",
        "michelin",
        "food",
        "meal",
        "breakfast",
    ],
    "Events": [
        "opera",
        "concert",
        "gala",
        "show",
        "event",
        "ticket",
        "premiere",
        "festival",
        "performance",
        "exhibition",
        "theatre",
        "theater",
        "party",
        "ceremony",
    ],
    "Accommodations": [
        "hotel",
        "suite",
        "villa",
        "penthouse",
        "resort",
        "booking",
        "stay",
        "room",
        "accommodation",
        "lodge",
        "apartment",
        "residence",
    ],
    "Personal Services": [
        "trainer",
        "stylist",
        "spa",
        "massage",
        "wellness",
        "fitness",
        "personal",
        "coach",
        "therapist",
        "grooming",
        "beauty",
        "health",
    ],
    "Issues": [
        "payment",
        "complaint",
        "problem",
        "confirmation",
        "issue",
        "refund",
        "cancel",
        "mistake",
        "delay",
        "error",
        "wrong",
        "disappointed",
    ],
}


def categorize_message(message: str) -> str:
    """Categorize a single message based on keyword matching.

    Returns the first matching category, or "Other" if no match.
    """
    msg_lower = message.lower()

    for category, keywords in CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in msg_lower:
                return category

    return "Other"


@tool
async def categorize_requests(user_name: str | None = None) -> str:
    """Classify messages into categories and return breakdown.

    Use this tool for questions about types of requests, service breakdown,
    or category distribution. Categories include: Travel, Dining, Events,
    Accommodations, Personal Services, and Issues.

    Args:
        user_name: Optional member name to filter (partial match).

    Returns:
        Category breakdown with counts and percentages.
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

    # Categorize all messages
    category_counts: dict[str, int] = {cat: 0 for cat in CATEGORY_KEYWORDS}
    category_counts["Other"] = 0

    for m in messages:
        category = categorize_message(m.message)
        category_counts[category] += 1

    total = len(messages)

    # Sort by count descending
    sorted_categories = sorted(
        category_counts.items(), key=lambda x: x[1], reverse=True
    )

    # Format results
    filter_desc = f" for {user_name}" if user_name else " (all members)"
    result_lines = [f"Request Categories{filter_desc}:"]

    for i, (category, count) in enumerate(sorted_categories, 1):
        if count > 0:
            percentage = (count * 100) // total
            result_lines.append(f"{i}. {category}: {count} ({percentage}%)")

    result_lines.append(f"\nTotal: {total:,} messages")

    return "\n".join(result_lines)
