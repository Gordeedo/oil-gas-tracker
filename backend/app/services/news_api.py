"""
Thin client for NewsAPI's /v2/everything endpoint.

Unlike Alpha Vantage (stocks) and SEC EDGAR (filings), NewsAPI has no problem
with Saudi Aramco -- it's just searching article text, not looking up a
listed security. So Aramco gets full news coverage even though it has no
stock or filings data in this project.

Free "Developer" tier notes: articles are delayed ~24 hours, and the tier is
meant for development/testing rather than a live production app -- which is
exactly what this project is.
"""
from datetime import datetime

import requests

from app.config import settings

BASE_URL = "https://newsapi.org/v2/everything"


class NewsAPIError(Exception):
    """Raised when NewsAPI returns an error or an unexpected response shape."""


class Article:
    __slots__ = ("title", "source_name", "url", "description", "published_at")

    def __init__(self, title: str, source_name: str, url: str,
                 description: str | None, published_at: datetime):
        self.title = title
        self.source_name = source_name
        self.url = url
        self.description = description
        self.published_at = published_at


def fetch_articles(query: str, page_size: int = 20) -> list[Article]:
    """Fetches recent articles matching `query`, most recent first."""
    params = {
        "q": query,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": page_size,
        "apiKey": settings.newsapi_key,
    }

    try:
        response = requests.get(BASE_URL, params=params, timeout=15)
        payload = response.json()
    except requests.exceptions.RequestException as exc:
        raise NewsAPIError(f"Couldn't reach NewsAPI for query '{query}': {exc}") from exc
    except ValueError as exc:
        raise NewsAPIError(f"NewsAPI returned a non-JSON response for '{query}'") from exc

    if payload.get("status") != "ok":
        # NewsAPI puts the real error message in "message" on failure, e.g.
        # rate limit hit, bad key, or a query the free tier doesn't allow.
        raise NewsAPIError(
            f"NewsAPI rejected the request for '{query}': "
            f"{payload.get('code', 'unknown')} - {payload.get('message', 'no message')}"
        )

    articles = []
    for item in payload.get("articles", []):
        try:
            published_at = datetime.strptime(item["publishedAt"], "%Y-%m-%dT%H:%M:%SZ")
        except (KeyError, ValueError):
            continue
        if not item.get("title") or not item.get("url"):
            continue
        articles.append(
            Article(
                title=item["title"],
                source_name=(item.get("source") or {}).get("name", "Unknown"),
                url=item["url"],
                description=item.get("description"),
                published_at=published_at,
            )
        )
    return articles
