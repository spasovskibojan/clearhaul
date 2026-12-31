import { formatDateTime } from "../../utils/format";
import { weatherSummary } from "../../utils/weather";
import RiskBadge from "../Routes/RiskBadge";

export default function CheckpointDetails({ checkpoint }) {
  return (
    <div className="checkpoint-details">
      <strong>Mile {checkpoint.mile}</strong> <RiskBadge level={checkpoint.risk_level} />
      <div>{formatDateTime(checkpoint.eta, checkpoint.timezone)}</div>
      <div>{weatherSummary(checkpoint.weather)}</div>
      <div>gusts {checkpoint.weather.gust} mph</div>
      {checkpoint.reasons.map((reason) => (
        <div key={reason} className="reason">
          {reason}
        </div>
      ))}
    </div>
  );
}
