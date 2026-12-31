import apiClient from "./client";

const toPoint = ({ lat, lng }) => ({ lat, lng });

export const wakeServer = () => apiClient.get("/geocode/").catch(() => {});

export const searchPlaces = (query, signal) =>
  apiClient.get("/geocode/", { params: { q: query }, signal }).then((r) => r.data);

export const planTrip = (form) =>
  apiClient
    .post("/trips/plan/", {
      origin: toPoint(form.origin),
      destination: toPoint(form.destination),
      departure: form.departure,
      load_weight: form.loadWeight,
      interval: form.interval,
      include_rests: form.includeRests,
    })
    .then((r) => r.data);

export const getHeatmap = (trip, loadWeight) =>
  apiClient
    .post("/heatmap/", {
      points: trip.routes.flatMap((route) => route.checkpoints.map(toPoint)),
      departure: trip.departure,
      load_weight: loadWeight,
    })
    .then((r) => r.data);
