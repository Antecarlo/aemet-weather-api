import type { Aggregation, Field, StationId } from "./api/types";

type StationInfo = { id: StationId; name: string; short: string };

// Keyed by every StationId, so the type checker refuses a station without its details.
const STATION_INFO: Record<StationId, StationInfo> = {
  "89064": { id: "89064", name: "Juan Carlos I", short: "JCI" },
  "89070": { id: "89070", name: "Gabriel de Castilla", short: "GdC" },
};

// Lists, not just types, because the filter bar shows them in this order and the query keeps
// it, so the same choices always make the same request.
export const STATIONS: readonly StationInfo[] = [STATION_INFO["89064"], STATION_INFO["89070"]];

export function stationById(id: StationId): StationInfo {
  return STATION_INFO[id];
}

export const AGGREGATIONS: readonly { id: Aggregation; label: string }[] = [
  { id: "none", label: "None" },
  { id: "hourly", label: "Hourly" },
  { id: "daily", label: "Daily" },
  { id: "monthly", label: "Monthly" },
];

export const FIELDS: readonly { id: Field; label: string }[] = [
  { id: "temperature", label: "Temperature °C" },
  { id: "pressure", label: "Pressure hPa" },
  { id: "wind_speed", label: "Wind m/s" },
];
