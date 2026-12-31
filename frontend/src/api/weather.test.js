import axios from "axios";
import { afterEach, expect, test, vi } from "vitest";
import { withBrowserWeather } from "./weather";

const requestFor = (latitude) => ({
  url: "https://weather.test",
  data: { latitude, longitude: "-87,-104" },
});

const refusedWith = (weatherRequests) => ({
  response: { status: 503, data: { retry_after: 40000, weather_requests: weatherRequests } },
});

afterEach(() => vi.restoreAllMocks());

test("sends the request again with forecasts from the browser", async () => {
  vi.spyOn(axios, "post").mockResolvedValue({ data: [{ hourly: "first" }, { hourly: "second" }] });
  const sendRequest = vi
    .fn()
    .mockRejectedValueOnce(refusedWith([requestFor("41,39")]))
    .mockResolvedValueOnce("trip");

  expect(await withBrowserWeather(sendRequest)).toBe("trip");
  expect(sendRequest).toHaveBeenLastCalledWith({ "41,-87": "first", "39,-104": "second" });
});

test("reports the browser's own limit when it is refused too", async () => {
  vi.spyOn(axios, "post").mockRejectedValue({
    response: { status: 429, headers: { "retry-after": "20" } },
  });
  const sendRequest = vi.fn().mockRejectedValue(refusedWith([requestFor("42,40")]));

  await expect(withBrowserWeather(sendRequest)).rejects.toMatchObject({
    response: { data: { retry_after: 20 } },
  });
});

test("does not touch other errors", async () => {
  const error = { response: { status: 422, data: { error: "No route" } } };
  await expect(withBrowserWeather(() => Promise.reject(error))).rejects.toBe(error);
});
