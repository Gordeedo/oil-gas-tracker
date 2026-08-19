from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.companies import get_company
from app.database import get_db
from app.models import NewsArticle

router = APIRouter(prefix="/api/news", tags=["news"])


@router.get("/{ticker}")
def get_news(ticker: str, db: Session = Depends(get_db)):
    """Stored news articles for one company, most recent first, plus a
    simple average sentiment score across all of them."""
    company = get_company(ticker)
    if company is None:
        raise HTTPException(status_code=404, detail=f"Unknown ticker '{ticker}'")

    rows = db.scalars(
        select(NewsArticle)
        .where(NewsArticle.ticker == ticker.upper())
        .order_by(NewsArticle.published_at.desc())
    ).all()

    scored = [r.sentiment_score for r in rows if r.sentiment_score is not None]
    average_sentiment = sum(scored) / len(scored) if scored else None

    return {
        "ticker": ticker.upper(),
        "article_count": len(rows),
        "average_sentiment": average_sentiment,
        "articles": [
            {
                "title": r.title,
                "source_name": r.source_name,
                "url": r.url,
                "description": r.description,
                "published_at": r.published_at,
                "sentiment_score": r.sentiment_score,
            }
            for r in rows
        ],
    }
