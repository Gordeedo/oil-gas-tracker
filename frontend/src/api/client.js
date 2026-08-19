// In dev, Vite's proxy (vite.config.js) forwards "/api" to localhost:8000, so
// no env var is needed. In production there's no dev server to proxy through,
// so the deployed frontend needs the real backend URL -- set VITE_API_BASE_URL
// in Vercel's project settings (e.g. "https://your-app.onrender.com/api").
const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api";

async function request(path) {
  const response = await fetch(`${BASE_URL}${path}`);
  if (!response.ok) {
    const body = await response.text();
    throw new Error(`${response.status} ${response.statusText}: ${body}`);
  }
  return response.json();
}

export function getCompanies() {
  return request("/companies");
}

export function getStockPrices(ticker) {
  return request(`/stocks/${encodeURIComponent(ticker)}`);
}

export function getFinancials(ticker) {
  return request(`/financials/${encodeURIComponent(ticker)}`);
}

export function compareMetric(metricName) {
  return request(`/financials/compare/${encodeURIComponent(metricName)}`);
}

export function getNews(ticker) {
  return request(`/news/${encodeURIComponent(ticker)}`);
}

export function getPositioningScores() {
  return request("/positioning-score");
}
