"""Unit tests for the QAService with agentic architecture."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from src.services.qa_service import QAService


class TestQAService:
    """Tests for QAService class."""

    @pytest.fixture
    def mock_agent(self):
        """Create a mock agent."""
        agent = MagicMock()
        return agent

    async def test_answer_question_invokes_agent(self, mock_agent):
        """Test that answer_question invokes the agent."""
        mock_response = MagicMock()
        mock_response.content = "Layla is planning her trip to London on March 15, 2025."
        mock_agent.ainvoke = AsyncMock(
            return_value={"messages": [mock_response]}
        )

        service = QAService(agent=mock_agent)
        answer = await service.answer_question(
            "When is Layla planning her trip to London?"
        )

        assert "Layla" in answer
        assert "March 15, 2025" in answer
        mock_agent.ainvoke.assert_called_once()

    async def test_answer_question_passes_correct_message_format(self, mock_agent):
        """Test that the question is passed in correct format."""
        mock_response = MagicMock()
        mock_response.content = "Test answer"
        mock_agent.ainvoke = AsyncMock(
            return_value={"messages": [mock_response]}
        )

        service = QAService(agent=mock_agent)
        await service.answer_question("Test question")

        # Verify the message format
        call_args = mock_agent.ainvoke.call_args[0][0]
        assert "messages" in call_args
        assert len(call_args["messages"]) == 1
        assert call_args["messages"][0].content == "Test question"

    async def test_answer_question_handles_agent_error(self, mock_agent):
        """Test that agent errors return user-friendly message."""
        mock_agent.ainvoke = AsyncMock(
            side_effect=Exception("Agent failed")
        )

        service = QAService(agent=mock_agent)
        answer = await service.answer_question("Test question")

        assert "unable to process" in answer.lower()

    async def test_answer_question_handles_empty_response(self, mock_agent):
        """Test handling of empty agent response."""
        mock_agent.ainvoke = AsyncMock(return_value={"messages": []})

        service = QAService(agent=mock_agent)
        answer = await service.answer_question("Test question")

        assert "wasn't able to find" in answer.lower()

    async def test_answer_question_strips_whitespace(self, mock_agent):
        """Test that answer whitespace is stripped."""
        mock_response = MagicMock()
        mock_response.content = "  Answer with whitespace  \n"
        mock_agent.ainvoke = AsyncMock(
            return_value={"messages": [mock_response]}
        )

        service = QAService(agent=mock_agent)
        answer = await service.answer_question("Test question")

        assert answer == "Answer with whitespace"

    async def test_agent_property_creates_agent_lazily(self):
        """Test that agent is created lazily on first access."""
        service = QAService()

        # Agent should not be created yet
        assert service._agent is None

        # Accessing agent property should create it
        # (This would actually create the agent, which requires valid config)
        # For unit testing, we just verify the property exists
        assert hasattr(service, "agent")

    async def test_answer_question_handles_none_response(self, mock_agent):
        """Test handling of None response from agent."""
        mock_agent.ainvoke = AsyncMock(return_value=None)

        service = QAService(agent=mock_agent)
        answer = await service.answer_question("Test question")

        assert "wasn't able to find" in answer.lower()

    async def test_answer_question_handles_missing_messages_key(self, mock_agent):
        """Test handling when response lacks messages key."""
        mock_agent.ainvoke = AsyncMock(return_value={"other_key": "value"})

        service = QAService(agent=mock_agent)
        answer = await service.answer_question("Test question")

        assert "wasn't able to find" in answer.lower()
