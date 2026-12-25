import type { Aggregation, DataPoint, Field, StationId, StationResult } from "./api/types";

export type Row = {
  datetime: string;
  points: Partial<Record<StationId, DataPoint>>;
};

export function toRows(results: readonly StationResult[]): Row[] {
  const rows = new Map<string, Row>();
  for (const result of results) {
    for (const point of result.data) {
      const row = rows.get(point.datetime) ?? { datetime: point.datetime, points: {} };
      row.points[result.station_id] = point;
      rows.set(point.datetime, row);
    }
  }
  // Datetimes carry their offset, so parsing gives the true instant: the repeated 02:00
  // hour on the day clocks go back sorts correctly.
  return [...rows.values()].sort((a, b) => Date.parse(a.datetime) - Date.parse(b.datetime));
}

export type Coverage = { withData: number; total: number };

export function coverage(result: StationResult, fields: readonly Field[]): Coverage {
  const withData = result.data.filter((point) => fields.some((field) => isValue(point[field])));
  return { withData: withData.length, total: result.data.length };
}

function isValue(value: number | null | undefined): value is number {
  return value !== null && value !== undefined;
}

/** Matches the data: AEMET sends one decimal, and the API rounds means to two (ROUND_DECIMALS). */
export function decimalsFor(aggregation: Aggregation): number {
  return aggregation === "none" ? 1 : 2;
}

/** A true minus sign (U+2212), as in the design: a hyphen is too short to read as negative. */
export function formatValue(value: number | null | undefined, decimals: number): string | null {
  return isValue(value) ? value.toFixed(decimals).replace("-", "−") : null;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const API_DATETIME = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}:\d{2}):\d{2}([+-]\d{2}):(\d{2})$/;

/**
 * Shown as the API wrote it, never converted to the browser's zone: the console is in Madrid
 * time whoever opens it. Times of day keep their offset to tell apart the two 02:00 hours on
 * the day clocks go back.
 */
export function formatTime(datetime: string, aggregation: Aggregation): string {
  const parts = API_DATETIME.exec(datetime);
  if (!parts) {
    return datetime;
  }
  const [, year, month, day, time, offsetHours, offsetMinutes] = parts;
  const monthName = MONTHS[Number(month) - 1];
  if (aggregation === "monthly") {
    return `${monthName} ${year}`;
  }
  if (aggregation === "daily") {
    return `${day} ${monthName} ${year}`;
  }
  const offset = offsetMinutes === "00" ? offsetHours : `${offsetHours}:${offsetMinutes}`;
  return `${day} ${monthName} ${year} ${time} ${offset}`;
}
