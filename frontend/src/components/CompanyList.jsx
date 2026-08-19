/**
 * Week 1 placeholder: proves the frontend can reach the backend and render
 * real data. This becomes the company-picker for the Week 3 dashboards.
 */
export default function CompanyList({ companies }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
      {companies.map((company) => (
        <div
          key={company.ticker}
          className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
        >
          <div className="flex items-baseline justify-between">
            <h3 className="text-lg font-semibold text-slate-900">{company.name}</h3>
            <span className="text-sm font-mono text-slate-500">{company.ticker}</span>
          </div>
          <p className="mt-1 text-sm text-slate-500">{company.exchange}</p>
          <div className="mt-3 flex gap-2 text-xs">
            <Badge ok={company.has_stock_data} label="Stock data" />
            <Badge ok={company.has_sec_filings} label="SEC filings" />
          </div>
        </div>
      ))}
    </div>
  );
}

function Badge({ ok, label }) {
  return (
    <span
      className={`rounded-full px-2 py-1 font-medium ${
        ok ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-500"
      }`}
    >
      {ok ? "✓" : "—"} {label}
    </span>
  );
}
