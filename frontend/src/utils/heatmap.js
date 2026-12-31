const PIXELS_PER_CELL = 12;
const MAX_CANVAS_SIDE = 720;
const CORNERS = 4;
const MAX_SEVERITY = 5;
const COLORS_PER_LEVEL = 50;
const LAST_COLOR = MAX_SEVERITY * COLORS_PER_LEVEL;

export const COLOR_STOPS = [
  { severity: 0, rgba: [47, 158, 110, 0.12] },
  { severity: 0.5, rgba: [104, 186, 92, 0.38] },
  { severity: 1, rgba: [238, 187, 31, 0.6] },
  { severity: 2, rgba: [238, 127, 29, 0.7] },
  { severity: 3, rgba: [214, 47, 47, 0.76] },
  { severity: 4, rgba: [109, 26, 87, 0.82] },
  { severity: 5, rgba: [66, 12, 52, 0.86] },
];

const lerp = (start, end, fraction) => start + (end - start) * fraction;

export const severityOf = (value, limits) => {
  const level = limits.filter((limit) => value >= limit).length;
  const lower = level ? limits[level - 1] : 0;
  const upper = limits[level] ?? limits.at(-1) * 1.5;
  return level + Math.min((value - lower) / (upper - lower), 0.99);
};

const colorAt = (severity) => {
  const end = Math.max(
    COLOR_STOPS.findIndex((stop) => stop.severity >= severity),
    1
  );
  const from = COLOR_STOPS[end - 1];
  const to = COLOR_STOPS[end];
  const fraction = (severity - from.severity) / (to.severity - from.severity);
  return from.rgba.map((channel, i) => lerp(channel, to.rgba[i], fraction));
};

const COLOR_TABLE = Float32Array.from(
  { length: (LAST_COLOR + 1) * 4 },
  (_, i) => colorAt(Math.floor(i / 4) / COLORS_PER_LEVEL)[i % 4]
);

const toMercator = (lat) => Math.log(Math.tan(Math.PI / 4 + (lat * Math.PI) / 360));
const fromMercator = (y) => (Math.atan(Math.exp(y)) * 360) / Math.PI - 90;

/**
 * Prepares everything that does not change with time: for each pixel, which grid
 * cells surround it, how much each one counts, and how visible the pixel is.
 * A frame then only mixes numbers.
 */
export const createRaster = ({ step, cells, visibility }) => {
  const rows = cells.map(([row]) => row);
  const cols = cells.map(([, col]) => col);
  const south = Math.min(...rows) - 1;
  const north = Math.max(...rows) + 1;
  const west = Math.min(...cols) - 1;
  const east = Math.max(...cols) + 1;

  const scale = Math.min(PIXELS_PER_CELL, MAX_CANVAS_SIDE / Math.max(east - west, north - south));
  const width = Math.max(Math.round((east - west) * scale), 2);
  const height = Math.max(Math.round((north - south) * scale), 2);
  const cellIndex = new Map(cells.map(([row, col], index) => [`${row}:${col}`, index]));

  const top = toMercator(north * step);
  const bottom = toMercator(south * step);
  const indexes = new Uint16Array(width * height * CORNERS);
  const weights = new Float32Array(width * height * CORNERS);
  const opacity = new Float32Array(width * height);

  for (let y = 0; y < height; y++) {
    const row = fromMercator(lerp(top, bottom, (y + 0.5) / height)) / step;
    for (let x = 0; x < width; x++) {
      const col = lerp(west, east, (x + 0.5) / width);
      const rowFraction = row - Math.floor(row);
      const colFraction = col - Math.floor(col);
      for (let corner = 0; corner < CORNERS; corner++) {
        const isNorth = corner >> 1;
        const isEast = corner & 1;
        const index = cellIndex.get(`${Math.floor(row) + isNorth}:${Math.floor(col) + isEast}`);
        if (index === undefined) continue;
        const slot = (y * width + x) * CORNERS + corner;
        indexes[slot] = index;
        weights[slot] =
          (isNorth ? rowFraction : 1 - rowFraction) * (isEast ? colFraction : 1 - colFraction);
        opacity[y * width + x] += weights[slot] * visibility[index];
      }
    }
  }

  return {
    width,
    height,
    indexes,
    weights,
    opacity,
    bounds: [
      [south * step, west * step],
      [north * step, east * step],
    ],
  };
};

/** Severity of every cell at a moment between two forecast hours. */
export const severitiesAt = (layer, hour, limits) => {
  const start = Math.min(Math.floor(hour), layer[0].length - 1);
  const end = Math.min(start + 1, layer[0].length - 1);
  return Float32Array.from(layer, (hours) => {
    const value = lerp(hours[start], hours[end], hour - start);
    return limits ? severityOf(value, limits) : value;
  });
};

export const drawFrame = (context, raster, severities) => {
  const { width, height, indexes, weights, opacity } = raster;
  const image = context.createImageData(width, height);
  const pixels = image.data;

  for (let pixel = 0; pixel < width * height; pixel++) {
    if (!opacity[pixel]) continue;
    let coverage = 0;
    let severity = 0;
    for (let slot = pixel * CORNERS; slot < (pixel + 1) * CORNERS; slot++) {
      coverage += weights[slot];
      severity += weights[slot] * severities[indexes[slot]];
    }

    const color = Math.min(Math.round((severity / coverage) * COLORS_PER_LEVEL), LAST_COLOR) * 4;
    const offset = pixel * 4;
    pixels[offset] = COLOR_TABLE[color];
    pixels[offset + 1] = COLOR_TABLE[color + 1];
    pixels[offset + 2] = COLOR_TABLE[color + 2];
    pixels[offset + 3] = COLOR_TABLE[color + 3] * 255 * opacity[pixel];
  }
  context.putImageData(image, 0, 0);
};
