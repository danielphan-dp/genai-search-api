"""Pydantic models for movie data from the external API."""

from pydantic import BaseModel


class Movie(BaseModel):
    """A movie from the external movies API.

    Attributes:
        id: Unique movie identifier (UUID format)
        title: Movie title
        description: Plot summary/description
        image_url: Poster image URL
        rating: Rating score (0-10 scale)
    """

    id: str
    title: str
    description: str
    image_url: str
    rating: float


class PaginatedMovies(BaseModel):
    """Paginated response from the external movies API.

    Attributes:
        total: Total count of movies available
        items: Array of Movie objects
    """

    total: int
    items: list[Movie]
