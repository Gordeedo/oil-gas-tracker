"""
Client for SEC EDGAR's XBRL "company concept" API.

Every fact a company reports in its financial statements is tagged with a
standardized XBRL concept name from a taxonomy (US GAAP for domestic filers
like XOM/CVX/COP, IFRS for foreign private issuers like Shell, which files a
20-F instead of a 10-K). Different companies -- and even the same company in
different taxonomies -- use different concept names for what a human would
call "the same line item." There's no single canonical tag for "revenue"
that works across every filer.

This module handles that by trying a short list of known-good candidate tags
per metric (verified against real SEC data while building this) and using
whichever one the company actually reports. If none of the candidates exist
for a given company, that metric is simply skipped for them -- logged
clearly rather than silently producing a wrong number. See README for the
one known gap: Shell's capital expenditures aren't tagged under any of the
standard IFRS concept names we tried, likely a company-specific extension
tag, so it's not extracted for SHEL. This kind of gap is normal when working
with real-world XBRL data; a production system would eventually want SEC's
paid Financial Statement Data Sets or a commercial provider to close it.

Docs: https://www.sec.gov/edgar/sec-api-documentation
"""
from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import date, datetime

import requests

from app.config import settings

BASE_URL = "https://data.sec.gov/api/xbrl/companyconcept"
DELAY_BETWEEN_REQUESTS_SECONDS = 0.15  # polite spacing; SEC allows up to ~10 req/sec
ANNUAL_FORMS = {"10-K", "10-K/A", "20-F", "20-F/A"}


class SECEdgarError(Exception):
    """Raised for anything other than a clean 200 or 404 from SEC EDGAR."""


@dataclass
class MetricPoint:
    fiscal_year: int
    value: float
    reported_date: date  # end of the fiscal period, not the filing date
    taxonomy_tag: str  # e.g. "us-gaap:Revenues", for traceability


# metric_name -> ordered list of (taxonomy, tag) candidates to try.
# First one that returns data for a given company wins.
METRIC_TAG_CANDIDATES: dict[str, list[tuple[str, str]]] = {
    "revenue": [
        ("us-gaap", "Revenues"),
        ("us-gaap", "RevenueFromContractWithCustomerExcludingAssessedTax"),
        ("ifrs-full", "Revenue"),
    ],
    "net_income": [
        ("us-gaap", "NetIncomeLoss"),
        ("ifrs-full", "ProfitLoss"),
    ],
    "long_term_debt": [
        ("us-gaap", "LongTermDebtNoncurrent"),
        ("ifrs-full", "Borrowings"),
    ],
    "capital_expenditures": [
        ("us-gaap", "PaymentsToAcquirePropertyPlantAndEquipment"),
        # No verified IFRS candidate for Shell -- see module docstring.
    ],
    "operating_cash_flow": [
        ("us-gaap", "NetCashProvidedByUsedInOperatingActivities"),
        ("ifrs-full", "CashFlowsFromUsedInOperatingActivities"),
    ],
}


def _fetch_concept_raw(cik: str, taxonomy: str, tag: str) -> dict | None:
    """Returns the raw JSON for one (taxonomy, tag), or None if this company
    doesn't report that tag (404 -- a normal, expected outcome, not an error)."""
    url = f"{BASE_URL}/CIK{cik}/{taxonomy}/{tag}.json"
    headers = {"User-Agent": settings.sec_edgar_user_agent}
    try:
        response = requests.get(url, headers=headers, timeout=15)
    except requests.exceptions.RequestException as exc:
        raise SECEdgarError(f"Couldn't reach SEC EDGAR for {taxonomy}:{tag}: {exc}") from exc

    if response.status_code == 404:
        return None
    if response.status_code != 200:
        raise SECEdgarError(
            f"SEC EDGAR returned HTTP {response.status_code} for {taxonomy}:{tag}"
        )
    return response.json()


def _annual_points_from_raw(raw: dict) -> list[MetricPoint]:
    """
    Picks one value per fiscal year from a company-concept response.

    A single concept response contains every filing that ever mentioned this
    figure, including later filings that repeat prior years as comparatives.
    For each fiscal year we keep the entry filed soonest after the period
    ended -- that's the company's *original* report of that year, not a
    later restatement or comparative repeat.
    """
    entries = raw.get("units", {}).get("USD", [])
    best_by_year: dict[int, tuple[int, MetricPoint]] = {}  # year -> (days_to_file, point)

    for entry in entries:
        if entry.get("form") not in ANNUAL_FORMS or entry.get("fp") != "FY":
            continue
        try:
            end = datetime.strptime(entry["end"], "%Y-%m-%d").date()
            filed = datetime.strptime(entry["filed"], "%Y-%m-%d").date()
        except (KeyError, ValueError):
            continue

        days_to_file = (filed - end).days
        if days_to_file < 0:
            continue  # malformed; filed before period ended

        year = end.year
        point = MetricPoint(
            fiscal_year=year,
            value=float(entry["val"]),
            reported_date=end,
            taxonomy_tag="",  # filled in by the caller, which knows the tag
        )
        if year not in best_by_year or days_to_file < best_by_year[year][0]:
            best_by_year[year] = (days_to_file, point)

    return [point for _, point in best_by_year.values()]


STALE_DATA_CUTOFF_YEARS = 6  # see fetch_metric_series docstring


def fetch_metric_series(cik: str, metric_name: str, years: int = 4) -> list[MetricPoint]:
    """
    Fetches up to `years` most recent annual values for one metric, trying
    each candidate tag in order until one returns data.

    Real-world gotcha this guards against: a candidate tag can return data
    that exists but is old, because the company simply stopped using that
    specific XBRL concept in later filings (discovered while building this --
    both XOM and CVX have no us-gaap:LongTermDebtNoncurrent entries after
    FY2017, most likely because the 2018 lease-accounting standard change
    (ASU 842) prompted many filers to restructure how debt/lease liabilities
    are broken out on the balance sheet). Returning that stale data as if it
    were current would be actively misleading sitting next to this decade's
    revenue/income figures, so any tag whose newest datapoint is more than
    STALE_DATA_CUTOFF_YEARS old is treated the same as "not reported" and
    skipped, rather than silently returned.
    """
    candidates = METRIC_TAG_CANDIDATES.get(metric_name)
    if not candidates:
        raise SECEdgarError(f"No known XBRL tags configured for metric '{metric_name}'")

    current_year = datetime.now().year

    for taxonomy, tag in candidates:
        raw = _fetch_concept_raw(cik, taxonomy, tag)
        time.sleep(DELAY_BETWEEN_REQUESTS_SECONDS)
        if raw is None:
            continue  # this company doesn't use this tag -- try the next candidate

        points = _annual_points_from_raw(raw)
        if not points:
            continue

        points.sort(key=lambda p: p.fiscal_year, reverse=True)
        if points[0].fiscal_year < current_year - STALE_DATA_CUTOFF_YEARS:
            continue  # this tag exists but hasn't been used recently -- try the next candidate

        for point in points:
            point.taxonomy_tag = f"{taxonomy}:{tag}"
        return points[:years]

    return []  # none of the candidate tags exist (or are current) for this company
