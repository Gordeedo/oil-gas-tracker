"""
Week 4's competitive positioning score: a single 0-100 number per company
blending financial health, recent stock performance, and news sentiment --
built from data this project has already collected, not a new data source.

Design choices, made explicit because a scoring formula is easy to make
look more rigorous than it is:

- **Financial health** uses revenue YoY growth and net income YoY growth --
  the two metrics every SEC-registered company in this project reports
  completely (see Week 2's README for why long_term_debt/capex/FCF were
  left out: real gaps in what these companies tag in their SEC filings,
  not something a scoring formula should paper over).
- **Financial health and stock performance** are normalized *relative to
  the peer set being compared* (min-max across whichever companies are
  selected) -- neither has a natural fixed scale, so "best of this group"
  is the honest framing.
- **Sentiment** is rescaled from VADER's fixed [-1, 1] range to [0, 100]
  directly, not min-max normalized -- it already has a meaningful absolute
  scale, and relative-normalizing it would exaggerate small real
  differences (e.g. avg sentiment of 0.05 vs 0.08 both mean "roughly
  neutral," not "one company way ahead of the other").
- **Saudi Aramco is excluded**, not scored with 1 of 3 components. It has
  no SEC financials and no tracked stock data (see README) -- scoring it
  from sentiment alone would silently misrepresent what "positioning"
  means here.
- Weights (financial 35% / stock 35% / sentiment 30%) are a defensible
  starting point, not a validated model -- they're a module constant so
  they're easy to find and adjust.
"""
from dataclasses import dataclass, field

WEIGHTS = {"financial_health": 0.35, "stock_performance": 0.35, "sentiment": 0.30}


@dataclass
class ScoreInputs:
    ticker: str
    name: str
    revenue_latest: float | None = None
    revenue_prior: float | None = None
    net_income_latest: float | None = None
    net_income_prior: float | None = None
    stock_change_pct: float | None = None  # % change over the tracked window
    avg_sentiment: float | None = None  # VADER compound, [-1, 1]


@dataclass
class ScoreResult:
    ticker: str
    name: str
    overall_score: float
    financial_health: float | None
    stock_performance: float | None
    sentiment: float | None
    components_used: list[str] = field(default_factory=list)


def _pct_growth(latest: float | None, prior: float | None) -> float | None:
    if latest is None or prior is None or prior == 0:
        return None
    return ((latest - prior) / abs(prior)) * 100


def _min_max_normalize(values: dict[str, float]) -> dict[str, float]:
    """Maps each value to [0, 100] relative to the min/max of the group."""
    if not values:
        return {}
    lo, hi = min(values.values()), max(values.values())
    if hi == lo:
        return {k: 50.0 for k in values}  # everyone tied -> neutral midpoint
    return {k: (v - lo) / (hi - lo) * 100 for k, v in values.items()}


def compute_scores(inputs: list[ScoreInputs]) -> list[ScoreResult]:
    # Step 1: raw per-company sub-metrics (may be None if data's missing).
    revenue_growth = {i.ticker: _pct_growth(i.revenue_latest, i.revenue_prior) for i in inputs}
    income_growth = {i.ticker: _pct_growth(i.net_income_latest, i.net_income_prior) for i in inputs}

    # Step 2: normalize each sub-metric across the peer group (drop Nones first).
    revenue_norm = _min_max_normalize({k: v for k, v in revenue_growth.items() if v is not None})
    income_norm = _min_max_normalize({k: v for k, v in income_growth.items() if v is not None})
    stock_norm = _min_max_normalize(
        {i.ticker: i.stock_change_pct for i in inputs if i.stock_change_pct is not None}
    )

    results = []
    for i in inputs:
        parts: dict[str, float] = {}
        components_used = []

        fin_pieces = [v for v in (revenue_norm.get(i.ticker), income_norm.get(i.ticker)) if v is not None]
        if fin_pieces:
            parts["financial_health"] = sum(fin_pieces) / len(fin_pieces)
            components_used.append("financial_health")

        if i.ticker in stock_norm:
            parts["stock_performance"] = stock_norm[i.ticker]
            components_used.append("stock_performance")

        if i.avg_sentiment is not None:
            parts["sentiment"] = (i.avg_sentiment + 1) * 50  # [-1,1] -> [0,100]
            components_used.append("sentiment")

        if not parts:
            continue  # nothing to score this company on at all

        # Re-weight across only the components this company actually has,
        # so a missing component doesn't silently drag the score toward 0.
        total_weight = sum(WEIGHTS[c] for c in components_used)
        overall = sum(parts[c] * WEIGHTS[c] for c in components_used) / total_weight

        results.append(
            ScoreResult(
                ticker=i.ticker,
                name=i.name,
                overall_score=round(overall, 1),
                financial_health=round(parts["financial_health"], 1) if "financial_health" in parts else None,
                stock_performance=round(parts["stock_performance"], 1) if "stock_performance" in parts else None,
                sentiment=round(parts["sentiment"], 1) if "sentiment" in parts else None,
                components_used=components_used,
            )
        )

    results.sort(key=lambda r: r.overall_score, reverse=True)
    return results
