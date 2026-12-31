import { memo } from "react";
import { Alert } from "react-bootstrap";
import CheckpointList from "./Routes/CheckpointList";
import RouteCard from "./Routes/RouteCard";
import TripForm from "./Trip/TripForm";

function Sidebar({
  trip,
  selectedRouteId,
  focusedCheckpoint,
  loading,
  fieldErrors,
  onPlanTrip,
  onSelectRoute,
  onSelectCheckpoint,
}) {
  const selectedRoute = trip?.routes.find((route) => route.id === selectedRouteId);
  const recommendedId = trip?.recommendation.route_id;

  return (
    <aside className="sidebar">
      <header className="brand">
        <img src="/favicon.svg" alt="" width="32" height="32" />
        <div>
          <h1>ClearHaul</h1>
          <p>Weather-aware truck routing</p>
        </div>
      </header>

      <TripForm loading={loading} fieldErrors={fieldErrors} onPlanTrip={onPlanTrip} />

      {trip && (
        <div className={loading ? "results is-stale" : "results"} aria-busy={loading}>
          <Alert variant={recommendedId ? "success" : "danger"} className="recommendation">
            <strong>
              {recommendedId ? `Take Route ${recommendedId}` : "Do not depart at this time"}
            </strong>
            <span>{trip.recommendation.reason}</span>
          </Alert>

          {trip.routing_profile === "car" && (
            <p className="note">
              Truck routing is not available for this trip, so these routes ignore bridge heights
              and weight limits. Check them before driving.
            </p>
          )}

          <div className="route-cards" role="radiogroup" aria-label="Route options">
            {trip.routes.map((route) => (
              <RouteCard
                key={route.id}
                route={route}
                isRecommended={route.id === recommendedId}
                isSelected={route.id === selectedRouteId}
                onSelect={onSelectRoute}
              />
            ))}
          </div>

          <CheckpointList
            route={selectedRoute}
            focusedCheckpoint={focusedCheckpoint}
            onSelect={onSelectCheckpoint}
          />
        </div>
      )}
    </aside>
  );
}

export default memo(Sidebar);
