import L from "leaflet";
import { Marker } from "react-leaflet";
import { positionAt } from "../../utils/routeLine";

const TRUCK_ICON = L.divIcon({
  className: "truck-marker",
  html: `<svg viewBox="0 0 640 512" width="17" height="17" fill="currentColor" aria-hidden="true"><path d="M48 0C21.500 0 0 21.500 0 48v320c0 26.500 21.500 48 48 48h16a96 96 0 0 0 192 0h128a96 96 0 0 0 192 0h32a32 32 0 0 0 0-64V237.300c0-17-6.700-33.300-18.700-45.300L512 114.700A64 64 0 0 0 466.700 96H416V48c0-26.500-21.500-48-48-48H48zm368 160h50.700l77.300 77.300V256H416v-96zM112 416a48 48 0 1 1 96 0 48 48 0 1 1-96 0zm368-48a48 48 0 1 1 0 96 48 48 0 1 1 0-96z"/></svg>`,
  iconSize: [32, 32],
});

export default function TruckMarker({ line, hour }) {
  const [lat, lng] = positionAt(line, hour * 60);
  return <Marker position={[lat, lng]} icon={TRUCK_ICON} zIndexOffset={1000} interactive={false} />;
}
