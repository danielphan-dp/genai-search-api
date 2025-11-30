#!/usr/bin/env python3
"""Script to analyze member data for anomalies and inconsistencies."""

import asyncio
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime

import httpx


@dataclass
class Message:
    id: str
    user_id: str
    user_name: str
    timestamp: str
    message: str


async def fetch_messages_sample() -> tuple[list[Message], int]:
    """Fetch a sample of messages from the API.

    Returns:
        Tuple of (messages list, total count in API)
    """
    base_url = "https://november7-730026606190.europe-west1.run.app"
    all_messages = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Just get first batch to avoid API issues
        response = await client.get(
            f"{base_url}/messages/",
            params={"skip": 0, "limit": 100},
        )
        response.raise_for_status()
        data = response.json()
        total = data["total"]

        for item in data["items"]:
            all_messages.append(Message(**item))

    return all_messages, total


async def analyze_data():
    """Fetch and analyze member data for anomalies."""
    print("Fetching member data from external API...")

    try:
        messages, total = await fetch_messages_sample()
    except Exception as e:
        print(f"Error fetching data: {e}")
        return

    print(f"Analyzed {len(messages)} of {total} total messages\n")

    # Analysis results
    results = {
        "total_messages": len(messages),
        "unique_users": set(),
        "user_message_counts": Counter(),
        "name_variations": defaultdict(list),
        "timestamp_issues": [],
        "empty_messages": [],
        "duplicate_messages": [],
    }

    # Track seen messages for duplicate detection
    seen_messages = {}

    for msg in messages:
        # Track unique users
        results["unique_users"].add(msg.user_id)
        results["user_message_counts"][msg.user_name] += 1

        # Track name variations (different names for same user_id)
        results["name_variations"][msg.user_id].append(msg.user_name)

        # Check timestamp format
        try:
            datetime.fromisoformat(msg.timestamp.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            results["timestamp_issues"].append(
                {"id": msg.id, "timestamp": msg.timestamp, "user": msg.user_name}
            )

        # Check for empty messages
        if not msg.message or not msg.message.strip():
            results["empty_messages"].append({"id": msg.id, "user": msg.user_name})

        # Check for duplicate messages
        content_key = (msg.user_id, msg.message)
        if content_key in seen_messages:
            results["duplicate_messages"].append(
                {
                    "id1": seen_messages[content_key],
                    "id2": msg.id,
                    "user": msg.user_name,
                    "message_preview": msg.message[:50] + "..."
                    if len(msg.message) > 50
                    else msg.message,
                }
            )
        else:
            seen_messages[content_key] = msg.id

    # Find naming inconsistencies
    naming_issues = []
    for user_id, names in results["name_variations"].items():
        unique_names = set(names)
        if len(unique_names) > 1:
            naming_issues.append({"user_id": user_id, "names": list(unique_names)})

    # Print report
    print("=" * 60)
    print("MEMBER DATA ANALYSIS REPORT")
    print("=" * 60)

    print("\n📊 SUMMARY")
    print(f"   Total messages: {results['total_messages']}")
    print(f"   Unique users: {len(results['unique_users'])}")

    print("\n📈 TOP 5 MOST ACTIVE MEMBERS")
    for name, count in results["user_message_counts"].most_common(5):
        print(f"   - {name}: {count} messages")

    print("\n⚠️  ANOMALIES FOUND")

    if naming_issues:
        print(f"\n   Name Inconsistencies ({len(naming_issues)} users):")
        for issue in naming_issues[:5]:
            print(f"   - User {issue['user_id']}: {', '.join(issue['names'])}")
    else:
        print("   ✓ No naming inconsistencies found")

    if results["timestamp_issues"]:
        print(f"\n   Timestamp Issues ({len(results['timestamp_issues'])} messages):")
        for issue in results["timestamp_issues"][:5]:
            print(f"   - Message {issue['id']}: '{issue['timestamp']}'")
    else:
        print("   ✓ All timestamps are valid")

    if results["empty_messages"]:
        print(f"\n   Empty Messages ({len(results['empty_messages'])} messages):")
        for issue in results["empty_messages"][:5]:
            print(f"   - Message {issue['id']} from {issue['user']}")
    else:
        print("   ✓ No empty messages found")

    if results["duplicate_messages"]:
        print(f"\n   Duplicate Messages ({len(results['duplicate_messages'])} pairs):")
        for dup in results["duplicate_messages"][:5]:
            print(f"   - {dup['user']}: IDs {dup['id1']} and {dup['id2']}")
    else:
        print("   ✓ No duplicate messages found")

    print("\n" + "=" * 60)

    # Return summary for README update
    return {
        "total_messages": results["total_messages"],
        "unique_users": len(results["unique_users"]),
        "naming_issues": len(naming_issues),
        "timestamp_issues": len(results["timestamp_issues"]),
        "empty_messages": len(results["empty_messages"]),
        "duplicate_messages": len(results["duplicate_messages"]),
    }


if __name__ == "__main__":
    asyncio.run(analyze_data())
