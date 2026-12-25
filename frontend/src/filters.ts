import type { Aggregation, Field, StationId } from "./api/types";

/** `to` is included because that is how people read a date range; the API's end is not. */
export type Filters = {
  from: string;
  to: string;
  stations: StationId[];
  aggregation: Aggregation;
  fields: Field[];
};

/** AEMET publishes yearly, so recent days are often empty; these two weeks have real data. */
export const DEFAULT_FILTERS: Filters = {
  from: "2026-01-01",
  to: "2026-01-14",
  stations: ["89064", "89070"],
  aggregation: "hourly",
  fields: ["temperature", "pressure", "wind_speed"],
};

/** Raw 10-minute data beyond a month is too dense to chart or read in a table. */
export const MAX_RAW_DAYS = 31;
/** Mirrors the API's MAX_RANGE_DAYS, so the user is told before any request is made. */
export const MAX_DAYS = 366;

const DAY_MS = 86_400_000;

/** A message, not a flag, so each rule and its wording live together and are tested together. */
export function filtersProblem(filters: Filters): string | null {
  if (!filters.from || !filters.to) {
    return "Choose a start and an end date.";
  }
  const days = inclusiveDays(filters.from, filters.to);
  if (days < 1) {
    return "The end date must be on or after the start date.";
  }
  if (filters.stations.length === 0) {
    return "Choose at least one station.";
  }
  if (filters.fields.length === 0) {
    return "Choose at least one field.";
  }
  if (filters.aggregation === "none" && days > MAX_RAW_DAYS) {
    return `Raw data is limited to ${MAX_RAW_DAYS} days. Choose a shorter range or an aggregation.`;
  }
  if (days > MAX_DAYS) {
    return `The range is limited to ${MAX_DAYS} days.`;
  }
  return null;
}

/**
 * The API's range is half-open, so the included "to" day becomes an end at the midnight after
 * it. Times carry no offset because the API reads them as Europe/Madrid, the zone the console
 * shows.
 */
export function toSearchParams(filters: Filters): URLSearchParams {
  return new URLSearchParams({
    station: filters.stations.join(","),
    start: `${filters.from}T00:00:00`,
    end: `${addDays(filters.to, 1)}T00:00:00`,
    aggregation: filters.aggregation,
    fields: filters.fields.join(","),
  });
}

export function inclusiveDays(from: string, to: string): number {
  return (utcMidnight(to) - utcMidnight(from)) / DAY_MS + 1;
}

export function addDays(day: string, days: number): string {
  return new Date(utcMidnight(day) + days * DAY_MS).toISOString().slice(0, 10);
}

// UTC midnights are always 24 h apart, so a daylight-saving day (23 or 25 h) still counts as one.
function utcMidnight(day: string): number {
  return Date.parse(`${day}T00:00:00Z`);
}
