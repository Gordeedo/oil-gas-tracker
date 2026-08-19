import { useEffect, useState } from "react";
import { getCompanies } from "./api/client";
import CompanyFilter from "./components/CompanyFilter";
import StockDashboard from "./components/StockDashboard";
import FinancialsDashboard from "./components/FinancialsDashboard";
import NewsDashboard from "./components/NewsDashboard";
import PositioningDashboard from "./components/PositioningDashboard";

const TABS = [
  { key: "stock", label: "Stock Performance" },
  { key: "financials", label: "Financials" },
  { key: "news", label: "News & Sentiment" },
  { key: "positioning", label: "Positioning" },
];

export default function App() {
  const [companies, setCompanies] = useState([]);
  const [status, setStatus] = useState("loading"); // "loading" | "ok" | "error"
  const [errorMessage, setErrorMessage] = useState("");
  const [selected, setSelected] = useState(new Set());
  const [activeTab, setActiveTab] = useState("stock");

  useEffect(() => {
    getCompanies()
      .then((data) => {
        setCompanies(data);
        setSelected(new Set(data.map((c) => c.ticker)));
        setStatus("ok");
      })
      .catch((err) => {
        setErrorMessage(err.message);
        setStatus("error");
      });
  }, []);

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-6xl px-4 py-6">
          <h1 className="text-2xl font-bold text-slate-900">
            Oil & Gas Competitive Intelligence Tracker
          </h1>
          <p className="mt-1 text-slate-500">
            Stock performance, SEC financials, and news across XOM, CVX, SHEL, COP, and Saudi
            Aramco.
          </p>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">
        {status === "loading" && <p className="text-slate-500">Loading companies…</p>}

        {status === "error" && (
          <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-red-800">
            <p className="font-medium">Couldn't reach the backend.</p>
            <p className="mt-1 text-sm">{errorMessage}</p>
            <p className="mt-2 text-sm">
              Make sure the FastAPI server is running:{" "}
              <code>uvicorn app.main:app --reload --port 8000</code>
            </p>
          </div>
        )}

        {status === "ok" && (
          <>
            <div className="mb-4">
              <CompanyFilter companies={companies} selected={selected} onChange={setSelected} />
            </div>

            <div className="mb-6 border-b border-slate-200">
              <nav className="-mb-px flex gap-6">
                {TABS.map((tab) => (
                  <button
                    key={tab.key}
                    type="button"
                    onClick={() => setActiveTab(tab.key)}
                    className={`border-b-2 px-1 pb-3 text-sm font-medium transition ${
                      activeTab === tab.key
                        ? "border-slate-900 text-slate-900"
                        : "border-transparent text-slate-500 hover:text-slate-700"
                    }`}
                  >
                    {tab.label}
                  </button>
                ))}
              </nav>
            </div>

            {activeTab === "stock" && (
              <StockDashboard companies={companies} selectedTickers={selected} />
            )}
            {activeTab === "financials" && (
              <FinancialsDashboard companies={companies} selectedTickers={selected} />
            )}
            {activeTab === "news" && (
              <NewsDashboard companies={companies} selectedTickers={selected} />
            )}
            {activeTab === "positioning" && (
              <PositioningDashboard companies={companies} selectedTickers={selected} />
            )}
          </>
        )}
      </main>
    </div>
  );
}
