import { describe, expect, it } from "vitest";
import { labelPosition, positionAt } from "./routeLine";

const LINE = [
  [40, -90, 0],
  [40, -92, 120],
  [40, -92, 720],
  [40, -94, 840],
];

describe("positionAt", () => {
  it("moves the truck between two points", () => {
    expect(positionAt(LINE, 60).slice(0, 2)).toEqual([40, -91]);
  });

  it("keeps the truck parked during a rest", () => {
    expect(positionAt(LINE, 400).slice(0, 2)).toEqual([40, -92]);
  });

  it("stops at the destination", () => {
    expect(positionAt(LINE, 5000)).toEqual(LINE.at(-1));
  });
});

describe("labelPosition", () => {
  it("picks the point farthest from the other routes", () => {
    const straight = Array.from({ length: 81 }, (_, i) => [40, -90 - i / 10, i]);
    const bulging = straight.map(([lat, lng, minutes], i) => [
      lat + Math.sin((i / 80) * Math.PI),
      lng,
      minutes,
    ]);
    const routes = [
      { id: "A", line: straight },
      { id: "B", line: bulging },
    ];
    expect(labelPosition(routes[1], routes)[0]).toBeCloseTo(41, 1);
  });
});
