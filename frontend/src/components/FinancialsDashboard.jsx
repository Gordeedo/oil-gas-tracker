import { useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  LabelList,
  PolarAngleAxis,
  PolarGrid,
  PolarRadiusAxis,
  Radar,
  RadarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { compareMetric } from "../api/client";
import { CHROME, companyColor } from "../theme/palette";
import { formatCompactUSD, METRIC_LABELS } from "../utils/format";

// Only metrics every SEC-registered company reliably reports (see README
// for the debt/capex gaps) go in the radar -- including a metric a
// company doesn't have would show as 0, which reads as "reported zero"
// rather than "no data," which would be dishonest.
const RADAR_METRICS = ["revenue", "net_income", "operating_cash_flow"];

export default function FinancialsDashboard({ companies, selectedTickers }) {
  const [metric, setMetric] = useState("revenue");
  const [barRows, setBarRows] = useState([]);
  const [radarRows, setRadarRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [view, setView] = useState("chart");

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);

    Promise.all([
      compareMetric(metric),
      Promise.all(RADAR_METRICS.map((m) => compareMetric(m))),
    ])
      .then(([bar, radarByMetric]) => {
        if (cancelled) return;
        setBarRows(bar.filter((r) => selectedTickers.has(r.ticker)));
        setRadarRows(buildRadarData(radarByMetric, selectedTickers));
      })
      .catch((err) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));

    return () => {
      cancelled = true;
    };
  }, [metric, selectedTickers]);

  const selectedInRadar = companies.filter(
    (c) => selectedTickers.has(c.ticker) && radarRows.some((row) => row[c.ticker] !== undefined)
  );

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">Financial Metrics</h2>
          <p className="text-sm text-slate-500">
            Most recent fiscal year reported to the SEC. Aramco has no SEC data (see README).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <select
            value={metric}
            onChange={(e) => setMetric(e.target.value)}
            className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-700"
          >
            {Object.entries(METRIC_LABELS).map(([key, label]) => (
              <option key={key} value={key}>
                {label}
              </option>
            ))}
          </select>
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

      {loading && <p className="text-slate-500">Loading…</p>}
      {error && <p className="text-red-700">Couldn't load financials: {error}</p>}

      {!loading && !error && (
        <>
          {barRows.length === 0 ? (
            <p className="mb-6 rounded-md bg-slate-100 px-3 py-2 text-sm text-slate-600">
              None of the selected companies have {METRIC_LABELS[metric]} data (see README for
              known SEC data gaps).
            </p>
          ) : view === "chart" ? (
            <div className="mb-6 rounded-lg border border-slate-200 bg-white p-4">
              <ResponsiveContainer width="100%" height={320}>
                <BarChart data={barRows} margin={{ top: 24, right: 16, left: 8, bottom: 8 }}>
                  <CartesianGrid stroke={CHROME.gridline} vertical={false} />
                  <XAxis
                    dataKey="ticker"
                    stroke={CHROME.textMuted}
                    tick={{ fill: CHROME.textMuted, fontSize: 12 }}
                  />
                  <YAxis
                    stroke={CHROME.textMuted}
                    tick={{ fill: CHROME.textMuted, fontSize: 12 }}
                    tickFormatter={formatCompactUSD}
                    width={64}
                  />
                  <Tooltip
                    formatter={(value) => formatCompactUSD(value)}
                    labelFormatter={(ticker) => {
                      const row = barRows.find((r) => r.ticker === ticker);
                      return `${row?.name ?? ticker} (${row?.fiscal_period ?? ""})`;
                    }}
                    contentStyle={{ borderRadius: 8, borderColor: CHROME.gridline }}
                  />
                  <Bar dataKey="value" radius={[4, 4, 0, 0]} maxBarSize={56}>
                    <LabelList
                      dataKey="value"
                      position="top"
                      formatter={formatCompactUSD}
                      style={{ fill: CHROME.textSecondary, fontSize: 12 }}
                    />
                    {barRows.map((row) => (
                      <Cell key={row.ticker} fill={companyColor(row.ticker)} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="mb-6 overflow-hidden rounded-lg border border-slate-200 bg-white">
              <table className="w-full text-sm">
                <thead className="bg-slate-50 text-left text-slate-500">
                  <tr>
                    <th className="px-4 py-2 font-medium">Company</th>
                    <th className="px-4 py-2 font-medium">Fiscal Period</th>
                    <th className="px-4 py-2 font-medium">{METRIC_LABELS[metric]}</th>
                  </tr>
                </thead>
                <tbody className="[font-variant-numeric:tabular-nums]">
                  {barRows.map((row) => (
                    <tr key={row.ticker} className="border-t border-slate-100">
                      <td className="px-4 py-2">
                        <span
                          className="mr-2 inline-block h-2.5 w-2.5 rounded-full align-middle"
                          style={{ backgroundColor: companyColor(row.ticker) }}
                        />
                        {row.ticker}
                      </td>
                      <td className="px-4 py-2">{row.fiscal_period}</td>
                      <td className="px-4 py-2">{formatCompactUSD(row.value)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <div className="rounded-lg border border-slate-200 bg-white p-4">
            <h3 className="mb-1 text-sm font-semibold text-slate-900">
              Financial Profile Comparison
            </h3>
            <p className="mb-3 text-sm text-slate-500">
              Revenue, net income, and operating cash flow, each scaled 0-100 across the
              selected companies (the only three metrics complete for every SEC-registered
              company — see README for debt/capex gaps).
            </p>
            {selectedInRadar.length === 0 ? (
              <p className="text-sm text-slate-500">
                No selected company has complete data for this comparison.
              </p>
            ) : (
              <ResponsiveContainer width="100%" height={340}>
                <RadarChart data={radarRows}>
                  <PolarGrid stroke={CHROME.gridline} />
                  <PolarAngleAxis
                    dataKey="metric"
                    tick={{ fill: CHROME.textSecondary, fontSize: 12 }}
                  />
                  <PolarRadiusAxis
                    domain={[0, 100]}
                    tick={{ fill: CHROME.textMuted, fontSize: 10 }}
                  />
                  <Tooltip contentStyle={{ borderRadius: 8, borderColor: CHROME.gridline }} />
                  <Legend wrapperStyle={{ fontSize: 13 }} />
                  {selectedInRadar.map((c) => (
                    <Radar
                      key={c.ticker}
                      name={c.ticker}
                      dataKey={c.ticker}
                      stroke={companyColor(c.ticker)}
                      fill={companyColor(c.ticker)}
                      fillOpacity={0.1}
                      strokeWidth={2}
                    />
                  ))}
                </RadarChart>
              </ResponsiveContainer>
            )}
          </div>
        </>
      )}
    </div>
  );
}

function buildRadarData(radarByMetric, selectedTickers) {
  return RADAR_METRICS.map((metricName, i) => {
    const rows = radarByMetric[i].filter((r) => selectedTickers.has(r.ticker));
    const values = rows.map((r) => r.value);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const point = { metric: METRIC_LABELS[metricName] };
    for (const row of rows) {
      point[row.ticker] = max === min ? 50 : ((row.value - min) / (max - min)) * 100;
    }
    return point;
  });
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
