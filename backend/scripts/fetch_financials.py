#!/usr/bin/env python
"""
Week 2's financial data pipeline: pull annual figures (revenue, net income,
long-term debt, capital expenditures, operating cash flow) from SEC EDGAR's
XBRL API for every SEC-registered company, derive free cash flow from them,
and store it all in Postgres.

Run from the backend/ directory with the venv activated:

    python scripts/fetch_financials.py

Unlike Alpha Vantage, SEC EDGAR has no daily request cap that matters here --
this makes roughly 5 metrics x up to 2 candidate tags x 4 companies small
requests, comfortably under SEC's ~10 requests/second guidance (see
app/services/sec_edgar.py for the politeness delay between calls).

Saudi Aramco is skipped entirely -- it doesn't file with the SEC (see
README). Shell's capital_expenditures (and therefore free_cash_flow) is
skipped too -- see the sec_edgar.py module docstring for why.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.companies import COMPANIES
from app.database import Base, SessionLocal, engine
from app.models import FinancialMetric
from app.services.sec_edgar import METRIC_TAG_CANDIDATES, SECEdgarError, fetch_metric_series

METRICS_TO_FETCH = list(METRIC_TAG_CANDIDATES.keys())


def upsert_metric(db, ticker: str, fiscal_period: str, metric_name: str,
                   value: float, source: str, reported_date) -> None:
    stmt = (
        pg_insert(FinancialMetric)
        .values(
            ticker=ticker,
            fiscal_period=fiscal_period,
            metric_name=metric_name,
            value=value,
            source=source,
            reported_date=reported_date,
        )
        .on_conflict_do_update(
            index_elements=["ticker", "fiscal_period", "metric_name"],
            set_={"value": value, "source": source, "reported_date": reported_date},
        )
    )
    db.execute(stmt)


def compute_and_store_fcf(db, ticker: str) -> int:
    """free_cash_flow = operating_cash_flow - capital_expenditures, for every
    fiscal_period where this company has both. Returns how many were stored."""
    rows = db.execute(
        FinancialMetric.__table__.select().where(
            FinancialMetric.ticker == ticker,
            FinancialMetric.metric_name.in_(["operating_cash_flow", "capital_expenditures"]),
        )
    ).all()

    by_period: dict[str, dict[str, float]] = {}
    reported_dates: dict[str, object] = {}
    for row in rows:
        by_period.setdefault(row.fiscal_period, {})[row.metric_name] = row.value
        reported_dates[row.fiscal_period] = row.reported_date

    stored = 0
    for period, values in by_period.items():
        if "operating_cash_flow" in values and "capital_expenditures" in values:
            fcf = values["operating_cash_flow"] - values["capital_expenditures"]
            upsert_metric(
                db, ticker, period, "free_cash_flow", fcf, "computed", reported_dates[period]
            )
            stored += 1
    return stored


def main():
    Base.metadata.create_all(bind=engine)

    trackable = [c for c in COMPANIES if c.sec_cik is not None]
    skipped = [c for c in COMPANIES if c.sec_cik is None]

    print(f"Pulling financials for {len(trackable)} SEC-registered companies: "
          f"{', '.join(c.ticker for c in trackable)}")
    if skipped:
        print(f"Skipping (not SEC-registered): "
              f"{', '.join(f'{c.ticker} ({c.name})' for c in skipped)}")
    print(f"Metrics: {', '.join(METRICS_TO_FETCH)}\n")

    db = SessionLocal()

    for company in trackable:
        print(f"--- {company.ticker} ({company.name}) ---")
        for metric_name in METRICS_TO_FETCH:
            try:
                points = fetch_metric_series(company.sec_cik, metric_name)
            except SECEdgarError as exc:
                print(f"  {metric_name}: FAILED - {exc}")
                continue

            if not points:
                print(f"  {metric_name}: not reported by this company under any known tag, skipping")
                continue

            for point in points:
                fiscal_period = f"{point.fiscal_year}-FY"
                upsert_metric(
                    db, company.ticker, fiscal_period, metric_name,
                    point.value, f"SEC EDGAR ({point.taxonomy_tag})", point.reported_date,
                )
            db.commit()
            years = ", ".join(str(p.fiscal_year) for p in points)
            print(f"  {metric_name}: stored {len(points)} year(s) ({years}) "
                  f"via {points[0].taxonomy_tag}")

        fcf_count = compute_and_store_fcf(db, company.ticker)
        db.commit()
        print(f"  free_cash_flow: computed and stored {fcf_count} year(s)")

    db.close()
    print("\nDone.")


if __name__ == "__main__":
    main()
