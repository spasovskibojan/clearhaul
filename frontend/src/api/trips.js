import apiClient from "./client";
import { withBrowserWeather } from "./weather";

const toPoint = ({ lat, lng }) => ({ lat, lng });

export const wakeServer = () => apiClient.get("/geocode/").catch(() => {});

export const searchPlaces = (query, signal) =>
  apiClient.get("/geocode/", { params: { q: query }, signal }).then((r) => r.data);

const postWithWeather = (url, data) =>
  withBrowserWeather((forecasts) =>
    apiClient.post(url, { ...data, forecasts }).then((r) => r.data)
  );

export const planTrip = (form) =>
  postWithWeather("/trips/plan/", {
    origin: toPoint(form.origin),
    destination: toPoint(form.destination),
    departure: form.departure,
    load_weight: form.loadWeight,
    interval: form.interval,
    include_rests: form.includeRests,
  });

export const getHeatmap = (trip, loadWeight) =>
  postWithWeather("/heatmap/", {
    points: trip.routes.flatMap((route) => route.checkpoints.map(toPoint)),
    departure: trip.departure,
    load_weight: loadWeight,
  });
