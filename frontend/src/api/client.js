import axios from "axios";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";
const REQUEST_TIMEOUT_MS = 90000;
const MAX_AUTO_RETRY_SECONDS = 60;

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: REQUEST_TIMEOUT_MS,
});

const wait = (seconds) => new Promise((resolve) => setTimeout(resolve, seconds * 1000));

/** Repeats a request once when a free data service asks for a short pause. */
export const retryWhenBusy = async (sendRequest, onWait) => {
  try {
    return await sendRequest();
  } catch (error) {
    const seconds = error.response?.data?.retry_after;
    if (!seconds || seconds > MAX_AUTO_RETRY_SECONDS) throw error;
    onWait(seconds);
    await wait(seconds);
    return sendRequest();
  }
};

export const getErrorMessage = (error) =>
  error.response?.data?.error || "Cannot reach the server. Try again in a moment.";

export const getFieldErrors = (error) => {
  const fields = error.response?.data?.fields || {};
  return Object.fromEntries(
    Object.entries(fields).map(([name, messages]) => [name, [messages].flat().join(" ")])
  );
};

export default apiClient;
