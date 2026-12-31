import { useState } from "react";
import { Form } from "react-bootstrap";
import { formatDuration, formatTime } from "../../utils/format";
import { weatherSummary } from "../../utils/weather";
import RiskBadge from "./RiskBadge";

const withRests = (route) =>
  [
    ...route.checkpoints.map((checkpoint) => ({ ...checkpoint, checkpoint, time: checkpoint.eta })),
    ...route.rests.map((rest) => ({ ...rest, isRest: true, time: rest.start })),
  ].sort((a, b) => new Date(a.time) - new Date(b.time));

export default function CheckpointList({ route, focusedCheckpoint, onSelect }) {
  const [onlyRisky, setOnlyRisky] = useState(false);
  const stops = withRests(route).filter(
    (stop) => !onlyRisky || (!stop.isRest && stop.risk_level !== "low")
  );

  return (
    <section className="checkpoints">
      <header>
        <h2>Route {route.id} checkpoints</h2>
        <Form.Check
          type="switch"
          id="only-risky"
          label="Risky only"
          checked={onlyRisky}
          onChange={(e) => setOnlyRisky(e.target.checked)}
        />
      </header>

      {!stops.length && <p className="note">Every checkpoint on this route is low risk.</p>}
      <ol>
        {stops.map((stop) =>
          stop.isRest ? (
            <li key={`rest-${stop.mile}`} className="rest-row">
              <span>{stop.mile} mi</span>
              <span>
                {formatDuration(stop.minutes)} rest from {formatTime(stop.time, stop.timezone)}
              </span>
            </li>
          ) : (
            <li key={stop.mile}>
              <button
                type="button"
                className={focusedCheckpoint === stop.checkpoint ? "is-focused" : ""}
                onClick={() => onSelect(stop.checkpoint)}
              >
                <span>{stop.mile} mi</span>
                <span>
                  <strong>{formatTime(stop.time, stop.timezone)}</strong>
                  <small>
                    {stop.reasons.length ? stop.reasons.join(", ") : weatherSummary(stop.weather)}
                  </small>
                </span>
                <RiskBadge level={stop.risk_level} />
              </button>
            </li>
          )
        )}
      </ol>
    </section>
  );
}
