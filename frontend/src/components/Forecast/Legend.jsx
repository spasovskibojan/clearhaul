import { RISK_LEVELS } from "../../utils/risk";

const rangeText = ({ limits, no_travel_at_limit: noTravelAtLimit }, index) => {
  if (index === 0) return `< ${limits[0]}`;
  if (index === limits.length) return `${noTravelAtLimit ? "≥" : ">"} ${limits.at(-1)}`;
  return `${limits[index - 1]}–${limits[index]}`;
};

export default function Legend({ condition }) {
  return (
    <ul className="legend">
      {RISK_LEVELS.map(({ key, label, color }, index) => (
        <li key={key}>
          <i style={{ background: color }} />
          <span>{label}</span>
          {condition && (
            <small>
              {rangeText(condition, index)} {condition.unit}
            </small>
          )}
        </li>
      ))}
    </ul>
  );
}
