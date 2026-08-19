import { companyColor } from "../theme/palette";

/**
 * The one shared filter row, per dataviz's interaction rules: "one row,
 * above the charts... every chart re-renders against the same slice."
 * Standard HTML checkboxes, not a custom chart control.
 */
export default function CompanyFilter({ companies, selected, onChange }) {
  function toggle(ticker) {
    const next = new Set(selected);
    if (next.has(ticker)) {
      if (next.size === 1) return; // keep at least one company selected
      next.delete(ticker);
    } else {
      next.add(ticker);
    }
    onChange(next);
  }

  return (
    <div className="flex flex-wrap items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-3">
      <span className="mr-1 text-sm font-medium text-slate-500">Companies:</span>
      {companies.map((company) => {
        const isOn = selected.has(company.ticker);
        return (
          <button
            key={company.ticker}
            type="button"
            onClick={() => toggle(company.ticker)}
            aria-pressed={isOn}
            className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm transition ${
              isOn
                ? "border-transparent text-white"
                : "border-slate-300 bg-white text-slate-500 hover:border-slate-400"
            }`}
            style={isOn ? { backgroundColor: companyColor(company.ticker) } : undefined}
          >
            <span>{company.ticker}</span>
          </button>
        );
      })}
    </div>
  );
}
