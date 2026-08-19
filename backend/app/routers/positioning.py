from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.companies import COMPANIES
from app.database import get_db
from app.models import FinancialMetric, NewsArticle, StockPrice
from app.services.positioning_score import ScoreInputs, compute_scores

router = APIRouter(prefix="/api/positioning-score", tags=["positioning"])

# Aramco is deliberately excluded here -- see positioning_score.py docstring.
SCORABLE_TICKERS = [c.ticker for c in COMPANIES if c.sec_cik is not None]


def _latest_two_fiscal_years(db: Session, ticker: str, metric_name: str) -> tuple[float | None, float | None]:
    rows = db.scalars(
        select(FinancialMetric)
        .where(FinancialMetric.ticker == ticker, FinancialMetric.metric_name == metric_name)
        .order_by(FinancialMetric.fiscal_period.desc())
        .limit(2)
    ).all()
    latest = rows[0].value if len(rows) >= 1 else None
    prior = rows[1].value if len(rows) >= 2 else None
    return latest, prior


def _stock_change_pct(db: Session, ticker: str) -> float | None:
    rows = db.scalars(
        select(StockPrice).where(StockPrice.ticker == ticker).order_by(StockPrice.trade_date)
    ).all()
    if len(rows) < 2:
        return None
    first, last = rows[0].close, rows[-1].close
    if first == 0:
        return None
    return ((last - first) / first) * 100


def _avg_sentiment(db: Session, ticker: str) -> float | None:
    avg = db.scalar(
        select(func.avg(NewsArticle.sentiment_score)).where(
            NewsArticle.ticker == ticker, NewsArticle.sentiment_score.is_not(None)
        )
    )
    return float(avg) if avg is not None else None


@router.get("")
def get_positioning_scores(db: Session = Depends(get_db)):
    """
    Ranked competitive positioning scores. See positioning_score.py for the
    full methodology -- this endpoint is just the data-fetching glue.
    """
    inputs = []
    for ticker in SCORABLE_TICKERS:
        company = next(c for c in COMPANIES if c.ticker == ticker)
        revenue_latest, revenue_prior = _latest_two_fiscal_years(db, ticker, "revenue")
        income_latest, income_prior = _latest_two_fiscal_years(db, ticker, "net_income")
        inputs.append(
            ScoreInputs(
                ticker=ticker,
                name=company.name,
                revenue_latest=revenue_latest,
                revenue_prior=revenue_prior,
                net_income_latest=income_latest,
                net_income_prior=income_prior,
                stock_change_pct=_stock_change_pct(db, ticker),
                avg_sentiment=_avg_sentiment(db, ticker),
            )
        )

    results = compute_scores(inputs)
    return [
        {
            "ticker": r.ticker,
            "name": r.name,
            "overall_score": r.overall_score,
            "financial_health": r.financial_health,
            "stock_performance": r.stock_performance,
            "sentiment": r.sentiment,
            "components_used": r.components_used,
        }
        for r in results
    ]
