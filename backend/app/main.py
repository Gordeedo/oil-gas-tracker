from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import companies, financials, health, news, positioning, stocks

# Auto-create tables on startup for now. Week 2+ should switch to Alembic
# migrations once the schema starts changing more often.
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Oil & Gas Competitive Intelligence Tracker API",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(companies.router)
app.include_router(stocks.router)
app.include_router(financials.router)
app.include_router(news.router)
app.include_router(positioning.router)


@app.get("/")
def root():
    return {"message": "Oil & Gas Competitive Intelligence Tracker API — see /docs"}
