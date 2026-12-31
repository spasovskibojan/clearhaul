import { formatDateTime, formatDuration, formatMiles } from "../../utils/format";
import { RISK_LEVELS } from "../../utils/risk";
import RiskBadge from "./RiskBadge";

export default function RouteCard({ route, isRecommended, isSelected, onSelect }) {
  const restMinutes = route.duration_minutes - route.driving_minutes;
  const levelsOnRoute = RISK_LEVELS.filter(({ key }) => route.miles_by_level[key] > 0);

  return (
    <button
      type="button"
      role="radio"
      aria-checked={isSelected}
      className={`route-card ${isSelected ? "is-selected" : ""}`}
      onClick={() => onSelect(route.id)}
    >
      <span className="route-card-title">
        <b className="route-letter">{route.id}</b>
        <strong>{route.name}</strong>
        {isRecommended && <span className="recommended-tag">Recommended</span>}
      </span>

      <span className="route-card-facts">
        <strong>{formatDuration(route.duration_minutes)}</strong>
        <span>{formatMiles(route.distance_miles)}</span>
        <span>Average risk {route.average_risk.toFixed(2)} of 4</span>
      </span>
      <span className="route-card-detail">
        Arrives {formatDateTime(route.arrival, route.arrival_timezone)}
        {restMinutes > 0 && `, with ${formatDuration(restMinutes)} of rest`}
      </span>

      <span className="risk-bar" aria-hidden="true">
        {levelsOnRoute.map(({ key, color }) => (
          <i key={key} style={{ background: color, flexGrow: route.miles_by_level[key] }} />
        ))}
      </span>
      <span className="risk-miles">
        {levelsOnRoute.map(({ key }) => (
          <span key={key}>
            <RiskBadge level={key} /> {formatMiles(route.miles_by_level[key])}
          </span>
        ))}
      </span>
    </button>
  );
}
