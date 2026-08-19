#!/usr/bin/env python
"""
Week 1's first data pipeline: pull daily stock bars for every tracked
company that Alpha Vantage covers, and store them in Postgres.

Run from the backend/ directory with the venv activated:

    python scripts/fetch_stock_data.py

Because the free Alpha Vantage tier allows only 25 requests/day total
(shared across every function you call on that key), this script:
  - fetches one company at a time,
  - stops immediately and reports clearly if it hits the rate limit,
  - and prints how many of the 4 stock-tracked companies it managed to fetch,
so you always know where you stand instead of guessing.
"""
import sys
import time
from pathlib import Path

# Allow running this script directly (`python scripts/fetch_stock_data.py`)
# without needing the package installed.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.companies import COMPANIES
from app.database import Base, SessionLocal, engine
from app.models import CompanyModel, StockPrice
from app.services.alpha_vantage import AlphaVantageError, fetch_daily_bars

DELAY_BETWEEN_REQUESTS_SECONDS = 2


def ensure_companies_seeded(db):
    for company in COMPANIES:
        stmt = (
            pg_insert(CompanyModel)
            .values(ticker=company.ticker, name=company.name, exchange=company.exchange)
            .on_conflict_do_nothing(index_elements=["ticker"])
        )
        db.execute(stmt)
    db.commit()


def store_bars(db, ticker: str, bars) -> int:
    stored = 0
    for bar in bars:
        stmt = (
            pg_insert(StockPrice)
            .values(
                ticker=ticker,
                trade_date=bar.trade_date,
                open=bar.open,
                high=bar.high,
                low=bar.low,
                close=bar.close,
                volume=bar.volume,
            )
            .on_conflict_do_update(
                index_elements=["ticker", "trade_date"],
                set_={
                    "open": bar.open,
                    "high": bar.high,
                    "low": bar.low,
                    "close": bar.close,
                    "volume": bar.volume,
                },
            )
        )
        db.execute(stmt)
        stored += 1
    db.commit()
    return stored


def main():
    Base.metadata.create_all(bind=engine)

    trackable = [c for c in COMPANIES if c.alpha_vantage_symbol is not None]
    skipped = [c for c in COMPANIES if c.alpha_vantage_symbol is None]

    print(f"Tracking {len(trackable)} companies via Alpha Vantage: "
          f"{', '.join(c.ticker for c in trackable)}")
    if skipped:
        print(f"Skipping (no stock data source): "
              f"{', '.join(f'{c.ticker} ({c.name})' for c in skipped)}")
    print(f"Free-tier budget: 25 requests/day total. This run uses up to "
          f"{len(trackable)} of them.\n")

    db = SessionLocal()
    ensure_companies_seeded(db)

    succeeded, failed = [], []
    for i, company in enumerate(trackable, start=1):
        print(f"[{i}/{len(trackable)}] Fetching {company.ticker} ({company.name})...")
        try:
            bars = fetch_daily_bars(company.alpha_vantage_symbol)
            count = store_bars(db, company.ticker, bars)
            print(f"    -> stored {count} daily bars "
                  f"({bars[0].trade_date} to {bars[-1].trade_date})")
            succeeded.append(company.ticker)
        except AlphaVantageError as exc:
            print(f"    -> FAILED: {exc}")
            failed.append(company.ticker)
            if "rate limit" in str(exc).lower():
                print("    Stopping early -- no point burning more of today's quota.")
                break
        if i < len(trackable):
            time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)

    db.close()

    print(f"\nDone. Succeeded: {succeeded or 'none'}. Failed: {failed or 'none'}.")


if __name__ == "__main__":
    main()
