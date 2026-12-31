import axios from "axios";

const CACHE_MS = 60 * 60 * 1000;
const cache = new Map();

const fetchHourly = async ({ url, data }) => {
  const response = await axios.post(url, new URLSearchParams(data));
  const latitudes = data.latitude.split(",");
  const longitudes = data.longitude.split(",");
  return [response.data].flat().map(({ hourly }, index) => [
    `${latitudes[index]},${longitudes[index]}`,
    hourly,
  ]);
};

const fetchCached = (request) => {
  const key = JSON.stringify(request);
  if (!cache.has(key)) {
    const result = fetchHourly(request);
    cache.set(key, result);
    result.catch(() => cache.delete(key));
    setTimeout(() => cache.delete(key), CACHE_MS);
  }
  return cache.get(key);
};

/**
 * The weather service limits requests per IP address, and the server shares its address with
 * other apps. When the server is refused, the browser fetches the forecasts and sends them along.
 */
export const withBrowserWeather = async (sendRequest) => {
  try {
    return await sendRequest();
  } catch (error) {
    const requests = error.response?.data?.weather_requests;
    if (!requests) throw error;
    const forecasts = await Promise.all(requests.map(fetchCached)).catch((weatherError) => {
      const seconds = Number(weatherError.response?.headers["retry-after"]);
      if (seconds) error.response.data.retry_after = seconds;
      throw error;
    });
    return sendRequest(Object.fromEntries(forecasts.flat()));
  }
};
