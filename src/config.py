"""Configuration settings for the Member Data Q&A API."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # LLM Configuration
    # "vertex" uses Vertex AI credits with ADC authentication
    # "google" uses Google AI API key
    llm_provider: Literal["openai", "anthropic", "google", "vertex"] = "openai"
    llm_api_key: str = ""
    llm_model: str = ""  # Will use defaults if empty

    # Google Cloud Configuration (for Vertex AI)
    google_cloud_project: str = ""
    google_cloud_location: str = "us-central1"

    # External API
    messages_api_url: str = "https://november7-730026606190.europe-west1.run.app"

    # Application
    log_level: str = "INFO"
    request_timeout: float = 30.0  # seconds

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 20  # max requests per window (per minute)
    rate_limit_window: int = 60  # window in seconds
    rate_limit_daily: int = 1000  # max requests per day
    rate_limit_allowlist: str = ""  # comma-separated IPs to bypass rate limiting

    # Message cache (for agentic architecture)
    message_cache_ttl: int = 300  # Cache TTL in seconds (default 5 minutes)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @property
    def effective_model(self) -> str:
        """Get the effective LLM model, using defaults if not specified."""
        if self.llm_model:
            return self.llm_model
        # Default models per provider
        defaults = {
            "openai": "gpt-4o-mini",
            "anthropic": "claude-3-haiku-20240307",
            "google": "gemini-2.0-flash",
            "vertex": "gemini-2.0-flash-001",  # Vertex AI model name
        }
        return defaults.get(self.llm_provider, "gpt-4o-mini")


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
