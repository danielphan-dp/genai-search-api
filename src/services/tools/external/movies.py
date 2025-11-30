"""Movie catalog tool."""

from langchain_core.tools import tool

from src.services.movies_client import MoviesClient


@tool
async def get_movies(query: str | None = None, limit: int = 10) -> str:
    """Search the movie catalog for recommendations.

    Use this tool when asked about movie recommendations or entertainment
    options for members.

    Args:
        query: Optional search query to filter movies by title or description.
        limit: Maximum number of movies to return (default 10).

    Returns:
        Formatted list of movies with titles, descriptions, and ratings.
    """
    client = MoviesClient()

    try:
        if query:
            movies = await client.search_movies(query=query, limit=limit)
        else:
            result = await client.fetch_movies(limit=limit)
            movies = result.items
    except Exception as e:
        return f"Error fetching movies: {e}"

    if not movies:
        filter_desc = f" matching '{query}'" if query else ""
        return f"No movies found{filter_desc}."

    result_lines = [f"Movies ({len(movies)} results):"]
    for m in movies:
        result_lines.append(f"- {m.title} (Rating: {m.rating}/10)")
        result_lines.append(f"  {m.description[:100]}...")

    return "\n".join(result_lines)
