"""
Static reference data for the 5 companies this tracker covers.

This is deliberately plain Python (not a DB table) for Week 1 — it's the
kind of thing that's easier to reason about as code while the data model is
still taking shape. It can move into the database later if it needs to
support user-editable metadata.

CIK numbers are SEC EDGAR's "Central Index Key" identifiers, verified
against https://www.sec.gov/edgar/browse/?CIK=<cik> for each company.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Company:
    ticker: str
    name: str
    exchange: str
    # None means "not available from this source" -- see README for why.
    alpha_vantage_symbol: str | None
    sec_cik: str | None  # zero-padded to 10 digits, SEC EDGAR's expected format


COMPANIES: list[Company] = [
    Company(
        ticker="XOM",
        name="ExxonMobil",
        exchange="NYSE",
        alpha_vantage_symbol="XOM",
        sec_cik="0000034088",
    ),
    Company(
        ticker="CVX",
        name="Chevron",
        exchange="NYSE",
        alpha_vantage_symbol="CVX",
        sec_cik="0000093410",
    ),
    Company(
        ticker="SHEL",
        name="Shell plc",
        exchange="NYSE",
        alpha_vantage_symbol="SHEL",
        sec_cik="0001306965",
    ),
    Company(
        ticker="COP",
        name="ConocoPhillips",
        exchange="NYSE",
        alpha_vantage_symbol="COP",
        sec_cik="0001163165",
    ),
    Company(
        ticker="2222.SR",
        name="Saudi Aramco",
        exchange="Tadawul (Saudi Exchange)",
        # Not covered by Alpha Vantage and not SEC-registered -- see README.
        # Financials for Aramco are entered manually from its public annual report.
        alpha_vantage_symbol=None,
        sec_cik=None,
    ),
]


def get_company(ticker: str) -> Company | None:
    for company in COMPANIES:
        if company.ticker.upper() == ticker.upper():
            return company
    return None
