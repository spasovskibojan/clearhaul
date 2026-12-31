import { Fragment, memo, useMemo } from "react";
import L from "leaflet";
import { CircleMarker, Marker, Polyline, Tooltip } from "react-leaflet";
import { useCheckpointRadius } from "../../hooks/useCheckpointRadius";
import { formatDuration } from "../../utils/format";
import { riskColor } from "../../utils/risk";
import { labelPosition } from "../../utils/routeLine";
import CheckpointDetails from "./CheckpointDetails";

const toLatLngs = (line) => line.map(([lat, lng]) => [lat, lng]);

const placeIcon = (name) => L.divIcon({ className: `place-marker is-${name}`, iconSize: [18, 18] });
const ORIGIN_ICON = placeIcon("origin");
const DESTINATION_ICON = placeIcon("destination");

const routeLabelIcon = (route, isSelected) =>
  L.divIcon({
    className: `route-label ${isSelected ? "is-selected" : ""}`,
    html: `<b>${route.id}</b> ${formatDuration(route.duration_minutes)}`,
    iconSize: null,
  });

function RouteLine({ route, isSelected, checkpointRadius, onSelect }) {
  const eventHandlers = { click: () => onSelect(route.id) };

  return (
    <>
      <Polyline
        positions={toLatLngs(route.line)}
        pathOptions={{ color: isSelected ? "#0b3440" : "#ffffff", weight: isSelected ? 9 : 6 }}
        eventHandlers={eventHandlers}
      />
      {route.segments.map((segment) => (
        <Polyline
          key={segment.start}
          positions={toLatLngs(route.line.slice(segment.start, segment.end + 1))}
          pathOptions={{
            color: riskColor(segment.risk_level),
            weight: isSelected ? 5 : 3,
            opacity: isSelected ? 1 : 0.75,
          }}
          eventHandlers={eventHandlers}
        />
      ))}
      {route.checkpoints.map((checkpoint) => (
        <CircleMarker
          key={checkpoint.mile}
          center={[checkpoint.lat, checkpoint.lng]}
          radius={isSelected ? checkpointRadius : checkpointRadius * 0.6}
          pathOptions={{
            color: isSelected ? "#0b3440" : "#ffffff",
            weight: 1.5,
            fillColor: riskColor(checkpoint.risk_level),
            fillOpacity: 1,
          }}
          eventHandlers={eventHandlers}
        >
          <Tooltip className="checkpoint-tooltip" direction="top" offset={[0, -6]}>
            <CheckpointDetails checkpoint={checkpoint} />
          </Tooltip>
        </CircleMarker>
      ))}
    </>
  );
}

function RoutesLayer({ trip, selectedRouteId, onSelectRoute }) {
  const checkpointRadius = useCheckpointRadius(trip.routes[0].checkpoints);
  const labelPositions = useMemo(
    () => trip.routes.map((route) => labelPosition(route, trip.routes)),
    [trip]
  );
  const drawOrder = trip.routes.toSorted(
    (a, b) => (a.id === selectedRouteId) - (b.id === selectedRouteId)
  );

  return (
    <>
      {drawOrder.map((route) => {
        const isSelected = route.id === selectedRouteId;
        return (
          <Fragment key={`${route.id}-${isSelected}-${trip.departure}-${route.distance_miles}`}>
            <RouteLine
              route={route}
              isSelected={isSelected}
              checkpointRadius={checkpointRadius}
              onSelect={onSelectRoute}
            />
          </Fragment>
        );
      })}
      {trip.routes.map((route, index) => (
        <Marker
          key={route.id}
          position={labelPositions[index]}
          icon={routeLabelIcon(route, route.id === selectedRouteId)}
          title={`Route ${route.id}: ${route.name}`}
          zIndexOffset={route.id === selectedRouteId ? 500 : 0}
          eventHandlers={{ click: () => onSelectRoute(route.id) }}
        />
      ))}
      <Marker position={trip.origin} icon={ORIGIN_ICON} title={trip.origin.label} />
      <Marker position={trip.destination} icon={DESTINATION_ICON} title={trip.destination.label} />
    </>
  );
}

export default memo(RoutesLayer);
