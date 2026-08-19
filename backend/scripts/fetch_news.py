#!/usr/bin/env python
"""
Week 2's news pipeline: pull recent articles for all 5 tracked companies
(yes, including Saudi Aramco -- NewsAPI just searches text, it doesn't care
that Aramco has no US stock listing), score each one's sentiment with VADER,
and store everything in Postgres.

Run from the backend/ directory with the venv activated:

    python scripts/fetch_news.py

The free NewsAPI "Developer" tier allows up to 100 requests/day, so this
script's 5 requests (one per company) barely register.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.companies import COMPANIES
from app.database import Base, SessionLocal, engine
from app.models import CompanyModel, NewsArticle
from app.services.news_api import NewsAPIError, fetch_articles
from app.services.sentiment import score_text

ARTICLES_PER_COMPANY = 20


def ensure_companies_seeded(db):
    for company in COMPANIES:
        stmt = (
            pg_insert(CompanyModel)
            .values(ticker=company.ticker, name=company.name, exchange=company.exchange)
            .on_conflict_do_nothing(index_elements=["ticker"])
        )
        db.execute(stmt)
    db.commit()


def store_articles(db, ticker: str, articles) -> int:
    stored = 0
    for article in articles:
        sentiment = score_text(article.title, article.description)
        stmt = (
            pg_insert(NewsArticle)
            .values(
                ticker=ticker,
                title=article.title,
                source_name=article.source_name,
                url=article.url,
                description=article.description,
                published_at=article.published_at,
                sentiment_score=sentiment,
            )
            # url is globally unique -- if we've already stored this exact
            # article (possibly found for a different company query), leave
            # it alone rather than erroring.
            .on_conflict_do_nothing(index_elements=["url"])
        )
        result = db.execute(stmt)
        stored += result.rowcount
    db.commit()
    return stored


def main():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    ensure_companies_seeded(db)

    print(f"Fetching news for all {len(COMPANIES)} companies "
          f"(up to {ARTICLES_PER_COMPANY} articles each)\n")

    total_stored = 0
    for company in COMPANIES:
        print(f"[{company.ticker}] Searching for \"{company.name}\"...")
        try:
            articles = fetch_articles(company.name, page_size=ARTICLES_PER_COMPANY)
        except NewsAPIError as exc:
            print(f"    -> FAILED: {exc}")
            continue

        stored = store_articles(db, company.ticker, articles)
        total_stored += stored
        print(f"    -> found {len(articles)} articles, stored {stored} new")

    db.close()
    print(f"\nDone. {total_stored} new articles stored across all companies.")


if __name__ == "__main__":
    main()
