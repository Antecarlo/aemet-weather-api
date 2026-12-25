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

export const MONTHS = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "May",
  "Jun",
  "Jul",
  "Aug",
  "Sep",
  "Oct",
  "Nov",
  "Dec",
] as const;

const API_DATETIME = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):\d{2}([+-]\d{2}):(\d{2})$/;

export type WallClock = {
  year: string;
  month: (typeof MONTHS)[number];
  day: string;
  hour: string;
  minute: string;
  offset: string;
};

/**
 * Read from the text, never through `Date`, which would convert to the browser's zone: the
 * console is in Madrid time whoever opens it.
 */
export function wallClock(datetime: string): WallClock | null {
  const parts = API_DATETIME.exec(datetime);
  const month = MONTHS[Number(parts?.[2]) - 1];
  if (!parts || !month) {
    return null;
  }
  const [, year = "", , day = "", hour = "", minute = "", offsetHours = "", offsetMinutes] = parts;
  const offset = offsetMinutes === "00" ? offsetHours : `${offsetHours}:${offsetMinutes}`;
  return { year, month, day, hour, minute, offset };
}

/** Times of day keep their offset to tell apart the two 02:00 hours on the day clocks go back. */
export function formatTime(datetime: string, aggregation: Aggregation): string {
  const clock = wallClock(datetime);
  if (!clock) {
    return datetime;
  }
  const { year, month, day, hour, minute, offset } = clock;
  if (aggregation === "monthly") {
    return `${month} ${year}`;
  }
  if (aggregation === "daily") {
    return `${day} ${month} ${year}`;
  }
  return `${day} ${month} ${year} ${hour}:${minute} ${offset}`;
}

/** The filter bar's days for a heading, without repeating what both ends share. */
export function formatDayRange(from: string, to: string): string {
  const [fromYear, fromMonth, fromDay] = dayParts(from);
  const [toYear, toMonth, toDay] = dayParts(to);
  if (from === to) {
    return `${toDay} ${toMonth} ${toYear}`;
  }
  if (fromYear !== toYear) {
    return `${fromDay} ${fromMonth} ${fromYear} – ${toDay} ${toMonth} ${toYear}`;
  }
  if (fromMonth !== toMonth) {
    return `${fromDay} ${fromMonth} – ${toDay} ${toMonth} ${toYear}`;
  }
  return `${fromDay}–${toDay} ${toMonth} ${toYear}`;
}

function dayParts(day: string): [string, string, number] {
  const [year = "", month = "", date = ""] = day.split("-");
  // Date inputs only give valid months; the fallback only satisfies the type checker.
  return [year, MONTHS[Number(month) - 1] ?? month, Number(date)];
}
