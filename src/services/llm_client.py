"""LLM client abstraction for multiple providers."""

from abc import ABC, abstractmethod
from typing import Literal

from src.config import get_settings


class LLMClientError(Exception):
    """Raised when an LLM API request fails."""

    pass


class LLMClient(ABC):
    """Abstract base class for LLM clients."""

    @abstractmethod
    async def generate_response(self, system_prompt: str, user_message: str) -> str:
        """Generate a response from the LLM.

        Args:
            system_prompt: The system prompt to set context
            user_message: The user's message/question

        Returns:
            The LLM's response as a string

        Raises:
            LLMClientError: If the API request fails
        """
        pass


class OpenAIClient(LLMClient):
    """OpenAI GPT client implementation."""

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    async def generate_response(self, system_prompt: str, user_message: str) -> str:
        """Generate a response using OpenAI's API."""
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=self.api_key)
            response = await client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
                ],
                temperature=0.3,
                max_tokens=500,
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            raise LLMClientError(f"OpenAI API error: {str(e)}") from e


class AnthropicClient(LLMClient):
    """Anthropic Claude client implementation."""

    def __init__(self, api_key: str, model: str):
        self.api_key = api_key
        self.model = model

    async def generate_response(self, system_prompt: str, user_message: str) -> str:
        """Generate a response using Anthropic's API."""
        try:
            from anthropic import AsyncAnthropic

            client = AsyncAnthropic(api_key=self.api_key)
            response = await client.messages.create(
                model=self.model,
                max_tokens=500,
                system=system_prompt,
                messages=[{"role": "user", "content": user_message}],
            )
            # Extract text from content blocks
            text_content = [
                block.text for block in response.content if hasattr(block, "text")
            ]
            return "".join(text_content)
        except Exception as e:
            raise LLMClientError(f"Anthropic API error: {str(e)}") from e


class GoogleGenAIClient(LLMClient):
    """Google Gemini client via Vertex AI (uses GenAI App Builder credits)."""

    def __init__(self, project_id: str, location: str, model: str):
        self.project_id = project_id
        self.location = location
        self.model = model

    async def generate_response(self, system_prompt: str, user_message: str) -> str:
        """Generate a response using Google's Gemini API via Vertex AI."""
        try:
            from google import genai
            from google.genai.types import GenerateContentConfig

            # Create client for Vertex AI
            client = genai.Client(
                vertexai=True,
                project=self.project_id,
                location=self.location,
            )

            # Combine system prompt and user message
            full_prompt = f"{system_prompt}\n\nUser: {user_message}"

            response = await client.aio.models.generate_content(
                model=self.model,
                contents=full_prompt,
                config=GenerateContentConfig(
                    temperature=0.3,
                    max_output_tokens=500,
                ),
            )
            return response.text or ""
        except Exception as e:
            raise LLMClientError(f"Google GenAI API error: {str(e)}") from e


def create_llm_client(
    provider: Literal["openai", "anthropic", "google"] | None = None,
    api_key: str | None = None,
    model: str | None = None,
) -> LLMClient:
    """Factory function to create an LLM client based on configuration.

    Args:
        provider: The LLM provider ("openai", "anthropic", or "google").
            Uses settings if not provided.
        api_key: The API key for the provider. Uses settings if not provided.
        model: The model name. Uses settings if not provided.

    Returns:
        An LLMClient instance for the specified provider

    Raises:
        ValueError: If the provider is not supported or API key is missing
    """
    settings = get_settings()

    provider = provider or settings.llm_provider
    api_key = api_key or settings.llm_api_key
    model = model or settings.effective_model

    if provider == "google":
        # Google uses project/location instead of API key (uses ADC)
        project_id = settings.google_cloud_project
        location = settings.google_cloud_location
        if not project_id:
            raise ValueError("GOOGLE_CLOUD_PROJECT is required for Google provider.")
        return GoogleGenAIClient(project_id=project_id, location=location, model=model)

    if not api_key:
        raise ValueError(
            "LLM API key is required. Set LLM_API_KEY environment variable."
        )

    if provider == "openai":
        return OpenAIClient(api_key=api_key, model=model)
    elif provider == "anthropic":
        return AnthropicClient(api_key=api_key, model=model)
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")
