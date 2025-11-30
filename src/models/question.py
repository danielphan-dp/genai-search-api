"""Question request model."""

from pydantic import BaseModel, Field


class QuestionRequest(BaseModel):
    """Request model for submitting a question about member data."""

    question: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="The natural-language question about member data",
        examples=["When is Layla planning her trip to London?"],
    )
