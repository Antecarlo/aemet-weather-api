import { describe, expect, test } from "vitest";
import type { StationResult } from "../api/types";
import { type ChartLine, chartLines, gaps, timeTicks } from "./chartData";

const t = (datetime: string) => Date.parse(datetime);

function station(data: StationResult["data"]): StationResult {
  return { station_id: "89070", station: "GdC", data };
}

describe("chartLines", () => {
  test("one line per station with the field's values; a missing value is null", () => {
    const [line] = chartLines(
      [
        station([
          { datetime: "2026-01-01T00:00:00+01:00", wind_speed: 4.2 },
          { datetime: "2026-01-01T01:00:00+01:00", wind_speed: null },
          { datetime: "2026-01-01T02:00:00+01:00" },
        ]),
      ],
      "wind_speed",
      "hourly",
    );

    expect(line?.stationId).toBe("89070");
    expect(line?.points.map((point) => point.value)).toEqual([4.2, null, null]);
  });

  test("raw readings that AEMET left out break the line instead of being bridged", () => {
    const [line] = chartLines(
      [
        station([
          { datetime: "2026-01-01T00:00:00+01:00", wind_speed: 4 },
          { datetime: "2026-01-01T00:10:00+01:00", wind_speed: 5 },
          { datetime: "2026-01-01T03:00:00+01:00", wind_speed: 6 },
        ]),
      ],
      "wind_speed",
      "none",
    );

    expect(line?.points).toEqual([
      { time: t("2026-01-01T00:00:00+01:00"), value: 4 },
      { time: t("2026-01-01T00:10:00+01:00"), value: 5 },
      { time: t("2026-01-01T00:20:00+01:00"), value: null },
      { time: t("2026-01-01T03:00:00+01:00"), value: 6 },
    ]);
  });

  test("the 25-hour day clocks go back is not mistaken for a hole", () => {
    const [line] = chartLines(
      [
        station([
          { datetime: "2025-10-26T00:00:00+02:00", wind_speed: 4 },
          { datetime: "2025-10-27T00:00:00+01:00", wind_speed: 5 },
        ]),
      ],
      "wind_speed",
      "daily",
    );

    expect(line?.points.map((point) => point.value)).toEqual([4, 5]);
  });
});

describe("gaps", () => {
  const START = 0;
  const END = 100;
  const line = (values: (number | null)[]): ChartLine => ({
    stationId: "89070",
    points: values.map((value, index) => ({ time: (index + 1) * 10, value })),
  });

  test("run from the last value before the hole to the first value after it", () => {
    expect(gaps(line([1, null, null, 4]), START, END)).toEqual([
      { stationId: "89070", from: 10, to: 40 },
    ]);
  });

  test("a hole at the start begins at the range start; one at the end runs to its end", () => {
    expect(gaps(line([null, 2, null]), START, END)).toEqual([
      { stationId: "89070", from: 0, to: 20 },
      { stationId: "89070", from: 20, to: 100 },
    ]);
  });

  test("a complete line has none", () => {
    expect(gaps(line([1, 2, 3]), START, END)).toEqual([]);
  });
});

describe("timeTicks", () => {
  const hours = (from: string, count: number) =>
    Array.from({ length: count }, (_, hour) => {
      const datetime = new Date(Date.parse(from) + hour * 3_600_000).toISOString();
      return `${datetime.slice(0, 19)}+00:00`;
    });

  test("two weeks: one tick per day, the first and month starts with the month", () => {
    const ticks = timeTicks(hours("2026-01-25T00:00:00Z", 14 * 24), 14);

    expect(ticks.map((tick) => tick.label)).toEqual([
      "25 Jan",
      "26",
      "27",
      "28",
      "29",
      "30",
      "31",
      "1 Feb",
      "2",
      "3",
      "4",
      "5",
      "6",
      "7",
    ]);
  });

  test("fewer ticks allowed: every other day", () => {
    const ticks = timeTicks(hours("2026-01-01T00:00:00Z", 14 * 24), 7);

    expect(ticks.map((tick) => tick.label)).toEqual(["1 Jan", "3", "5", "7", "9", "11", "13"]);
  });

  test("a day or two: every three hours, the day at midnight", () => {
    const ticks = timeTicks(hours("2026-01-01T00:00:00Z", 24), 14);

    expect(ticks.map((tick) => tick.label)).toEqual([
      "1 Jan",
      "03:00",
      "06:00",
      "09:00",
      "12:00",
      "15:00",
      "18:00",
      "21:00",
    ]);
  });

  test("the labels are Madrid's own hours, as the API wrote them", () => {
    const ticks = timeTicks(["2025-10-26T00:00:00+02:00", "2025-10-26T03:00:00+01:00"], 14);

    expect(ticks).toEqual([
      { time: t("2025-10-26T00:00:00+02:00"), label: "26 Oct" },
      { time: t("2025-10-26T03:00:00+01:00"), label: "03:00" },
    ]);
  });

  test("months over long ranges, with the year at the start and each January", () => {
    const monthStarts = (months: string[]) => months.map((month) => `${month}-01T00:00:00+01:00`);
    const year = monthStarts(["2025-11", "2025-12", "2026-01", "2026-02", "2026-03", "2026-04"]);

    expect(timeTicks(year, 14).map((tick) => tick.label)).toEqual([
      "Nov 2025",
      "Dec",
      "Jan 2026",
      "Feb",
      "Mar",
      "Apr",
    ]);
  });

  test("a month of daily data shows day ticks with the month at month starts", () => {
    const days = ["2025-11-30", "2025-12-01", "2025-12-02", "2025-12-03"].map(
      (day) => `${day}T00:00:00+01:00`,
    );

    expect(timeTicks(days, 14).map((tick) => tick.label)).toEqual(["30 Nov", "1 Dec", "2", "3"]);
  });

  test("no data, no ticks", () => {
    expect(timeTicks([], 14)).toEqual([]);
  });
});
