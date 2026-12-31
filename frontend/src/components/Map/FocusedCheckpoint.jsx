import { useEffect } from "react";
import { Popup, useMap } from "react-leaflet";
import CheckpointDetails from "./CheckpointDetails";

const MIN_FOCUS_ZOOM = 8;
const FLY_SECONDS = 0.8;

export default function FocusedCheckpoint({ checkpoint }) {
  const map = useMap();
  const { lat, lng } = checkpoint;

  useEffect(() => {
    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    map.flyTo([lat, lng], Math.max(map.getZoom(), MIN_FOCUS_ZOOM), {
      animate: !reducedMotion,
      duration: FLY_SECONDS,
    });
  }, [map, lat, lng]);

  return (
    <Popup key={`${lat},${lng}`} position={[lat, lng]} autoPan={false} offset={[0, -8]}>
      <CheckpointDetails checkpoint={checkpoint} />
    </Popup>
  );
}
