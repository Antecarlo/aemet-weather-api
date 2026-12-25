import type { Aggregation, Field, StationId, StationResult } from "../api/types";
import { MONTHS, type WallClock, wallClock } from "../series";

export type ChartPoint = { time: number; value: number | null };
export type ChartLine = { stationId: StationId; points: ChartPoint[] };
export type Gap = { stationId: StationId; from: number; to: number };
export type Tick = { time: number; label: string };

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

// The longest normal distance between two points; daily buckets reach 25 h on the day clocks
// go back.
const STEP: Record<Aggregation, number> = {
  none: 10 * MINUTE,
  hourly: HOUR,
  daily: 25 * HOUR,
  monthly: 31 * DAY,
};

export function chartLines(
  results: readonly StationResult[],
  field: Field,
  aggregation: Aggregation,
): ChartLine[] {
  return results.map((result) => ({
    stationId: result.station_id,
    points: withMissingReadings(
      result.data.map((point) => ({
        time: Date.parse(point.datetime),
        value: point[field] ?? null,
      })),
      STEP[aggregation],
    ),
  }));
}

// Raw data leaves missing readings out instead of sending null, so a null is put in the hole:
// otherwise the line would bridge it as if values had been measured.
function withMissingReadings(points: ChartPoint[], step: number): ChartPoint[] {
  return points.flatMap((point, index) => {
    const previous = points[index - 1];
    const hole = previous !== undefined && point.time - previous.time > step * 1.5;
    return hole ? [{ time: previous.time + step, value: null }, point] : [point];
  });
}

/**
 * Where a station's line is broken, from its last value before the hole to its first value
 * after it, so the grey block covers exactly the part of the chart with no line.
 */
export function gaps(line: ChartLine, start: number, end: number): Gap[] {
  const found: Gap[] = [];
  let lastValueAt = start;
  let gapFrom: number | null = null;
  for (const point of line.points) {
    if (point.value === null) {
      gapFrom ??= lastValueAt;
    } else {
      if (gapFrom !== null) {
        found.push({ stationId: line.stationId, from: gapFrom, to: point.time });
        gapFrom = null;
      }
      lastValueAt = point.time;
    }
  }
  if (gapFrom !== null) {
    found.push({ stationId: line.stationId, from: gapFrom, to: end });
  }
  return found;
}

type Level = {
  isTick: (clock: WallClock) => boolean;
  label: (clock: WallClock, first: boolean) => string;
};

// Ticks fall on Madrid's own hours, days or months, read from the API's datetimes, so they
// line up with the table and the filters whatever the browser's zone.
const HOURS: Level = {
  isTick: (clock) => clock.minute === "00" && Number(clock.hour) % 3 === 0,
  label: (clock, first) =>
    clock.hour === "00" || first ? `${Number(clock.day)} ${clock.month}` : `${clock.hour}:00`,
};

const DAYS: Level = {
  isTick: (clock) => clock.hour === "00" && clock.minute === "00",
  label: (clock, first) =>
    clock.day === "01" || first ? `${Number(clock.day)} ${clock.month}` : String(Number(clock.day)),
};

const MONTH_STARTS: Level = {
  isTick: (clock) => clock.day === "01" && clock.hour === "00" && clock.minute === "00",
  label: (clock, first) =>
    clock.month === MONTHS[0] || first ? `${clock.month} ${clock.year}` : clock.month,
};

/** `datetimes` in time order. The unit grows with the span, so labels never crowd. */
export function timeTicks(datetimes: readonly string[], maxTicks: number): Tick[] {
  const span = Date.parse(datetimes.at(-1) ?? "") - Date.parse(datetimes[0] ?? "") || 0;
  const level = span <= 2 * DAY ? HOURS : span <= 92 * DAY ? DAYS : MONTH_STARTS;
  const candidates = datetimes.flatMap((datetime) => {
    const clock = wallClock(datetime);
    return clock && level.isTick(clock) ? [{ datetime, clock }] : [];
  });
  const every = Math.ceil(candidates.length / maxTicks);
  return candidates
    .filter((_, index) => index % every === 0)
    .map(({ datetime, clock }, index) => ({
      time: Date.parse(datetime),
      label: level.label(clock, index === 0),
    }));
}
