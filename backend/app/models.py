"""
Week 1 data model. Deliberately minimal -- Week 2 ("Data Processing & Core
Analysis") is where these get fleshed out with derived/computed metrics.
"""
from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class CompanyModel(Base):
    __tablename__ = "companies"

    ticker: Mapped[str] = mapped_column(String(16), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    exchange: Mapped[str] = mapped_column(String(64), nullable=False)

    stock_prices: Mapped[list["StockPrice"]] = relationship(back_populates="company")
    financial_metrics: Mapped[list["FinancialMetric"]] = relationship(
        back_populates="company"
    )
    news_articles: Mapped[list["NewsArticle"]] = relationship(back_populates="company")


class StockPrice(Base):
    """Daily OHLCV bar for one company, from Alpha Vantage's TIME_SERIES_DAILY."""

    __tablename__ = "stock_prices"
    __table_args__ = (UniqueConstraint("ticker", "trade_date", name="uq_ticker_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(ForeignKey("companies.ticker"), nullable=False)
    trade_date: Mapped[date] = mapped_column(Date, nullable=False)
    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[int] = mapped_column(Integer, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    company: Mapped["CompanyModel"] = relationship(back_populates="stock_prices")


class FinancialMetric(Base):
    """
    A single reported financial figure for a company/fiscal year, e.g.
    ("XOM", "2024-FY", "revenue", 339_247_000_000, "SEC EDGAR (us-gaap:Revenues)").

    Populated from SEC EDGAR's XBRL "company concept" API by
    app/services/sec_edgar.py -- see scripts/fetch_financials.py. `source`
    records exactly which XBRL taxonomy:tag produced the value (or
    "computed" for derived metrics like free_cash_flow), so a surprising
    number can always be traced back to where it came from.
    """

    __tablename__ = "financial_metrics"
    __table_args__ = (
        UniqueConstraint(
            "ticker", "fiscal_period", "metric_name", name="uq_ticker_period_metric"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(ForeignKey("companies.ticker"), nullable=False)
    fiscal_period: Mapped[str] = mapped_column(String(16), nullable=False)  # e.g. "2024-FY"
    metric_name: Mapped[str] = mapped_column(String(64), nullable=False)  # e.g. "revenue"
    value: Mapped[float] = mapped_column(Float, nullable=False)
    source: Mapped[str] = mapped_column(String(128), nullable=False)  # "SEC EDGAR (...)" / "computed" / "manual"
    reported_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    company: Mapped["CompanyModel"] = relationship(back_populates="financial_metrics")


class NewsArticle(Base):
    """A news article surfaced by NewsAPI (or manually added) about a company."""

    __tablename__ = "news_articles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticker: Mapped[str] = mapped_column(ForeignKey("companies.ticker"), nullable=False)
    title: Mapped[str] = mapped_column(String(512), nullable=False)
    source_name: Mapped[str] = mapped_column(String(128), nullable=False)
    url: Mapped[str] = mapped_column(String(1024), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(String(2048), nullable=True)
    published_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    # VADER compound score in [-1.0, 1.0]; see app/services/sentiment.py
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    fetched_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    company: Mapped["CompanyModel"] = relationship(back_populates="news_articles")
