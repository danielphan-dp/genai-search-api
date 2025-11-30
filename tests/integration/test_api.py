"""Integration tests for the API endpoints."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client():
    """Create a test client with mocked services."""
    from src.main import app

    with TestClient(app) as test_client:
        yield test_client


def test_root_endpoint(client):
    """Test the root endpoint returns API info."""
    response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Member Data Question-Answering API"
    assert data["version"] == "1.0.0"
    assert "docs" in data


def test_ask_endpoint_validates_empty_question(client):
    """Test that empty questions are rejected."""
    response = client.post("/ask", json={"question": ""})

    assert response.status_code == 422  # Validation error


def test_ask_endpoint_validates_whitespace_question(client):
    """Test that whitespace-only questions are rejected."""
    with patch("src.main.app.state") as mock_state:
        mock_qa_service = MagicMock()
        mock_qa_service.answer_question = AsyncMock(return_value="Test answer")
        mock_state.qa_service = mock_qa_service

        response = client.post("/ask", json={"question": "   "})

        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()


def test_ask_endpoint_returns_answer(client, mock_messages_client):
    """Test that valid questions return answers."""
    from src.services.qa_service import QAService

    with patch("src.main.app.state") as mock_state:
        # Create mock agent for the agentic architecture
        mock_agent = MagicMock()
        mock_response = MagicMock()
        mock_response.content = "Layla is planning her trip to London on March 15, 2025."
        mock_agent.ainvoke = AsyncMock(return_value={"messages": [mock_response]})

        mock_qa_service = QAService(agent=mock_agent)
        mock_state.qa_service = mock_qa_service
        mock_state.messages_client = mock_messages_client

        response = client.post(
            "/ask",
            json={"question": "When is Layla planning her trip to London?"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "Layla" in data["answer"]


def test_health_endpoint_returns_status(client):
    """Test that health endpoint returns status."""
    with patch("src.main.app.state") as mock_state:
        mock_client = MagicMock()
        mock_client.check_connectivity = AsyncMock(return_value=True)
        mock_state.messages_client = mock_client

        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["external_api"] == "connected"


def test_health_endpoint_reports_unhealthy(client):
    """Test that health endpoint reports unhealthy when API is down."""
    with patch("src.main.app.state") as mock_state:
        mock_client = MagicMock()
        mock_client.check_connectivity = AsyncMock(return_value=False)
        mock_state.messages_client = mock_client

        response = client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "unhealthy"
        assert data["external_api"] == "disconnected"


def test_ask_endpoint_includes_rate_limit_headers(client, mock_messages_client):
    """Test that successful /ask responses include rate limit headers (FR-018)."""
    import time

    from src.services.qa_service import QAService

    with patch("src.main.app.state") as mock_state:
        # Create mock agent for the agentic architecture
        mock_agent = MagicMock()
        mock_response = MagicMock()
        mock_response.content = "Layla is planning her trip to London on March 15, 2025."
        mock_agent.ainvoke = AsyncMock(return_value={"messages": [mock_response]})

        mock_qa_service = QAService(agent=mock_agent)
        mock_state.qa_service = mock_qa_service
        mock_state.messages_client = mock_messages_client

        response = client.post(
            "/ask",
            json={"question": "When is Layla planning her trip to London?"},
        )

        assert response.status_code == 200

        # Verify rate limit headers are present (SC-010)
        assert "X-RateLimit-Limit" in response.headers
        assert "X-RateLimit-Remaining" in response.headers
        assert "X-RateLimit-Reset" in response.headers

        # Verify X-RateLimit-Reset is a Unix timestamp (FR-017)
        reset_timestamp = int(response.headers["X-RateLimit-Reset"])
        current_time = int(time.time())
        # Should be within reasonable window (current + window)
        assert reset_timestamp >= current_time
        assert reset_timestamp <= current_time + 120  # Allow up to 2 min window


def test_rate_limit_headers_not_on_health_endpoint(client):
    """Test that rate limit headers are NOT on health endpoint."""
    with patch("src.main.app.state") as mock_state:
        mock_client = MagicMock()
        mock_client.check_connectivity = AsyncMock(return_value=True)
        mock_state.messages_client = mock_client

        response = client.get("/health")

        assert response.status_code == 200
        # Health endpoint should NOT have rate limit headers
        assert "X-RateLimit-Limit" not in response.headers


def test_allowlist_bypass_rate_limiting(client, mock_messages_client):
    """Test that allowlisted IPs bypass rate limiting (FR-019, SC-011)."""
    from src.services.qa_service import QAService

    with patch("src.main.app.state") as mock_state:
        # Create mock agent for the agentic architecture
        mock_agent = MagicMock()
        mock_response = MagicMock()
        mock_response.content = "Test answer"
        mock_agent.ainvoke = AsyncMock(return_value={"messages": [mock_response]})

        mock_qa_service = QAService(agent=mock_agent)
        mock_state.qa_service = mock_qa_service
        mock_state.messages_client = mock_messages_client
        mock_state.limiter = MagicMock()

        # Patch settings and get_remote_address to simulate allowlisted IP
        with patch("src.middleware.rate_limit.get_settings") as mock_settings:
            with patch("src.middleware.rate_limit.get_remote_address") as mock_addr:
                mock_addr.return_value = "10.0.0.1"  # Our allowlisted IP

                settings = MagicMock()
                settings.rate_limit_enabled = True
                settings.rate_limit_requests = 1  # Very low limit
                settings.rate_limit_window = 60
                settings.rate_limit_allowlist = "10.0.0.1"  # Match the mocked IP
                mock_settings.return_value = settings

                # Make multiple requests - should not be rate limited
                for i in range(5):
                    response = client.post(
                        "/ask",
                        json={"question": f"Test question {i}?"},
                    )
                    # Should succeed or return answer (not 429)
                    assert response.status_code in [
                        200,
                        400,
                        503,
                    ], f"Request {i} got {response.status_code}"


# ============================================================================
# ANALYTICS QUERY INTEGRATION TESTS (US8)
# ============================================================================


def test_ask_analytics_most_active_member(client, mock_messages_client):
    """Test analytics query: Who is the most active member? (T091)."""
    from src.services.qa_service import QAService

    with patch("src.main.app.state") as mock_state:
        mock_agent = MagicMock()
        mock_response = MagicMock()
        mock_response.content = (
            "Based on the activity analysis, Sophia Al-Farsi is the most active "
            "member with 16 messages."
        )
        mock_agent.ainvoke = AsyncMock(return_value={"messages": [mock_response]})

        mock_qa_service = QAService(agent=mock_agent)
        mock_state.qa_service = mock_qa_service
        mock_state.messages_client = mock_messages_client

        response = client.post(
            "/ask",
            json={"question": "Who is our most active member?"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        # Agent should use analyze_member_activity tool
        mock_agent.ainvoke.assert_called_once()


def test_ask_analytics_trending_destinations(client, mock_messages_client):
    """Test analytics query: What destinations are trending? (T091)."""
    from src.services.qa_service import QAService

    with patch("src.main.app.state") as mock_state:
        mock_agent = MagicMock()
        mock_response = MagicMock()
        mock_response.content = (
            "Based on entity extraction, popular destinations include "
            "London, Paris, Tokyo, and Monaco."
        )
        mock_agent.ainvoke = AsyncMock(return_value={"messages": [mock_response]})

        mock_qa_service = QAService(agent=mock_agent)
        mock_state.qa_service = mock_qa_service
        mock_state.messages_client = mock_messages_client

        response = client.post(
            "/ask",
            json={"question": "What destinations are trending?"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "answer" in data


def test_ask_analytics_compare_members(client, mock_messages_client):
    """Test analytics query: Compare two members' preferences (T091)."""
    from src.services.qa_service import QAService

    with patch("src.main.app.state") as mock_state:
        mock_agent = MagicMock()
        mock_response = MagicMock()
        mock_response.content = (
            "Comparing Layla and Sophia: Layla has 10 messages focused on "
            "travel, while Sophia has 16 messages covering dining and events."
        )
        mock_agent.ainvoke = AsyncMock(return_value={"messages": [mock_response]})

        mock_qa_service = QAService(agent=mock_agent)
        mock_state.qa_service = mock_qa_service
        mock_state.messages_client = mock_messages_client

        response = client.post(
            "/ask",
            json={"question": "Compare Layla and Sophia's preferences"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "answer" in data


def test_ask_analytics_sentiment(client, mock_messages_client):
    """Test analytics query: Which members seem unhappy? (T091)."""
    from src.services.qa_service import QAService

    with patch("src.main.app.state") as mock_state:
        mock_agent = MagicMock()
        mock_response = MagicMock()
        mock_response.content = (
            "Based on sentiment analysis, most members express positive or "
            "neutral sentiment. No members show consistently negative sentiment."
        )
        mock_agent.ainvoke = AsyncMock(return_value={"messages": [mock_response]})

        mock_qa_service = QAService(agent=mock_agent)
        mock_state.qa_service = mock_qa_service
        mock_state.messages_client = mock_messages_client

        response = client.post(
            "/ask",
            json={"question": "Which members seem unhappy?"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "answer" in data


def test_ask_movie_recommendation(client, mock_messages_client):
    """Test movie recommendation query (T091)."""
    from src.services.qa_service import QAService

    with patch("src.main.app.state") as mock_state:
        mock_agent = MagicMock()
        mock_response = MagicMock()
        mock_response.content = (
            "Based on Hans's interest in technology and luxury, I recommend "
            "'The Matrix' and 'Inception' from our catalog."
        )
        mock_agent.ainvoke = AsyncMock(return_value={"messages": [mock_response]})

        mock_qa_service = QAService(agent=mock_agent)
        mock_state.qa_service = mock_qa_service
        mock_state.messages_client = mock_messages_client

        response = client.post(
            "/ask",
            json={"question": "Recommend movies for Hans"},
        )

        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
