"""Client for fetching messages from the external API."""

import asyncio

import httpx

from src.config import get_settings
from src.models.message import Message, PaginatedMessages


class MessagesClientError(Exception):
    """Raised when the messages API request fails."""

    pass


class MessagesClient:
    """Async client for fetching member messages from the external API."""

    def __init__(self, base_url: str | None = None, timeout: float | None = None):
        settings = get_settings()
        self.base_url = base_url or settings.messages_api_url
        self.timeout = timeout or settings.request_timeout

    async def fetch_messages(
        self, skip: int = 0, limit: int = 100, max_retries: int = 5
    ) -> PaginatedMessages:
        """Fetch messages from the external API with retry logic.

        Args:
            skip: Number of messages to skip (pagination offset)
            limit: Maximum number of messages to return
            max_retries: Maximum number of retry attempts for transient errors

        Returns:
            PaginatedMessages containing the messages and total count

        Raises:
            MessagesClientError: If the API request fails after retries
        """
        # Status codes that should be retried - external API is known to be flaky
        retryable_codes = {400, 402, 403, 404, 405, 429}

        last_error = None
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=self.timeout) as client:
                    response = await client.get(
                        f"{self.base_url}/messages/",
                        params={"skip": skip, "limit": limit},
                    )
                    response.raise_for_status()
                    data = response.json()
                    return PaginatedMessages(**data)
            except httpx.TimeoutException as e:
                last_error = MessagesClientError(
                    "Request to messages API timed out. Please try again later."
                )
                last_error.__cause__ = e
            except httpx.HTTPStatusError as e:
                # Retry on transient/flaky errors
                if (
                    e.response.status_code in retryable_codes
                    or e.response.status_code >= 500
                ):
                    last_error = MessagesClientError(
                        f"Messages API returned error: {e.response.status_code}"
                    )
                    last_error.__cause__ = e
                else:
                    raise MessagesClientError(
                        f"Messages API returned error: {e.response.status_code}"
                    ) from e
            except httpx.RequestError as e:
                last_error = MessagesClientError(
                    "Failed to connect to messages API. Please try again later."
                )
                last_error.__cause__ = e

            # Wait before retry with exponential backoff
            if attempt < max_retries - 1:
                await asyncio.sleep(0.3 * (2**attempt))

        # All retries exhausted
        raise last_error

    async def fetch_all_messages(self) -> list[Message]:
        """Fetch all messages from the external API (handles pagination).

        Returns:
            List of all Message objects

        Raises:
            MessagesClientError: If the API request fails
        """
        all_messages: list[Message] = []
        skip = 0
        limit = 100

        while True:
            result = await self.fetch_messages(skip=skip, limit=limit)
            all_messages.extend(result.items)

            if len(all_messages) >= result.total or len(result.items) < limit:
                break

            skip += limit

        return all_messages

    async def check_connectivity(self) -> bool:
        """Check if the external API is reachable.

        Returns:
            True if the API is reachable, False otherwise
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(
                    f"{self.base_url}/messages/",
                    params={"skip": 0, "limit": 1},
                )
                return response.status_code == 200
        except Exception:
            return False
