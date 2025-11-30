"""Unit tests for rate limiting functions."""

import time
from unittest.mock import MagicMock, patch

from src.middleware.rate_limit import (
    get_rate_limit_headers,
    get_reset_timestamp,
    is_ip_allowlisted,
)


class TestIsIpAllowlisted:
    """Tests for is_ip_allowlisted function."""

    def test_empty_allowlist_returns_false(self):
        """Empty allowlist should not allow any IP."""
        settings = MagicMock()
        settings.rate_limit_allowlist = ""

        assert is_ip_allowlisted("192.168.1.1", settings) is False

    def test_ip_in_allowlist_returns_true(self):
        """IP in the allowlist should return True."""
        settings = MagicMock()
        settings.rate_limit_allowlist = "10.0.0.1,192.168.1.1,172.16.0.1"

        assert is_ip_allowlisted("192.168.1.1", settings) is True

    def test_ip_not_in_allowlist_returns_false(self):
        """IP not in the allowlist should return False."""
        settings = MagicMock()
        settings.rate_limit_allowlist = "10.0.0.1,192.168.1.1"

        assert is_ip_allowlisted("172.16.0.1", settings) is False

    def test_single_ip_allowlist(self):
        """Single IP allowlist should work correctly."""
        settings = MagicMock()
        settings.rate_limit_allowlist = "10.0.0.1"

        assert is_ip_allowlisted("10.0.0.1", settings) is True
        assert is_ip_allowlisted("10.0.0.2", settings) is False

    def test_allowlist_with_whitespace(self):
        """Allowlist with whitespace should be handled correctly."""
        settings = MagicMock()
        settings.rate_limit_allowlist = " 10.0.0.1 , 192.168.1.1 "

        assert is_ip_allowlisted("10.0.0.1", settings) is True
        assert is_ip_allowlisted("192.168.1.1", settings) is True


class TestGetResetTimestamp:
    """Tests for get_reset_timestamp function."""

    def test_returns_future_timestamp(self):
        """Reset timestamp should be in the future."""
        current_time = int(time.time())
        window = 60

        result = get_reset_timestamp(window)

        assert result >= current_time + window
        assert result <= current_time + window + 1  # Allow 1 second margin

    def test_different_window_values(self):
        """Different window values should produce correct timestamps."""
        current_time = int(time.time())

        # 30 second window
        result_30 = get_reset_timestamp(30)
        assert result_30 >= current_time + 30

        # 120 second window
        result_120 = get_reset_timestamp(120)
        assert result_120 >= current_time + 120

    def test_returns_integer(self):
        """Reset timestamp should be an integer."""
        result = get_reset_timestamp(60)

        assert isinstance(result, int)


class TestGetRateLimitHeaders:
    """Tests for get_rate_limit_headers function."""

    def test_returns_all_required_headers(self):
        """All rate limit headers should be present."""
        settings = MagicMock()
        settings.rate_limit_requests = 10
        settings.rate_limit_window = 60

        headers = get_rate_limit_headers(settings)

        assert "X-RateLimit-Limit" in headers
        assert "X-RateLimit-Remaining" in headers
        assert "X-RateLimit-Reset" in headers

    def test_limit_header_matches_settings(self):
        """X-RateLimit-Limit should match settings."""
        settings = MagicMock()
        settings.rate_limit_requests = 20
        settings.rate_limit_window = 60

        headers = get_rate_limit_headers(settings)

        assert headers["X-RateLimit-Limit"] == "20"

    def test_remaining_header_is_limit_minus_one(self):
        """X-RateLimit-Remaining should be limit - 1 for successful requests."""
        settings = MagicMock()
        settings.rate_limit_requests = 10
        settings.rate_limit_window = 60

        headers = get_rate_limit_headers(settings)

        assert headers["X-RateLimit-Remaining"] == "9"

    def test_reset_header_is_unix_timestamp(self):
        """X-RateLimit-Reset should be a Unix timestamp."""
        settings = MagicMock()
        settings.rate_limit_requests = 10
        settings.rate_limit_window = 60

        headers = get_rate_limit_headers(settings)

        reset_timestamp = int(headers["X-RateLimit-Reset"])
        current_time = int(time.time())

        # Should be approximately current_time + window
        assert reset_timestamp >= current_time
        assert reset_timestamp <= current_time + 61

    def test_headers_are_strings(self):
        """All header values should be strings."""
        settings = MagicMock()
        settings.rate_limit_requests = 10
        settings.rate_limit_window = 60

        headers = get_rate_limit_headers(settings)

        for key, value in headers.items():
            assert isinstance(value, str), f"Header {key} should be a string"


class TestCustomKeyFunc:
    """Tests for custom_key_func."""

    def test_returns_none_for_allowlisted_ip(self):
        """Allowlisted IPs should return None to bypass rate limiting."""
        from src.middleware.rate_limit import custom_key_func

        mock_request = MagicMock()

        with patch("src.middleware.rate_limit.get_settings") as mock_settings:
            with patch("src.middleware.rate_limit.get_remote_address") as mock_addr:
                mock_addr.return_value = "10.0.0.1"
                settings = MagicMock()
                settings.rate_limit_allowlist = "10.0.0.1"
                mock_settings.return_value = settings

                result = custom_key_func(mock_request)

                assert result is None

    def test_returns_ip_for_non_allowlisted(self):
        """Non-allowlisted IPs should get their IP as the key."""
        from src.middleware.rate_limit import custom_key_func

        mock_request = MagicMock()

        with patch("src.middleware.rate_limit.get_settings") as mock_settings:
            with patch("src.middleware.rate_limit.get_remote_address") as mock_addr:
                mock_addr.return_value = "192.168.1.100"
                settings = MagicMock()
                settings.rate_limit_allowlist = "10.0.0.1"
                mock_settings.return_value = settings

                result = custom_key_func(mock_request)

                assert result == "192.168.1.100"
