import type { Aggregation, Field, StationId } from "./api/types";

// Lists, not just types, because the filter bar shows them in this order and the query keeps
// it, so the same choices always make the same request.
export const STATIONS: readonly { id: StationId; name: string }[] = [
  { id: "89064", name: "Juan Carlos I" },
  { id: "89070", name: "Gabriel de Castilla" },
];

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
