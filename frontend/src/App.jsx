import { useCallback, useEffect, useRef, useState } from "react";
import toast, { Toaster } from "react-hot-toast";
import { getErrorMessage, getFieldErrors, retryWhenBusy } from "./api/client";
import { getHeatmap, planTrip, wakeServer } from "./api/trips";
import Sidebar from "./components/Sidebar";
import TripMap from "./components/Map/TripMap";
import { hoursBetween } from "./utils/format";

const showWaitMessage = (seconds) =>
  toast(`The free weather service is busy. Trying again in ${seconds} s.`, {
    id: "busy",
    duration: seconds * 1000,
  });

export default function App() {
  const [trip, setTrip] = useState(null);
  const [heatmap, setHeatmap] = useState(null);
  const [selectedRouteId, setSelectedRouteId] = useState(null);
  const [focusedCheckpoint, setFocusedCheckpoint] = useState(null);
  const [hour, setHour] = useState(0);
  const [loading, setLoading] = useState(false);
  const [heatmapLoading, setHeatmapLoading] = useState(false);
  const [fieldErrors, setFieldErrors] = useState({});
  const latestTripRef = useRef(null);

  useEffect(() => {
    wakeServer();
  }, []);

  const loadHeatmap = async (plannedTrip, loadWeight) => {
    const isLatest = () => latestTripRef.current === plannedTrip;
    latestTripRef.current = plannedTrip;
    setHeatmap(null);
    setHeatmapLoading(true);
    try {
      const result = await retryWhenBusy(
        () => getHeatmap(plannedTrip, loadWeight),
        showWaitMessage
      );
      if (isLatest()) setHeatmap(result);
    } catch (error) {
      if (isLatest()) toast.error(`Heatmap: ${getErrorMessage(error)}`);
    } finally {
      if (isLatest()) setHeatmapLoading(false);
    }
  };

  const handlePlanTrip = useCallback(async (form) => {
    setLoading(true);
    setFieldErrors({});
    try {
      const planned = await retryWhenBusy(() => planTrip(form), showWaitMessage);
      setTrip({ ...planned, origin: form.origin, destination: form.destination });
      setSelectedRouteId(planned.routes[0].id);
      setFocusedCheckpoint(null);
      setHour(0);
      loadHeatmap(planned, form.loadWeight);
    } catch (error) {
      setFieldErrors(getFieldErrors(error));
      toast.error(getErrorMessage(error));
    } finally {
      setLoading(false);
    }
  }, []);

  const handleSelectRoute = useCallback((routeId) => {
    setSelectedRouteId(routeId);
    setFocusedCheckpoint(null);
  }, []);

  const handleSelectCheckpoint = useCallback(
    (checkpoint) => {
      setFocusedCheckpoint(checkpoint);
      setHour(hoursBetween(trip.departure, checkpoint.eta));
    },
    [trip]
  );

  return (
    <div className="app">
      <Toaster position="top-right" />
      <Sidebar
        trip={trip}
        selectedRouteId={selectedRouteId}
        focusedCheckpoint={focusedCheckpoint}
        loading={loading}
        fieldErrors={fieldErrors}
        onPlanTrip={handlePlanTrip}
        onSelectRoute={handleSelectRoute}
        onSelectCheckpoint={handleSelectCheckpoint}
      />
      <TripMap
        trip={trip}
        heatmap={heatmap}
        heatmapLoading={heatmapLoading}
        selectedRouteId={selectedRouteId}
        focusedCheckpoint={focusedCheckpoint}
        hour={hour}
        onHourChange={setHour}
        onSelectRoute={handleSelectRoute}
      />
    </div>
  );
}
