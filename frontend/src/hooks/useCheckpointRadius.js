import { useState } from "react";
import { useMapEvents } from "react-leaflet";

const MIN_RADIUS = 2.5;
const MAX_RADIUS = 6;
const RADIUS_PER_GAP = 0.3;

/** Shrinks the checkpoints on a zoomed-out map, so neighbors do not overlap. */
export const useCheckpointRadius = ([first, second]) => {
  const [zoom, setZoom] = useState(null);
  const map = useMapEvents({ zoomend: () => setZoom(map.getZoom()) });
  const currentZoom = zoom ?? map.getZoom();

  const gap = map.project(first, currentZoom).distanceTo(map.project(second, currentZoom));
  return Math.min(Math.max(gap * RADIUS_PER_GAP, MIN_RADIUS), MAX_RADIUS);
};
