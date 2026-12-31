import { describe, expect, it } from "vitest";
import { createRaster, drawFrame, severitiesAt, severityOf } from "./heatmap";

const WIND_LIMITS = [25, 35, 45, 55];

describe("severityOf", () => {
  it("starts each risk level at a whole number", () => {
    expect([0, 25, 35, 45, 55].map((mph) => severityOf(mph, WIND_LIMITS))).toEqual([0, 1, 2, 3, 4]);
  });

  it("rises smoothly inside a level and stays on the color scale", () => {
    expect(severityOf(30, WIND_LIMITS)).toBe(1.5);
    expect(severityOf(200, WIND_LIMITS)).toBeLessThan(5);
  });
});

describe("severitiesAt", () => {
  const layer = [
    [0, 2, 4],
    [1, 1, 3],
  ];

  it("blends the two nearest forecast hours", () => {
    expect([...severitiesAt(layer, 0.5)]).toEqual([1, 1]);
  });

  it("holds the last hour at the end of the slider", () => {
    expect([...severitiesAt(layer, 2)]).toEqual([4, 3]);
  });
});

describe("heatmap raster", () => {
  const raster = createRaster({ step: 0.5, cells: [[80, -200]], visibility: [1] });

  it("leaves room around the outer cells so the color can fade out", () => {
    expect(raster.bounds).toEqual([
      [39.5, -100.5],
      [40.5, -99.5],
    ]);
  });

  it("is most visible at the cell and transparent at the corners", () => {
    let image;
    const context = {
      createImageData: (width, height) => ({ data: new Uint8ClampedArray(width * height * 4) }),
      putImageData: (result) => (image = result),
    };
    drawFrame(context, raster, Float32Array.of(3));

    const alphaAt = (x, y) => image.data[(y * raster.width + x) * 4 + 3];
    const center = alphaAt(raster.width / 2, raster.height / 2);
    expect(center).toBeGreaterThan(150);
    expect(alphaAt(0, 0)).toBeLessThan(10);
  });
});
