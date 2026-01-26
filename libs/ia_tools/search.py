"""
Web Search Tool for Deep Research Agent.
Uses Google Custom Search API for real web searches.
Falls back to mock data when API is not configured.
"""
import httpx
from typing import List, Dict, Optional
from libs.shared.config import settings
from libs.shared.logger import setup_logger

logger = setup_logger("web_search")


def web_search(query: str, num_results: int = 5) -> str:
    """
    Searches the web for a given query using Google Custom Search API.

    Args:
        query: The search query string.
        num_results: Number of results to return (max 10).

    Returns:
        Formatted string with search results including titles, URLs, and snippets.
    """
    # Check if API is configured
    if not settings.GOOGLE_SEARCH_API_KEY or not settings.GOOGLE_SEARCH_ENGINE_ID:
        logger.warning("Google Search API not configured, using mock results")
        return _mock_search(query)

    try:
        results = _execute_google_search(query, num_results)
        return _format_results(query, results)
    except Exception as e:
        logger.error(f"Google Search API error: {e}")
        return _mock_search(query)


def _execute_google_search(query: str, num_results: int) -> List[Dict]:
    """Execute the actual Google Custom Search API call."""
    url = "https://www.googleapis.com/customsearch/v1"
    params = {
        "key": settings.GOOGLE_SEARCH_API_KEY,
        "cx": settings.GOOGLE_SEARCH_ENGINE_ID,
        "q": query,
        "num": min(num_results, 10)  # API max is 10
    }

    logger.info(f"Executing Google Search for: {query}")

    with httpx.Client(timeout=30.0) as client:
        response = client.get(url, params=params)
        response.raise_for_status()
        data = response.json()

    results = []
    for item in data.get("items", []):
        results.append({
            "title": item.get("title", "Sin titulo"),
            "link": item.get("link", ""),
            "snippet": item.get("snippet", "Sin descripcion"),
            "source": item.get("displayLink", "")
        })

    logger.info(f"Found {len(results)} results for: {query}")
    return results


def _format_results(query: str, results: List[Dict]) -> str:
    """Format search results for the LLM."""
    if not results:
        return f"No se encontraron resultados para: '{query}'"

    formatted = f"## Resultados de busqueda para: '{query}'\n\n"

    for i, r in enumerate(results, 1):
        formatted += f"### {i}. {r['title']}\n"
        formatted += f"**Fuente:** {r['source']}\n"
        formatted += f"**URL:** {r['link']}\n"
        formatted += f"**Extracto:** {r['snippet']}\n\n"

    formatted += "---\n"
    formatted += f"*Total: {len(results)} resultados encontrados*\n"

    return formatted


def _mock_search(query: str) -> str:
    """
    Fallback mock search when API is not available.
    Provides realistic-looking mock data for development/testing.
    """
    logger.info(f"Using mock search for: {query}")

    mock_results = [
        {
            "title": f"Guia completa sobre {query} - TechDaily",
            "link": "https://techdaily.example.com/guide",
            "snippet": f"Descubre todo lo que necesitas saber sobre {query}. Esta guia cubre los aspectos fundamentales, mejores practicas y casos de uso.",
            "source": "techdaily.example.com"
        },
        {
            "title": f"Analisis de tendencias: {query} en 2024 - MarketWatch",
            "link": "https://marketwatch.example.com/trends",
            "snippet": f"Un analisis profundo de las tendencias actuales en {query}, incluyendo datos de mercado y proyecciones futuras.",
            "source": "marketwatch.example.com"
        },
        {
            "title": f"Reporte tecnico: {query} - IEEE Xplore",
            "link": "https://ieeexplore.example.com/document",
            "snippet": f"Investigacion academica sobre {query} con metodologia rigurosa y resultados reproducibles.",
            "source": "ieeexplore.example.com"
        }
    ]

    formatted = f"## Resultados de busqueda para: '{query}'\n"
    formatted += "*[MODO DESARROLLO: Resultados simulados - Configure GOOGLE_SEARCH_API_KEY para busquedas reales]*\n\n"

    for i, r in enumerate(mock_results, 1):
        formatted += f"### {i}. {r['title']}\n"
        formatted += f"**Fuente:** {r['source']}\n"
        formatted += f"**URL:** {r['link']}\n"
        formatted += f"**Extracto:** {r['snippet']}\n\n"

    return formatted


# Async version for future use with async agents
async def web_search_async(query: str, num_results: int = 5) -> str:
    """
    Async version of web_search for use with async agents.

    Args:
        query: The search query string.
        num_results: Number of results to return (max 10).

    Returns:
        Formatted string with search results.
    """
    if not settings.GOOGLE_SEARCH_API_KEY or not settings.GOOGLE_SEARCH_ENGINE_ID:
        logger.warning("Google Search API not configured, using mock results")
        return _mock_search(query)

    try:
        url = "https://www.googleapis.com/customsearch/v1"
        params = {
            "key": settings.GOOGLE_SEARCH_API_KEY,
            "cx": settings.GOOGLE_SEARCH_ENGINE_ID,
            "q": query,
            "num": min(num_results, 10)
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()

        results = []
        for item in data.get("items", []):
            results.append({
                "title": item.get("title", "Sin titulo"),
                "link": item.get("link", ""),
                "snippet": item.get("snippet", "Sin descripcion"),
                "source": item.get("displayLink", "")
            })

        return _format_results(query, results)

    except Exception as e:
        logger.error(f"Async Google Search API error: {e}")
        return _mock_search(query)
