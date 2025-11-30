"""Rate limiting middleware for the Member Q&A API."""

import time

from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from src.config import Settings, get_settings


def is_ip_allowlisted(ip: str, settings: Settings) -> bool:
    """Check if an IP address is in the rate limit allowlist.

    Args:
        ip: The IP address to check
        settings: Application settings containing the allowlist

    Returns:
        True if the IP is in the allowlist, False otherwise
    """
    if not settings.rate_limit_allowlist:
        return False
    allowlist = [addr.strip() for addr in settings.rate_limit_allowlist.split(",")]
    return ip in allowlist


def get_reset_timestamp(window_seconds: int) -> int:
    """Get Unix timestamp when rate limit window resets.

    Args:
        window_seconds: The rate limit window duration in seconds

    Returns:
        Unix timestamp (seconds since epoch) when the window resets
    """
    return int(time.time()) + window_seconds


def custom_key_func(request: Request) -> str | None:
    """Custom key function for rate limiting with allowlist support.

    Returns None for allowlisted IPs (bypasses rate limiting), otherwise the client IP.

    Args:
        request: The incoming FastAPI request

    Returns:
        Rate limit key (client IP) or None to bypass rate limiting
    """
    settings = get_settings()
    ip = get_remote_address(request)

    # Return None to bypass rate limiting for allowlisted IPs
    if is_ip_allowlisted(ip, settings):
        return None

    return ip


# Create limiter with custom key function that supports allowlist
limiter = Limiter(key_func=custom_key_func)


def get_rate_limit_string() -> str:
    """Get the per-minute rate limit string for slowapi from settings.

    Returns:
        Rate limit string in format "X/Y seconds" (e.g., "20/60 seconds")
    """
    settings = get_settings()
    if not settings.rate_limit_enabled:
        # Return a very high limit effectively disabling rate limiting
        return "10000/1 seconds"
    return f"{settings.rate_limit_requests}/{settings.rate_limit_window} seconds"


def get_daily_limit_string() -> str:
    """Get the daily rate limit string for slowapi from settings.

    Returns:
        Rate limit string in format "X/day" (e.g., "1000/day")
    """
    settings = get_settings()
    if not settings.rate_limit_enabled:
        # Return a very high limit effectively disabling rate limiting
        return "100000/day"
    return f"{settings.rate_limit_daily}/day"


async def rate_limit_exceeded_handler(
    request: Request, exc: RateLimitExceeded
) -> JSONResponse:
    """Handle rate limit exceeded errors.

    Returns a 429 response with Retry-After header per RFC 6585.
    Includes X-RateLimit-Reset as Unix timestamp per FR-017.

    Args:
        request: The incoming request
        exc: The rate limit exceeded exception

    Returns:
        JSONResponse with 429 status and appropriate headers
    """
    settings = get_settings()

    # Calculate retry-after (remaining time in current window)
    retry_after = settings.rate_limit_window
    reset_timestamp = get_reset_timestamp(retry_after)

    return JSONResponse(
        status_code=429,
        content={
            "detail": f"Rate limit exceeded. Try again in {retry_after} seconds.",
        },
        headers={
            "Retry-After": str(retry_after),
            "X-RateLimit-Limit": str(settings.rate_limit_requests),
            "X-RateLimit-Remaining": "0",
            "X-RateLimit-Reset": str(reset_timestamp),
        },
    )


def get_rate_limit_headers(settings: Settings) -> dict[str, str]:
    """Get rate limit headers for successful responses.

    Args:
        settings: Application settings

    Returns:
        Dictionary of rate limit headers
    """
    reset_timestamp = get_reset_timestamp(settings.rate_limit_window)
    return {
        "X-RateLimit-Limit": str(settings.rate_limit_requests),
        "X-RateLimit-Remaining": str(settings.rate_limit_requests - 1),
        "X-RateLimit-Reset": str(reset_timestamp),
    }
