from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.companies import COMPANIES, get_company
from app.database import get_db
from app.models import FinancialMetric

router = APIRouter(prefix="/api/financials", tags=["financials"])


@router.get("/{ticker}")
def get_financials(ticker: str, db: Session = Depends(get_db)):
    """All stored financial metrics for one company, most recent period first."""
    company = get_company(ticker)
    if company is None:
        raise HTTPException(status_code=404, detail=f"Unknown ticker '{ticker}'")

    rows = db.scalars(
        select(FinancialMetric)
        .where(FinancialMetric.ticker == ticker.upper())
        .order_by(FinancialMetric.fiscal_period.desc(), FinancialMetric.metric_name)
    ).all()
    return [
        {
            "fiscal_period": r.fiscal_period,
            "metric_name": r.metric_name,
            "value": r.value,
            "source": r.source,
            "reported_date": r.reported_date,
        }
        for r in rows
    ]


@router.get("/compare/{metric_name}")
def compare_metric(metric_name: str, db: Session = Depends(get_db)):
    """
    The most recent value of one metric across every company that has it --
    the basic building block for Week 3's comparison charts. Companies
    without that metric (e.g. Aramco has no SEC data at all, and Shell has
    no capital_expenditures -- see README) are simply omitted rather than
    shown as zero, since zero would be misleading.
    """
    results = []
    for company in COMPANIES:
        latest = db.scalars(
            select(FinancialMetric)
            .where(
                FinancialMetric.ticker == company.ticker,
                FinancialMetric.metric_name == metric_name,
            )
            .order_by(FinancialMetric.fiscal_period.desc())
            .limit(1)
        ).first()
        if latest is not None:
            results.append(
                {
                    "ticker": company.ticker,
                    "name": company.name,
                    "fiscal_period": latest.fiscal_period,
                    "value": latest.value,
                }
            )
    return sorted(results, key=lambda r: r["value"], reverse=True)
