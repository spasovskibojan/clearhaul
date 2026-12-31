export const RISK_LEVELS = [
  { key: "low", label: "Low", color: "#2f9e6e" },
  { key: "moderate", label: "Moderate", color: "#eebb1f" },
  { key: "high", label: "High", color: "#ee7f1d" },
  { key: "severe", label: "Severe", color: "#d62f2f" },
  { key: "no_travel", label: "No Travel", color: "#6d1a57" },
];

const LEVEL_BY_KEY = Object.fromEntries(RISK_LEVELS.map((level) => [level.key, level]));

export const riskColor = (key) => LEVEL_BY_KEY[key].color;
export const riskLabel = (key) => LEVEL_BY_KEY[key].label;
