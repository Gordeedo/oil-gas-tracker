"""Pydantic schemas for API request/response bodies."""
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class CompanyOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticker: str
    name: str
    exchange: str


class StockPriceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ticker: str
    trade_date: date
    open: float
    high: float
    low: float
    close: float
    volume: int
