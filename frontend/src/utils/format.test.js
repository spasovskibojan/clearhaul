import { describe, expect, it } from "vitest";
import { addHours, formatDuration, formatTime, nextFullHour } from "./format";

describe("time formatting", () => {
  it("shows an ETA in the time zone of the checkpoint", () => {
    const eta = "2026-01-05T18:30:00Z";
    expect(formatTime(eta, "America/Chicago")).toBe("Mon, 12:30 PM CST");
    expect(formatTime(eta, "America/Denver")).toBe("Mon, 11:30 AM MST");
  });

  it("proposes the next full hour at the origin", () => {
    const now = new Date("2026-01-06T04:20:00Z");
    expect(nextFullHour("America/Chicago", now)).toBe("2026-01-05T23:00");
    expect(nextFullHour("America/New_York", now)).toBe("2026-01-06T00:00");
  });

  it("adds slider hours to the departure", () => {
    expect(addHours("2026-01-05T18:00:00Z", 1.5)).toBe("2026-01-05T19:30:00.000Z");
  });

  it("leaves out empty parts of a duration", () => {
    expect([45, 600, 646].map(formatDuration)).toEqual(["45m", "10h", "10h 46m"]);
  });
});
