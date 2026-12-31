import { riskColor, riskLabel } from "../../utils/risk";

export default function RiskBadge({ level }) {
  return (
    <span className="risk-badge">
      <i style={{ background: riskColor(level) }} />
      {riskLabel(level)}
    </span>
  );
}
