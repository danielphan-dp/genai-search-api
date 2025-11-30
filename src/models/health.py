"""Health check response model."""

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Response model for health check endpoint."""

    status: str = Field(
        ...,
        description="Service health status",
        examples=["healthy", "unhealthy"],
    )
    external_api: str | None = Field(
        default=None,
        description="External API connectivity status",
        examples=["connected", "disconnected"],
    )
