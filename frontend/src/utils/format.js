const HOUR_MS = 3600000;

const inTimezone = (options) => (iso, timeZone) =>
  new Intl.DateTimeFormat("en-US", { ...options, timeZone }).format(new Date(iso));

export const formatTime = inTimezone({
  weekday: "short",
  hour: "numeric",
  minute: "2-digit",
  timeZoneName: "short",
});

export const formatDateTime = inTimezone({
  weekday: "short",
  month: "short",
  day: "numeric",
  hour: "numeric",
  minute: "2-digit",
  timeZoneName: "short",
});

export const formatDuration = (minutes) => {
  const hours = Math.floor(minutes / 60);
  const rest = minutes % 60;
  return [hours && `${hours}h`, rest && `${rest}m`].filter(Boolean).join(" ") || "0m";
};

export const formatMiles = (miles) => `${miles.toLocaleString("en-US")} mi`;

export const addHours = (iso, hours) =>
  new Date(new Date(iso).getTime() + hours * HOUR_MS).toISOString();

export const hoursBetween = (startIso, endIso) => (new Date(endIso) - new Date(startIso)) / HOUR_MS;

export const nextFullHour = (timeZone, now = new Date()) => {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat("en-US", {
      timeZone,
      hourCycle: "h23",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
    })
      .formatToParts(new Date(now.getTime() + HOUR_MS))
      .map(({ type, value }) => [type, value])
  );
  return `${parts.year}-${parts.month}-${parts.day}T${parts.hour}:00`;
};
