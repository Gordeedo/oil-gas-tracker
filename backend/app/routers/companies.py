from fastapi import APIRouter

from app.companies import COMPANIES

router = APIRouter(prefix="/api/companies", tags=["companies"])


@router.get("")
def list_companies():
    """The 5 tracked companies and which data sources cover each one."""
    return [
        {
            "ticker": c.ticker,
            "name": c.name,
            "exchange": c.exchange,
            "has_stock_data": c.alpha_vantage_symbol is not None,
            "has_sec_filings": c.sec_cik is not None,
        }
        for c in COMPANIES
    ]
