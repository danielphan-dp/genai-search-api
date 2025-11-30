"""Sentiment analysis tool."""

from collections import Counter

from langchain_core.tools import tool

from src.services.message_cache import get_message_cache


@tool
async def sentiment_analysis(user_name: str | None = None) -> str:
    """Analyze sentiment distribution across member messages.

    Use this tool for questions about member satisfaction, complaints,
    happiness levels, or overall sentiment.

    Args:
        user_name: Optional member name to filter analysis.

    Returns:
        Sentiment breakdown including positive/negative/neutral distribution
        and identified themes.
    """
    cache = get_message_cache()
    messages = await cache.get_messages()

    if user_name:
        user_name_lower = user_name.lower()
        messages = [m for m in messages if user_name_lower in m.user_name.lower()]
        if not messages:
            return f"No messages found for member matching '{user_name}'."

    # Simple keyword-based sentiment analysis
    positive_keywords = [
        "love",
        "amazing",
        "excellent",
        "wonderful",
        "fantastic",
        "great",
        "perfect",
        "delighted",
        "happy",
        "pleased",
        "thank",
        "appreciate",
        "enjoy",
        "beautiful",
        "impressive",
        "recommend",
        "outstanding",
        "superb",
        "brilliant",
    ]
    negative_keywords = [
        "disappointed",
        "terrible",
        "awful",
        "horrible",
        "poor",
        "bad",
        "worst",
        "hate",
        "angry",
        "frustrated",
        "annoyed",
        "complaint",
        "problem",
        "issue",
        "unacceptable",
        "refund",
        "cancel",
        "delay",
        "mistake",
    ]

    positive_count = 0
    negative_count = 0
    neutral_count = 0

    positive_themes: Counter = Counter()
    negative_themes: Counter = Counter()

    for m in messages:
        msg_lower = m.message.lower()
        has_positive = False
        has_negative = False

        for kw in positive_keywords:
            if kw in msg_lower:
                has_positive = True
                positive_themes[kw] += 1

        for kw in negative_keywords:
            if kw in msg_lower:
                has_negative = True
                negative_themes[kw] += 1

        if has_positive and not has_negative:
            positive_count += 1
        elif has_negative and not has_positive:
            negative_count += 1
        else:
            neutral_count += 1

    total = len(messages)
    if total == 0:
        return "No messages to analyze."

    filter_desc = f" for {user_name}" if user_name else ""
    result_lines = [
        f"Sentiment Analysis{filter_desc} ({total} messages):",
        "",
        f"😊 Positive: {positive_count} ({positive_count*100//total}%)",
        f"😐 Neutral: {neutral_count} ({neutral_count*100//total}%)",
        f"😞 Negative: {negative_count} ({negative_count*100//total}%)",
    ]

    if positive_themes:
        top_positive = ", ".join([kw for kw, _ in positive_themes.most_common(5)])
        result_lines.append(f"\nTop positive themes: {top_positive}")

    if negative_themes:
        top_negative = ", ".join([kw for kw, _ in negative_themes.most_common(5)])
        result_lines.append(f"Top negative themes: {top_negative}")

    return "\n".join(result_lines)
