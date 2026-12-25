// Hand-copied from the backend's response model (app/schemas/weather.py): change both together.

export type StationId = "89064" | "89070";
export type Aggregation = "none" | "hourly" | "daily" | "monthly";
export type Field = "temperature" | "pressure" | "wind_speed";

export type DataPoint = {
  datetime: string;
  count?: number;
} & Partial<Record<Field, number | null>>;

export type StationResult = {
  station_id: StationId;
  station: string;
  data: DataPoint[];
};

export type WeatherResponse = {
  aggregation: Aggregation;
  timezone: string;
  start: string;
  end: string;
  stale: boolean;
  results: StationResult[];
};
