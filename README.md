# Oil & Gas Competitive Intelligence Tracker

Tracks 5 major oil & gas companies — ExxonMobil (XOM), Chevron (CVX), Shell (SHEL),
ConocoPhillips (COP), and Saudi Aramco (2222.SR) — across stock performance, SEC
financial filings, and news, to surface competitive positioning and strategic
divergence.

## Project Status: Week 1 — Foundation & Data Architecture

## Tech Stack

- **Frontend:** React (Vite) + Recharts + TailwindCSS
- **Backend:** Python 3.12 + FastAPI + Uvicorn
- **Database:** PostgreSQL (via Docker)
- **Data sources:**
  - [Alpha Vantage](https://www.alphavantage.co/) — stock price data (free tier: 25 requests/day)
  - [NewsAPI](https://newsapi.org/) — news & announcements (free "Developer" tier)
  - [SEC EDGAR](https://www.sec.gov/edgar/sec-api-documentation) — financial filings, no key required

### A note on Saudi Aramco

Aramco trades only on the Saudi Exchange (Tadawul: 2222.SR). It has no U.S. listing,
is not SEC-registered, and Alpha Vantage does not reliably cover Tadawul. So for
Aramco specifically:

- **Stock data:** not available from Alpha Vantage — flagged as unavailable in the UI.
- **SEC filings:** not applicable — Aramco doesn't file with the SEC.
- **Financials:** sourced manually from Aramco's public IFRS annual report and entered
  as static/manually-updated records, clearly labeled as such in the dashboard.
- **News:** NewsAPI search still works fine (it just searches article text/headlines).

## Prerequisites

- [Python 3.12](https://www.python.org/downloads/) added to PATH
- [Node.js 20+](https://nodejs.org/) (LTS)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (for PostgreSQL)
- Free API keys: [Alpha Vantage](https://www.alphavantage.co/support/#api-key), [NewsAPI](https://newsapi.org/register)

## Getting Started

### 1. Start the database

```bash
docker compose up -d
```

This starts PostgreSQL on `localhost:5432` with a persistent volume.

### 2. Set up environment variables

Copy `.env.example` to `.env` in the project root and fill in your API keys:

```bash
cp .env.example .env
```

### 3. Backend (FastAPI)

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Visit http://localhost:8000/docs for the interactive API docs, or
http://localhost:8000/health to confirm it's running.

### 4. Frontend (React)

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Visit http://localhost:3000.

### 5. Run the first data fetch

With the backend's virtual environment activated:

```bash
cd backend
python scripts/fetch_stock_data.py
```

This pulls daily stock data for XOM, CVX, SHEL, and COP from Alpha Vantage and
stores it in PostgreSQL. Because the free Alpha Vantage tier allows only 25
requests/day, the script fetches one company at a time and logs how many
requests remain.

## Project Structure

```
oil-gas-tracker/
├── docker-compose.yml       # PostgreSQL container
├── .env.example              # API keys & DB connection template
├── backend/
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py           # FastAPI app entrypoint
│   │   ├── config.py         # Settings loaded from .env
│   │   ├── database.py       # SQLAlchemy engine/session
│   │   ├── models.py         # ORM models (Company, StockPrice, ...)
│   │   ├── companies.py      # Static reference data for the 5 companies
│   │   ├── routers/          # API route handlers
│   │   └── services/         # External API clients (Alpha Vantage, etc.)
│   └── scripts/
│       └── fetch_stock_data.py
└── frontend/
    ├── package.json
    └── src/
        ├── App.jsx
        ├── api/client.js
        └── components/
```

## Roadmap

- **Week 1 (this week):** Project scaffolding, API access, first data pipeline.
- **Week 2:** Data processing layer — stock metrics, financial metrics from SEC filings, news metrics.
- **Week 3:** Dashboards — stock performance charts, financial comparisons, news timeline.
- **Week 4:** Competitive positioning scores, UX polish, deployment.
