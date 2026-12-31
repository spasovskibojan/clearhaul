const CHICAGO = {
  label: "Chicago, Illinois",
  lat: 41.8781,
  lng: -87.6298,
  timezone: "America/Chicago",
};
const DENVER = {
  label: "Denver, Colorado",
  lat: 39.7392,
  lng: -104.9903,
  timezone: "America/Denver",
};
const SEATTLE = {
  label: "Seattle, Washington",
  lat: 47.6062,
  lng: -122.3321,
  timezone: "America/Los_Angeles",
};
const BILLINGS = {
  label: "Billings, Montana",
  lat: 45.7833,
  lng: -108.5007,
  timezone: "America/Denver",
};
const BUFFALO = {
  label: "Buffalo, New York",
  lat: 42.8864,
  lng: -78.8784,
  timezone: "America/New_York",
};
const BOSTON = {
  label: "Boston, Massachusetts",
  lat: 42.3601,
  lng: -71.0589,
  timezone: "America/New_York",
};

export const EXAMPLE_TRIPS = [
  { name: "Chicago – Denver", origin: CHICAGO, destination: DENVER },
  { name: "Seattle – Billings", origin: SEATTLE, destination: BILLINGS },
  { name: "Buffalo – Boston", origin: BUFFALO, destination: BOSTON },
];
