import { useMemo, useState } from "react";
import { MapContainer, TileLayer, ZoomControl } from "react-leaflet";
import ForecastPanel from "../Forecast/ForecastPanel";
import FocusedCheckpoint from "./FocusedCheckpoint";
import HeatmapLayer from "./HeatmapLayer";
import MapBoundsController from "./MapBoundsController";
import RoutesLayer from "./RoutesLayer";
import TruckMarker from "./TruckMarker";

const USA_CENTER = [39.5, -96];
const USA_ZOOM = 5;

export default function TripMap({
  trip,
  heatmap,
  heatmapLoading,
  selectedRouteId,
  focusedCheckpoint,
  hour,
  onHourChange,
  onSelectRoute,
}) {
  const [layerName, setLayerName] = useState("risk");
  const selectedRoute = useMemo(
    () => trip?.routes.find((route) => route.id === selectedRouteId),
    [trip, selectedRouteId]
  );

  return (
    <main className="trip-map">
      <MapContainer center={USA_CENTER} zoom={USA_ZOOM} zoomControl={false} preferCanvas>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors, weather by <a href="https://open-meteo.com/">Open-Meteo</a>'
          url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <ZoomControl position="topright" />
        <MapBoundsController trip={trip} />
        {heatmap && <HeatmapLayer heatmap={heatmap} layerName={layerName} hour={hour} />}
        {trip && (
          <RoutesLayer
            trip={trip}
            selectedRouteId={selectedRouteId}
            onSelectRoute={onSelectRoute}
          />
        )}
        {selectedRoute && <TruckMarker line={selectedRoute.line} hour={hour} />}
        {focusedCheckpoint && <FocusedCheckpoint checkpoint={focusedCheckpoint} />}
      </MapContainer>

      {trip && (
        <ForecastPanel
          departure={trip.departure}
          timezone={trip.timezone}
          heatmap={heatmap}
          loading={heatmapLoading}
          layerName={layerName}
          onLayerChange={setLayerName}
          hour={hour}
          onHourChange={onHourChange}
        />
      )}
    </main>
  );
}
