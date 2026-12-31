const LABEL_SAMPLES = 40;

export const positionAt = (line, minutes) => {
  if (minutes <= line[0][2]) return line[0];
  if (minutes >= line.at(-1)[2]) return line.at(-1);

  let low = 0;
  let high = line.length - 1;
  while (high - low > 1) {
    const middle = (low + high) >> 1;
    if (line[middle][2] <= minutes) low = middle;
    else high = middle;
  }
  const [startLat, startLng, startMinutes] = line[low];
  const [endLat, endLng, endMinutes] = line[high];
  const fraction = (minutes - startMinutes) / (endMinutes - startMinutes || 1);
  return [
    startLat + (endLat - startLat) * fraction,
    startLng + (endLng - startLng) * fraction,
    minutes,
  ];
};

const sample = (line) =>
  Array.from(
    { length: LABEL_SAMPLES - 1 },
    (_, i) => line[Math.floor(((i + 1) / LABEL_SAMPLES) * line.length)]
  );

const squaredDistance = (a, b) => (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2;

/** The point farthest from every other route, so the labels do not cover each other. */
export const labelPosition = (route, routes) => {
  const others = routes.filter((other) => other.id !== route.id).flatMap((r) => sample(r.line));
  const candidates = sample(route.line);
  if (!others.length) return candidates[Math.floor(candidates.length / 2)].slice(0, 2);

  const clearance = (point) => Math.min(...others.map((other) => squaredDistance(point, other)));
  return candidates
    .reduce((best, point) => (clearance(point) > clearance(best) ? point : best))
    .slice(0, 2);
};
