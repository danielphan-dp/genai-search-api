"""Unit tests for the ReAct agent."""

from unittest.mock import MagicMock, patch

import pytest

from src.services.agent import SYSTEM_PROMPT, create_qa_agent
from src.services.tools import AGENT_TOOLS


class TestCreateQAAgent:
    """Tests for create_qa_agent function."""

    def test_create_agent_with_openai(self):
        """Test agent creation with OpenAI provider."""
        mock_settings = MagicMock()
        mock_settings.llm_provider = "openai"
        mock_settings.effective_model = "gpt-4o-mini"
        mock_settings.llm_api_key = "test-key"

        with patch("src.services.agent.get_settings", return_value=mock_settings):
            with patch("src.services.agent.ChatOpenAI") as mock_openai:
                with patch("src.services.agent.create_react_agent") as mock_create:
                    mock_create.return_value = MagicMock()
                    agent = create_qa_agent()

                    mock_openai.assert_called_once_with(
                        model="gpt-4o-mini",
                        api_key="test-key",
                    )
                    mock_create.assert_called_once()

    def test_create_agent_with_anthropic(self):
        """Test agent creation with Anthropic provider."""
        mock_settings = MagicMock()
        mock_settings.llm_provider = "anthropic"
        mock_settings.effective_model = "claude-3-haiku-20240307"
        mock_settings.llm_api_key = "test-key"

        with patch("src.services.agent.get_settings", return_value=mock_settings):
            with patch("src.services.agent.ChatAnthropic") as mock_anthropic:
                with patch("src.services.agent.create_react_agent") as mock_create:
                    mock_create.return_value = MagicMock()
                    agent = create_qa_agent()

                    mock_anthropic.assert_called_once_with(
                        model="claude-3-haiku-20240307",
                        api_key="test-key",
                    )

    def test_create_agent_with_google(self):
        """Test agent creation with Google provider."""
        mock_settings = MagicMock()
        mock_settings.llm_provider = "google"
        mock_settings.effective_model = "gemini-2.5-flash-lite-preview-06-17"
        mock_settings.llm_api_key = ""

        with patch("src.services.agent.get_settings", return_value=mock_settings):
            with patch("src.services.agent.ChatGoogleGenerativeAI") as mock_google:
                with patch("src.services.agent.create_react_agent") as mock_create:
                    mock_create.return_value = MagicMock()
                    agent = create_qa_agent()

                    mock_google.assert_called_once_with(
                        model="gemini-2.5-flash-lite-preview-06-17",
                        google_api_key=None,
                    )

    def test_create_agent_with_unsupported_provider(self):
        """Test agent creation fails with unsupported provider."""
        mock_settings = MagicMock()
        mock_settings.llm_provider = "unsupported"

        with patch("src.services.agent.get_settings", return_value=mock_settings):
            with pytest.raises(ValueError) as exc_info:
                create_qa_agent()

            assert "Unsupported LLM provider" in str(exc_info.value)

    def test_agent_has_correct_tools(self):
        """Test that agent is created with correct tools."""
        mock_settings = MagicMock()
        mock_settings.llm_provider = "openai"
        mock_settings.effective_model = "gpt-4o-mini"
        mock_settings.llm_api_key = "test-key"

        with patch("src.services.agent.get_settings", return_value=mock_settings):
            with patch("src.services.agent.ChatOpenAI"):
                with patch("src.services.agent.create_react_agent") as mock_create:
                    mock_create.return_value = MagicMock()
                    create_qa_agent()

                    # Verify tools were passed
                    call_kwargs = mock_create.call_args[1]
                    assert call_kwargs["tools"] == AGENT_TOOLS

    def test_agent_has_system_prompt(self):
        """Test that agent is created with system prompt."""
        mock_settings = MagicMock()
        mock_settings.llm_provider = "openai"
        mock_settings.effective_model = "gpt-4o-mini"
        mock_settings.llm_api_key = "test-key"

        with patch("src.services.agent.get_settings", return_value=mock_settings):
            with patch("src.services.agent.ChatOpenAI"):
                with patch("src.services.agent.create_react_agent") as mock_create:
                    mock_create.return_value = MagicMock()
                    create_qa_agent()

                    # Verify prompt was passed
                    call_kwargs = mock_create.call_args[1]
                    assert call_kwargs["prompt"] == SYSTEM_PROMPT


class TestSystemPrompt:
    """Tests for the system prompt configuration."""

    def test_system_prompt_contains_tool_guidance(self):
        """Test that system prompt guides agent on tool usage."""
        assert "search_messages" in SYSTEM_PROMPT
        assert "list_members" in SYSTEM_PROMPT
        assert "get_member_messages" in SYSTEM_PROMPT

    def test_system_prompt_contains_response_guidelines(self):
        """Test that system prompt contains response guidelines."""
        assert "couldn't find any information" in SYSTEM_PROMPT
        assert "not available in the member records" in SYSTEM_PROMPT
        assert "Never make up data" in SYSTEM_PROMPT
