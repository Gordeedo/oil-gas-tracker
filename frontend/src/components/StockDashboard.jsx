import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { getStockPrices } from "../api/client";
import { CHROME, companyColor } from "../theme/palette";
import { formatDate, formatPercent } from "../utils/format";

/** Rebase a series to 100 at its first point, so companies at very
 * different price levels (e.g. $70 vs $150/share) are comparable on one
 * axis -- per dataviz's "index to a common base" rule for mixed-scale
 * trend lines, instead of a misleading dual/raw axis. */
function indexSeries(points) {
  if (points.length === 0) return [];
  const base = points[0].close;
  return points.map((p) => ({ ...p, indexed: (p.close / base) * 100 }));
}

export default function StockDashboard({ companies, selectedTickers }) {
  const trackable = companies.filter((c) => c.has_stock_data);
  const selectedTrackable = trackable.filter((c) => selectedTickers.has(c.ticker));
  const selectedUntrackable = companies.filter(
    (c) => selectedTickers.has(c.ticker) && !c.has_stock_data
  );

  const [seriesByTicker, setSeriesByTicker] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [mode, setMode] = useState("indexed"); // "indexed" | "raw"
  const [view, setView] = useState("chart"); // "chart" | "table"

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    Promise.all(
      selectedTrackable.map((c) =>
        getStockPrices(c.ticker).then((rows) => [
          c.ticker,
          indexSeries([...rows].reverse()), // API returns newest-first; chart wants oldest-first
        ])
      )
    )
      .then((entries) => {
        if (cancelled) return;
        setSeriesByTicker(Object.fromEntries(entries));
      })
      .catch((err) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedTickers]);

  const chartData = useMemo(() => {
    const dateSet = new Set();
    Object.values(seriesByTicker).forEach((points) =>
      points.forEach((p) => dateSet.add(p.trade_date))
    );
    const dates = [...dateSet].sort();
    const valueKey = mode === "indexed" ? "indexed" : "close";
    return dates.map((date) => {
      const row = { date };
      for (const [ticker, points] of Object.entries(seriesByTicker)) {
        const point = points.find((p) => p.trade_date === date);
        if (point) row[ticker] = point[valueKey];
      }
      return row;
    });
  }, [seriesByTicker, mode]);

  const summaryRows = useMemo(() => {
    return Object.entries(seriesByTicker).map(([ticker, points]) => {
      if (points.length === 0) return { ticker, first: null, last: null, change: null };
      const first = points[0].close;
      const last = points[points.length - 1].close;
      return { ticker, first, last, change: ((last - first) / first) * 100 };
    });
  }, [seriesByTicker]);

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Stock Performance</h2>
          <p className="text-sm text-slate-500">
            Daily close price, last 100 trading days (Alpha Vantage).
          </p>
        </div>
        <div className="flex gap-2">
          <ToggleGroup
            options={[
              { value: "indexed", label: "Indexed (=100)" },
              { value: "raw", label: "Price ($)" },
            ]}
            value={mode}
            onChange={setMode}
          />
          <ToggleGroup
            options={[
              { value: "chart", label: "Chart" },
              { value: "table", label: "Table" },
            ]}
            value={view}
            onChange={setView}
          />
        </div>
      </div>

      {selectedUntrackable.length > 0 && (
        <p className="mb-4 rounded-md bg-slate-100 px-3 py-2 text-sm text-slate-600">
          No stock data for {selectedUntrackable.map((c) => c.name).join(", ")} — not
          covered by our stock data source (see README).
        </p>
      )}

      {loading && <p className="text-slate-500">Loading…</p>}
      {error && <p className="text-red-700">Couldn't load stock data: {error}</p>}

      {!loading && !error && selectedTrackable.length === 0 && (
        <p className="text-slate-500">Select at least one company with stock data.</p>
      )}

      {!loading && !error && selectedTrackable.length > 0 && view === "chart" && (
        <div className="rounded-lg border border-slate-200 bg-white p-4">
          <ResponsiveContainer width="100%" height={380}>
            <LineChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
              <CartesianGrid stroke={CHROME.gridline} strokeDasharray="0" vertical={false} />
              <XAxis
                dataKey="date"
                tickFormatter={formatDate}
                stroke={CHROME.textMuted}
                tick={{ fill: CHROME.textMuted, fontSize: 12 }}
                minTickGap={40}
              />
              <YAxis
                stroke={CHROME.textMuted}
                tick={{ fill: CHROME.textMuted, fontSize: 12 }}
                width={64}
                domain={["auto", "auto"]}
                tickFormatter={(v) => (mode === "indexed" ? v.toFixed(0) : `$${v.toFixed(0)}`)}
              />
              <Tooltip
                labelFormatter={formatDate}
                formatter={(value, name) => [
                  mode === "indexed" ? value.toFixed(1) : `$${value.toFixed(2)}`,
                  name,
                ]}
                contentStyle={{ borderRadius: 8, borderColor: CHROME.gridline }}
              />
              <Legend wrapperStyle={{ fontSize: 13 }} />
              {selectedTrackable.map((c) => (
                <Line
                  key={c.ticker}
                  type="monotone"
                  dataKey={c.ticker}
                  name={c.ticker}
                  stroke={companyColor(c.ticker)}
                  strokeWidth={2}
                  dot={false}
                  connectNulls
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {!loading && !error && selectedTrackable.length > 0 && view === "table" && (
        <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-left text-slate-500">
              <tr>
                <th className="px-4 py-2 font-medium">Company</th>
                <th className="px-4 py-2 font-medium">Period Start</th>
                <th className="px-4 py-2 font-medium">Latest Close</th>
                <th className="px-4 py-2 font-medium">Change</th>
              </tr>
            </thead>
            <tbody className="[font-variant-numeric:tabular-nums]">
              {summaryRows.map((row) => (
                <tr key={row.ticker} className="border-t border-slate-100">
                  <td className="px-4 py-2">
                    <span
                      className="mr-2 inline-block h-2.5 w-2.5 rounded-full align-middle"
                      style={{ backgroundColor: companyColor(row.ticker) }}
                    />
                    {row.ticker}
                  </td>
                  <td className="px-4 py-2">
                    {row.first !== null ? `$${row.first.toFixed(2)}` : "—"}
                  </td>
                  <td className="px-4 py-2">
                    {row.last !== null ? `$${row.last.toFixed(2)}` : "—"}
                  </td>
                  <td
                    className={`px-4 py-2 font-medium ${
                      row.change > 0
                        ? "text-emerald-700"
                        : row.change < 0
                        ? "text-red-700"
                        : "text-slate-500"
                    }`}
                  >
                    {formatPercent(row.change)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function ToggleGroup({ options, value, onChange }) {
  return (
    <div className="inline-flex rounded-md border border-slate-300 bg-white p-0.5 text-sm">
      {options.map((opt) => (
        <button
          key={opt.value}
          type="button"
          onClick={() => onChange(opt.value)}
          className={`rounded px-3 py-1 transition ${
            value === opt.value ? "bg-slate-900 text-white" : "text-slate-600 hover:bg-slate-100"
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}
