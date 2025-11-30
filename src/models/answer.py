"""Answer response model."""

from pydantic import BaseModel, Field


class AnswerResponse(BaseModel):
    """Response model containing the answer to a question."""

    answer: str = Field(
        ...,
        description="The human-readable answer to the question",
        examples=["Layla is planning her trip to London on March 15, 2025."],
    )
