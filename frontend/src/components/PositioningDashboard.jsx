import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  LabelList,
  Tooltip,
  XAxis,
  YAxis,
  ResponsiveContainer,
} from "recharts";
import { companyColor, CHROME } from "../theme/palette";
import { getPositioningScores } from "../api/client";

const COMPONENT_LABELS = {
  financial_health: "Financial Health",
  stock_performance: "Stock Performance",
  sentiment: "News Sentiment",
};

export default function PositioningDashboard({ companies, selectedTickers }) {
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    getPositioningScores()
      .then((data) => !cancelled && setRows(data))
      .catch((err) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, []);

  const filtered = rows.filter((r) => selectedTickers.has(r.ticker));
  const aramcoSelected = companies.some(
    (c) => c.ticker === "2222.SR" && selectedTickers.has(c.ticker)
  );

  return (
    <div>
      <div className="mb-4">
        <h2 className="text-lg font-semibold text-slate-900">Competitive Positioning</h2>
        <p className="text-sm text-slate-500">
          A blended 0-100 score: financial health (35%) + stock performance (35%) + news
          sentiment (30%). Missing components re-weight the rest rather than count as zero.
        </p>
      </div>

      {aramcoSelected && (
        <p className="mb-4 rounded-md bg-slate-100 px-3 py-2 text-sm text-slate-600">
          Saudi Aramco is excluded from scoring — no SEC financials or tracked stock data
          are available for it (see README).
        </p>
      )}

      {loading && <p className="text-slate-500">Loading…</p>}
      {error && <p className="text-red-700">Couldn't load positioning scores: {error}</p>}

      {!loading && !error && filtered.length === 0 && (
        <p className="text-slate-500">
          No selected company has enough data to be scored. Try selecting XOM, CVX, SHEL, or
          COP.
        </p>
      )}

      {!loading && !error && filtered.length > 0 && (
        <>
          <div className="mb-6 rounded-lg border border-slate-200 bg-white p-4">
            <ResponsiveContainer width="100%" height={Math.max(200, filtered.length * 70)}>
              <BarChart
                data={filtered}
                layout="vertical"
                margin={{ top: 8, right: 40, left: 8, bottom: 8 }}
              >
                <CartesianGrid stroke={CHROME.gridline} horizontal={false} />
                <XAxis
                  type="number"
                  domain={[0, 100]}
                  stroke={CHROME.textMuted}
                  tick={{ fill: CHROME.textMuted, fontSize: 12 }}
                />
                <YAxis
                  type="category"
                  dataKey="ticker"
                  width={56}
                  stroke={CHROME.textMuted}
                  tick={{ fill: CHROME.textPrimary, fontSize: 13, fontWeight: 500 }}
                />
                <Tooltip
                  formatter={(value) => value.toFixed(1)}
                  labelFormatter={(ticker) => filtered.find((r) => r.ticker === ticker)?.name}
                  contentStyle={{ borderRadius: 8, borderColor: CHROME.gridline }}
                />
                <Bar dataKey="overall_score" radius={[0, 4, 4, 0]} maxBarSize={28}>
                  <LabelList
                    dataKey="overall_score"
                    position="right"
                    formatter={(v) => v.toFixed(1)}
                    style={{ fill: CHROME.textSecondary, fontSize: 12 }}
                  />
                  {filtered.map((row) => (
                    <Cell key={row.ticker} fill={companyColor(row.ticker)} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-slate-500">
                <tr>
                  <th className="px-4 py-2 font-medium">Company</th>
                  <th className="px-4 py-2 font-medium">Overall</th>
                  <th className="px-4 py-2 font-medium">Financial Health</th>
                  <th className="px-4 py-2 font-medium">Stock Performance</th>
                  <th className="px-4 py-2 font-medium">News Sentiment</th>
                </tr>
              </thead>
              <tbody className="[font-variant-numeric:tabular-nums]">
                {filtered.map((row) => (
                  <tr key={row.ticker} className="border-t border-slate-100">
                    <td className="px-4 py-2">
                      <span
                        className="mr-2 inline-block h-2.5 w-2.5 rounded-full align-middle"
                        style={{ backgroundColor: companyColor(row.ticker) }}
                      />
                      {row.ticker}
                    </td>
                    <td className="px-4 py-2 font-semibold text-slate-900">
                      {row.overall_score.toFixed(1)}
                    </td>
                    {["financial_health", "stock_performance", "sentiment"].map((key) => (
                      <td key={key} className="px-4 py-2 text-slate-600">
                        {row[key] === null ? (
                          <span className="text-slate-400" title="Not enough data">
                            not scored
                          </span>
                        ) : (
                          row[key].toFixed(1)
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}
