import { useEffect } from "react";
import { useMap } from "react-leaflet";

const PADDING_TOP_LEFT = [40, 40];
const PADDING_BOTTOM_RIGHT = [40, 190];

export default function MapBoundsController({ trip }) {
  const map = useMap();

  useEffect(() => {
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(map.getContainer());
    return () => observer.disconnect();
  }, [map]);

  useEffect(() => {
    if (!trip) return;
    const points = trip.routes.flatMap((route) => route.line.map(([lat, lng]) => [lat, lng]));
    map.fitBounds(points, {
      paddingTopLeft: PADDING_TOP_LEFT,
      paddingBottomRight: PADDING_BOTTOM_RIGHT,
    });
  }, [map, trip]);

  return null;
}
