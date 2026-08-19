"""
Thin client for Alpha Vantage's TIME_SERIES_DAILY endpoint.

Important: the free tier is capped at 25 requests/day (as of 2026 -- older
tutorials that say 500/day are out of date). This client doesn't try to be
clever about tracking your daily quota across process restarts; that's what
scripts/fetch_stock_data.py's logging is for. It just makes one call and
raises a clear error if Alpha Vantage's response indicates you're
rate-limited, rather than silently returning bad data.
"""
from datetime import date

import requests

from app.config import settings

BASE_URL = "https://www.alphavantage.co/query"


class AlphaVantageError(Exception):
    """Raised when Alpha Vantage returns an error, rate-limit notice, or
    unexpected shape instead of the data we asked for."""


class DailyBar:
    __slots__ = ("trade_date", "open", "high", "low", "close", "volume")

    def __init__(self, trade_date: date, open_: float, high: float, low: float,
                 close: float, volume: int):
        self.trade_date = trade_date
        self.open = open_
        self.high = high
        self.low = low
        self.close = close
        self.volume = volume


def fetch_daily_bars(symbol: str, outputsize: str = "compact") -> list[DailyBar]:
    """
    Fetch daily OHLCV bars for `symbol`.

    outputsize="compact" (default) returns the last ~100 trading days, which
    is enough for Week 1 and uses the same 1 request as "full" would.
    """
    params = {
        "function": "TIME_SERIES_DAILY",
        "symbol": symbol,
        "outputsize": outputsize,
        "apikey": settings.alpha_vantage_api_key,
    }

    try:
        response = requests.get(BASE_URL, params=params, timeout=15)
        response.raise_for_status()
        payload = response.json()
    except requests.exceptions.RequestException as exc:
        raise AlphaVantageError(
            f"Couldn't reach Alpha Vantage for '{symbol}': {exc}"
        ) from exc

    # Alpha Vantage returns HTTP 200 even for rate limits/errors -- the only
    # signal is which key shows up in the JSON body.
    if "Note" in payload:
        raise AlphaVantageError(
            f"Alpha Vantage rate limit hit: {payload['Note']}"
        )
    if "Information" in payload:
        raise AlphaVantageError(
            f"Alpha Vantage rejected the request: {payload['Information']}"
        )
    if "Error Message" in payload:
        raise AlphaVantageError(
            f"Alpha Vantage error for symbol '{symbol}': {payload['Error Message']}"
        )

    series = payload.get("Time Series (Daily)")
    if series is None:
        raise AlphaVantageError(
            f"Unexpected Alpha Vantage response shape for '{symbol}': {list(payload.keys())}"
        )

    bars = []
    for date_str, values in series.items():
        bars.append(
            DailyBar(
                trade_date=date.fromisoformat(date_str),
                open_=float(values["1. open"]),
                high=float(values["2. high"]),
                low=float(values["3. low"]),
                close=float(values["4. close"]),
                volume=int(values["5. volume"]),
            )
        )
    bars.sort(key=lambda bar: bar.trade_date)
    return bars
