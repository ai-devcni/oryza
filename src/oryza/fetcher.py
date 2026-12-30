"""URL normalization and asynchronous page fetching."""

from __future__ import annotations

import re
import ssl
from urllib.parse import quote_plus, urlsplit

import httpx

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Oryza/0.1"
)
_client: httpx.AsyncClient | None = None


def normalize_url(value: str) -> str:
    """Return a navigable URL, converting plain text queries to DuckDuckGo."""
    query = value.strip()
    if not query:
        raise ValueError("Enter a URL or search query.")
    # Search syntax is recognised before URL parsing to keep queries intact.
    if query.startswith("?"):
        return f"https://duckduckgo.com/lite/?q={quote_plus(query[1:].strip())}"
    if any(char.isspace() for char in query):
        return f"https://duckduckgo.com/lite/?q={quote_plus(query)}"

    candidate = query if "://" in query else f"https://{query}"
    parts = urlsplit(candidate)
    host = (parts.hostname or "").strip(".")
    if parts.scheme not in {"http", "https"} or not host:
        return f"https://duckduckgo.com/lite/?q={quote_plus(query)}"
    # A one-label host is ordinarily a search term, except localhost.
    is_ipv4 = re.fullmatch(r"\d+(?:\.\d+){3}", host) is not None
    if "." not in host and host.lower() != "localhost" and not is_ipv4:
        return f"https://duckduckgo.com/lite/?q={quote_plus(query)}"
    return candidate


async def fetch_page(url: str) -> tuple[str, str]:
    """Fetch a URL and return (final_url, HTML)."""
    global _client
    # The shared client keeps cookies available across page visits.
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            follow_redirects=True,
            timeout=httpx.Timeout(15.0),
            # The system trust store includes enterprise and local roots absent
            # from certifi's bundled store.
            verify=ssl.create_default_context(),
            headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"},
        )
    response = await _client.get(url)
    response.raise_for_status()
    return str(response.url), response.text


async def close_client() -> None:
    """Close the shared client after the application exits."""
    global _client
    if _client is not None and not _client.is_closed:
        await _client.aclose()
    _client = None
