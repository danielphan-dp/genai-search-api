"""Entity extraction tool."""

from collections import Counter

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache


@tool
async def extract_entities(
    entity_type: str,
    user_name: str | None = None,
) -> str:
    """Extract named entities (locations, preferences, etc.) from member messages.

    Use this tool for questions about destinations, preferences, locations,
    or other specific entities mentioned in member communications.

    Args:
        entity_type: Type of entity to extract. One of:
            - "locations": Cities, countries, venues
            - "preferences": Airlines, hotels, cuisines, activities
            - "dates": Trip dates, event dates, booking dates
            - "amounts": Budget mentions, quantities
        user_name: Optional member name to filter messages.

    Returns:
        Formatted list of extracted entities with frequency counts.
    """
    cache = get_message_cache()
    messages = await cache.get_messages()

    if user_name:
        user_name_lower = user_name.lower()
        messages = [m for m in messages if user_name_lower in m.user_name.lower()]
        if not messages:
            return f"No messages found for member matching '{user_name}'."

    # Define common patterns for each entity type
    entity_patterns: dict[str, list[str]] = {
        "locations": [
            "Paris",
            "London",
            "Dubai",
            "Tokyo",
            "New York",
            "Monaco",
            "St. Moritz",
            "Maldives",
            "Bali",
            "Singapore",
            "Hong Kong",
            "Milan",
            "Rome",
            "Barcelona",
            "Vienna",
            "Zurich",
            "Geneva",
            "Aspen",
            "Ibiza",
            "Santorini",
            "Mykonos",
            "Tuscany",
            "Provence",
            "Côte d'Azur",
            "French Riviera",
            "Caribbean",
            "Seychelles",
            "Fiji",
            "Hawaii",
            "Miami",
            "Los Angeles",
            "Beverly Hills",
            "Hamptons",
            "Martha's Vineyard",
            "Napa Valley",
        ],
        "preferences": [
            "first class",
            "business class",
            "private jet",
            "helicopter",
            "yacht",
            "suite",
            "penthouse",
            "villa",
            "spa",
            "golf",
            "tennis",
            "skiing",
            "michelin",
            "fine dining",
            "wine",
            "champagne",
            "Ritz",
            "Four Seasons",
            "Aman",
            "Mandarin Oriental",
            "Peninsula",
            "St. Regis",
            "Bulgari",
            "Armani",
            "Emirates",
            "Lufthansa",
            "Singapore Airlines",
        ],
        "dates": [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
            "next week",
            "next month",
            "this weekend",
            "summer",
            "winter",
            "spring",
            "fall",
            "autumn",
            "holiday",
            "Christmas",
            "New Year",
            "Easter",
        ],
        "amounts": [
            "thousand",
            "million",
            "billion",
            "$",
            "€",
            "£",
            "budget",
            "cost",
            "price",
            "expensive",
            "affordable",
            "luxury",
        ],
    }

    entity_type_lower = entity_type.lower()
    if entity_type_lower not in entity_patterns:
        return (
            f"Unknown entity type: '{entity_type}'. "
            f"Valid types: {', '.join(entity_patterns.keys())}"
        )

    patterns = entity_patterns[entity_type_lower]

    # Count entity occurrences
    entity_counts: Counter = Counter()
    for m in messages:
        msg_lower = m.message.lower()
        for pattern in patterns:
            if pattern.lower() in msg_lower:
                entity_counts[pattern] += 1

    if not entity_counts:
        filter_desc = f" for {user_name}" if user_name else ""
        return f"No {entity_type} found in messages{filter_desc}."

    # Format results
    filter_desc = f" mentioned by {user_name}" if user_name else ""
    result_lines = [f"{entity_type.title()}{filter_desc}:"]
    for entity, count in entity_counts.most_common(15):
        result_lines.append(f"- {entity}: {count} mention(s)")

    return "\n".join(result_lines)
