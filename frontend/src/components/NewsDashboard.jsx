import { useEffect, useMemo, useState } from "react";
import { getNews } from "../api/client";
import { companyColor, DIVERGING } from "../theme/palette";
import { formatDate } from "../utils/format";

const POSITIVE_THRESHOLD = 0.05;
const NEGATIVE_THRESHOLD = -0.05;

function sentimentLabel(score) {
  if (score === null || score === undefined) return "Unscored";
  if (score >= POSITIVE_THRESHOLD) return "Positive";
  if (score <= NEGATIVE_THRESHOLD) return "Negative";
  return "Neutral";
}

function sentimentColor(score) {
  if (score === null || score === undefined) return DIVERGING.neutral;
  if (score >= POSITIVE_THRESHOLD) return DIVERGING.positive;
  if (score <= NEGATIVE_THRESHOLD) return DIVERGING.negative;
  return DIVERGING.neutral;
}

export default function NewsDashboard({ companies, selectedTickers }) {
  const selected = companies.filter((c) => selectedTickers.has(c.ticker));
  const [byTicker, setByTicker] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    Promise.all(selected.map((c) => getNews(c.ticker).then((res) => [c.ticker, res])))
      .then((entries) => !cancelled && setByTicker(Object.fromEntries(entries)))
      .catch((err) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedTickers]);

  const timeline = useMemo(() => {
    const rows = [];
    for (const [ticker, data] of Object.entries(byTicker)) {
      for (const article of data.articles ?? []) {
        rows.push({ ...article, ticker });
      }
    }
    return rows.sort((a, b) => new Date(b.published_at) - new Date(a.published_at));
  }, [byTicker]);

  return (
    <div>
      <div className="mb-4">
        <h2 className="text-lg font-semibold text-slate-900">News & Sentiment</h2>
        <p className="text-sm text-slate-500">
          Recent coverage per company, scored with a local sentiment model (VADER).
        </p>
      </div>

      {loading && <p className="text-slate-500">Loading…</p>}
      {error && <p className="text-red-700">Couldn't load news: {error}</p>}

      {!loading && !error && (
        <>
          <div className="mb-6 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {selected.map((c) => {
              const data = byTicker[c.ticker];
              const avg = data?.average_sentiment ?? null;
              // Diverging bar centered at 0: bar extends left (red) or
              // right (blue) of a fixed center line, per dataviz's rule
              // for ordered-scale/polarity data.
              const pct = avg === null ? 0 : Math.min(Math.abs(avg), 1) * 50;
              return (
                <div key={c.ticker} className="rounded-lg border border-slate-200 bg-white p-3">
                  <div className="mb-1 flex items-center justify-between text-sm">
                    <span className="flex items-center gap-1.5 font-medium text-slate-900">
                      <span
                        className="inline-block h-2.5 w-2.5 rounded-full"
                        style={{ backgroundColor: companyColor(c.ticker) }}
                      />
                      {c.ticker}
                    </span>
                    <span className="text-slate-500">{data?.article_count ?? 0} articles</span>
                  </div>
                  <div className="relative h-2 w-full rounded-full bg-slate-100">
                    <div
                      className="absolute top-0 h-2 w-px bg-slate-300"
                      style={{ left: "50%" }}
                    />
                    {avg !== null && (
                      <div
                        className="absolute top-0 h-2 rounded-full"
                        style={{
                          left: avg >= 0 ? "50%" : `${50 - pct}%`,
                          width: `${pct}%`,
                          backgroundColor: sentimentColor(avg),
                        }}
                      />
                    )}
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    Avg. sentiment: {avg === null ? "—" : avg.toFixed(2)} (
                    {sentimentLabel(avg)})
                  </p>
                </div>
              );
            })}
          </div>

          <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
            {timeline.length === 0 ? (
              <p className="p-4 text-sm text-slate-500">No articles found for this selection.</p>
            ) : (
              <ul className="divide-y divide-slate-100">
                {timeline.map((article) => (
                  <li key={article.url} className="flex items-start gap-3 px-4 py-3">
                    <span
                      className="mt-1.5 inline-block h-2.5 w-2.5 shrink-0 rounded-full"
                      style={{ backgroundColor: companyColor(article.ticker) }}
                      title={article.ticker}
                    />
                    <div className="min-w-0 flex-1">
                      <a
                        href={article.url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-sm font-medium text-slate-900 hover:underline"
                      >
                        {article.title}
                      </a>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {article.ticker} · {article.source_name} ·{" "}
                        {formatDate(article.published_at)}
                      </p>
                    </div>
                    <span
                      className="shrink-0 rounded-full px-2 py-1 text-xs font-medium text-white"
                      style={{ backgroundColor: sentimentColor(article.sentiment_score) }}
                    >
                      {sentimentLabel(article.sentiment_score)}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
    </div>
  );
}
