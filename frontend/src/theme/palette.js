/**
 * Design tokens for every chart in this app, per the dataviz skill's
 * validated default palette (see palette.md). Categorical hues are
 * assigned to companies in a FIXED order and never change based on
 * filtering/sorting -- "XOM is blue" holds true on every dashboard.
 *
 * Validated with scripts/validate_palette.js (light + dark, 5 slots):
 * all hard checks pass; light mode carries a contrast WARN on slots
 * 3-5 (aqua/yellow/magenta), which is why every chart below ships a
 * visible legend + direct value labels rather than relying on color
 * alone (the "relief" the validator requires).
 */

// Categorical, in fixed slot order -- index = assignment order, not display order.
export const CATEGORICAL = [
  { light: "#2a78d6", dark: "#3987e5" }, // slot 1 blue
  { light: "#eb6834", dark: "#d95926" }, // slot 2 orange
  { light: "#1baf7a", dark: "#199e70" }, // slot 3 aqua
  { light: "#eda100", dark: "#c98500" }, // slot 4 yellow
  { light: "#e87ba4", dark: "#d55181" }, // slot 5 magenta
];

// Ticker -> fixed slot index. Matches backend/app/companies.py order.
export const COMPANY_SLOT = {
  XOM: 0,
  CVX: 1,
  SHEL: 2,
  COP: 3,
  "2222.SR": 4,
};

export function companyColor(ticker) {
  const slot = CATEGORICAL[COMPANY_SLOT[ticker] ?? 0];
  return slot.light; // this app only ships a light theme for now
}

// Diverging pair (polarity: sentiment, above/below baseline). Neutral
// midpoint reads as "nothing" -- never a hue.
export const DIVERGING = {
  positive: "#2a78d6", // blue pole
  negative: "#e34948", // red pole
  neutral: "#898781", // gray midpoint (muted ink)
};

// Chart chrome -- gridlines, axes, ink -- from palette.md's light-mode table.
export const CHROME = {
  surface: "#fcfcfb",
  page: "#f9f9f7",
  textPrimary: "#0b0b0b",
  textSecondary: "#52514e",
  textMuted: "#898781",
  gridline: "#e1e0d9",
  baseline: "#c3c2b7",
};
