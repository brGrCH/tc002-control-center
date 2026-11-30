const units = {
  W: ["power", 1, 0], kW: ["power", 1000, 0], MW: ["power", 1000000, 0],
  Wh: ["energy", 1, 0], kWh: ["energy", 1000, 0], MWh: ["energy", 1000000, 0],
  "°C": ["temperature", 1, 0], "°F": ["temperature", 5 / 9, -32 * 5 / 9],
  K: ["temperature", 1, -273.15],
};

export function convertMeasurement(value, source, target) {
  if (!Number.isFinite(value) || source === target) return value;
  if (!Object.hasOwn(units, source) || !Object.hasOwn(units, target)) return NaN;
  const [from, factor, offset] = units[source];
  const [to, ratio, reference] = units[target];
  return from === to ? (value * factor + offset - reference) / ratio : NaN;
}
