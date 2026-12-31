export const weatherSummary = ({ wind, rain, snow, temperature }) =>
  [
    `${Math.round(temperature)}°F`,
    `wind ${wind} mph`,
    rain > 0 && `rain ${rain} in/hr`,
    snow > 0 && `snow ${snow} in/hr`,
  ]
    .filter(Boolean)
    .join(", ");
