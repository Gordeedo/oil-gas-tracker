from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.companies import get_company
from app.database import get_db
from app.models import StockPrice
from app.schemas import StockPriceOut

router = APIRouter(prefix="/api/stocks", tags=["stocks"])


@router.get("/{ticker}", response_model=list[StockPriceOut])
def get_stock_prices(ticker: str, db: Session = Depends(get_db)):
    """
    Stored daily OHLCV bars for one company, most recent first.

    Returns 404 if the ticker isn't one of the 5 tracked companies, and an
    empty list (not an error) if it's tracked but no data has been fetched
    yet -- run `python scripts/fetch_stock_data.py` to populate it.
    """
    company = get_company(ticker)
    if company is None:
        raise HTTPException(status_code=404, detail=f"Unknown ticker '{ticker}'")

    if company.alpha_vantage_symbol is None:
        raise HTTPException(
            status_code=422,
            detail=f"{company.name} has no stock data source configured (see README).",
        )

    rows = db.scalars(
        select(StockPrice)
        .where(StockPrice.ticker == ticker.upper())
        .order_by(StockPrice.trade_date.desc())
    ).all()
    return rows
