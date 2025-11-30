"""Client for fetching movies from the external API."""

import httpx

from src.config import get_settings
from src.models.movie import Movie, PaginatedMovies


class MoviesClientError(Exception):
    """Raised when the movies API request fails."""

    pass


class MoviesClient:
    """Async client for fetching movies from the external API."""

    def __init__(self, base_url: str | None = None, timeout: float | None = None):
        settings = get_settings()
        self.base_url = base_url or settings.messages_api_url
        self.timeout = timeout or settings.request_timeout

    async def fetch_movies(
        self, skip: int = 0, limit: int = 10
    ) -> PaginatedMovies:
        """Fetch movies from the external API.

        Args:
            skip: Number of movies to skip (pagination offset)
            limit: Maximum number of movies to return

        Returns:
            PaginatedMovies containing the movies and total count

        Raises:
            MoviesClientError: If the API request fails
        """
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.get(
                    f"{self.base_url}/movies/",
                    params={"skip": skip, "limit": limit},
                )
                response.raise_for_status()
                data = response.json()
                return PaginatedMovies(**data)
        except httpx.TimeoutException as e:
            raise MoviesClientError(
                "Request to movies API timed out. Please try again later."
            ) from e
        except httpx.HTTPStatusError as e:
            raise MoviesClientError(
                f"Movies API returned error: {e.response.status_code}"
            ) from e
        except httpx.RequestError as e:
            raise MoviesClientError(
                "Failed to connect to movies API. Please try again later."
            ) from e

    async def fetch_all_movies(self) -> list[Movie]:
        """Fetch all movies from the external API (handles pagination).

        Returns:
            List of all Movie objects

        Raises:
            MoviesClientError: If the API request fails
        """
        all_movies: list[Movie] = []
        skip = 0
        limit = 50

        while True:
            result = await self.fetch_movies(skip=skip, limit=limit)
            all_movies.extend(result.items)

            if len(all_movies) >= result.total or len(result.items) < limit:
                break

            skip += limit

        return all_movies

    async def search_movies(
        self, query: str | None = None, limit: int = 10
    ) -> list[Movie]:
        """Search movies by title or description.

        Args:
            query: Optional search query (case-insensitive)
            limit: Maximum number of movies to return

        Returns:
            List of matching Movie objects
        """
        movies = await self.fetch_all_movies()

        if query:
            query_lower = query.lower()
            movies = [
                m
                for m in movies
                if query_lower in m.title.lower()
                or query_lower in m.description.lower()
            ]

        return movies[:limit]
