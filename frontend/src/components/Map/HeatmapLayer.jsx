import { useEffect, useMemo } from "react";
import L from "leaflet";
import { Pane, useMap } from "react-leaflet";
import { createRaster, drawFrame, severitiesAt } from "../../utils/heatmap";

const PANE = "heatmap";
const PANE_Z_INDEX = 350;

function HeatmapCanvas({ heatmap, layerName, hour }) {
  const map = useMap();
  const raster = useMemo(() => createRaster(heatmap), [heatmap]);
  const canvas = useMemo(() => {
    const element = document.createElement("canvas");
    element.width = raster.width;
    element.height = raster.height;
    return element;
  }, [raster]);

  useEffect(() => {
    // SVGOverlay places any DOM element on the map, so Leaflet scales the canvas on zoom.
    const overlay = L.svgOverlay(canvas, raster.bounds, { pane: PANE }).addTo(map);
    return () => overlay.remove();
  }, [map, canvas, raster]);

  useEffect(() => {
    const severities = severitiesAt(
      heatmap.layers[layerName],
      Math.min(hour, heatmap.hours),
      heatmap.conditions[layerName]?.limits
    );
    drawFrame(canvas.getContext("2d"), raster, severities);
  }, [canvas, raster, heatmap, layerName, hour]);

  return null;
}

export default function HeatmapLayer(props) {
  return (
    <Pane name={PANE} style={{ zIndex: PANE_Z_INDEX, pointerEvents: "none" }}>
      <HeatmapCanvas {...props} />
    </Pane>
  );
}
