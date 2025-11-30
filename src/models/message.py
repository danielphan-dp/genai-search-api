"""Message models matching the external API schema."""

from pydantic import BaseModel, Field


class Message(BaseModel):
    """A message from the external /messages API."""

    id: str = Field(..., description="Unique message identifier")
    user_id: str = Field(..., description="Member's unique identifier")
    user_name: str = Field(..., description="Member's display name")
    timestamp: str = Field(..., description="ISO 8601 timestamp of the message")
    message: str = Field(..., description="Message content containing member data")


class PaginatedMessages(BaseModel):
    """Paginated response from the external messages API."""

    total: int = Field(..., description="Total count of messages available")
    items: list[Message] = Field(..., description="Array of Message objects")
