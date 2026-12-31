import { useEffect, useState } from "react";
import { Button, Form, Spinner } from "react-bootstrap";
import { FontAwesomeIcon } from "@fortawesome/react-fontawesome";
import { faPause, faPlay } from "@fortawesome/free-solid-svg-icons";
import { addHours, formatDateTime } from "../../utils/format";
import Legend from "./Legend";

const FORECAST_HOURS = 48;
const HOUR_STEP = 0.25;
const PLAYBACK_HOURS_PER_SECOND = 3;
const TICKS = [0, 12, 24, 36, 48];
const LAYERS = [
  { name: "risk", label: "Risk" },
  { name: "wind", label: "Wind" },
  { name: "rain", label: "Rain" },
  { name: "snow", label: "Snow" },
];

export default function ForecastPanel({
  departure,
  timezone,
  heatmap,
  loading,
  layerName,
  onLayerChange,
  hour,
  onHourChange,
}) {
  const [playing, setPlaying] = useState(false);
  const isAtEnd = hour >= FORECAST_HOURS;
  const isPlaying = playing && !isAtEnd;
  const shownTime = addHours(departure, Math.round(hour / HOUR_STEP) * HOUR_STEP);

  useEffect(() => {
    if (!isPlaying) return;
    let frameId;
    let previousTime = performance.now();
    const advance = (time) => {
      const elapsedHours = ((time - previousTime) / 1000) * PLAYBACK_HOURS_PER_SECOND;
      previousTime = time;
      onHourChange((prevHour) => Math.min(prevHour + elapsedHours, FORECAST_HOURS));
      frameId = requestAnimationFrame(advance);
    };
    frameId = requestAnimationFrame(advance);
    return () => cancelAnimationFrame(frameId);
  }, [isPlaying, onHourChange]);

  const handlePlayClick = () => {
    if (isAtEnd) onHourChange(0);
    setPlaying(!isPlaying);
  };

  const handleSliderChange = (e) => {
    setPlaying(false);
    onHourChange(Number(e.target.value));
  };

  return (
    <section className="forecast-panel" aria-label="Weather forecast">
      <header>
        <div className="forecast-time">
          <strong>+{Math.round(hour)} h</strong>
          <span>{formatDateTime(shownTime, timezone)}</span>
          {loading && <Spinner size="sm" aria-label="Loading the heatmap" />}
        </div>
        <div className="btn-group btn-group-sm" role="group" aria-label="Heatmap layer">
          {LAYERS.map(({ name, label }) => (
            <Button
              key={name}
              variant={layerName === name ? "primary" : "outline-primary"}
              aria-pressed={layerName === name}
              onClick={() => onLayerChange(name)}
            >
              {label}
            </Button>
          ))}
        </div>
      </header>

      <div className="forecast-slider">
        <Button
          className="play-button"
          onClick={handlePlayClick}
          disabled={!heatmap}
          aria-label={isPlaying ? "Pause the forecast" : "Play the forecast"}
        >
          <FontAwesomeIcon icon={isPlaying ? faPause : faPlay} />
        </Button>
        <div>
          <Form.Range
            min={0}
            max={FORECAST_HOURS}
            step={HOUR_STEP}
            value={Math.min(hour, FORECAST_HOURS)}
            onChange={handleSliderChange}
            aria-label="Hours after departure"
            aria-valuetext={formatDateTime(shownTime, timezone)}
          />
          <div className="forecast-ticks" aria-hidden="true">
            {TICKS.map((tick) => (
              <span key={tick}>{tick} h</span>
            ))}
          </div>
        </div>
      </div>

      <Legend condition={heatmap?.conditions[layerName]} />
    </section>
  );
}
