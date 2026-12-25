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

type AggregationInfo = { id: Aggregation; label: string; adjective: string; unit: string };

// `label` names the option in the filter bar; `adjective` and `unit` describe data already loaded.
const AGGREGATION_INFO: Record<Aggregation, AggregationInfo> = {
  none: { id: "none", label: "None", adjective: "Raw", unit: "readings" },
  hourly: { id: "hourly", label: "Hourly", adjective: "Hourly", unit: "h" },
  daily: { id: "daily", label: "Daily", adjective: "Daily", unit: "d" },
  monthly: { id: "monthly", label: "Monthly", adjective: "Monthly", unit: "months" },
};

export const AGGREGATIONS: readonly AggregationInfo[] = Object.values(AGGREGATION_INFO);

export function aggregationById(id: Aggregation): AggregationInfo {
  return AGGREGATION_INFO[id];
}

export const FIELDS: readonly { id: Field; label: string }[] = [
  { id: "temperature", label: "Temperature °C" },
  { id: "pressure", label: "Pressure hPa" },
  { id: "wind_speed", label: "Wind m/s" },
];
