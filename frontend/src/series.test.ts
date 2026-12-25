import { describe, expect, test } from "vitest";
import type { StationResult } from "./api/types";
import { coverage, decimalsFor, formatDayRange, formatTime, formatValue, toRows } from "./series";

const JCI: StationResult = {
  station_id: "89064",
  station: "JCI",
  data: [
    { datetime: "2025-10-26T02:00:00+01:00", wind_speed: 3.1 },
    { datetime: "2025-10-26T02:00:00+02:00", wind_speed: 2.9 },
  ],
};

const GDC: StationResult = {
  station_id: "89070",
  station: "GdC",
  data: [
    { datetime: "2025-10-26T01:00:00+02:00", wind_speed: null },
    { datetime: "2025-10-26T02:00:00+02:00", wind_speed: 5.0 },
  ],
};

describe("toRows", () => {
  test("merges stations by time and sorts by the true instant", () => {
    const rows = toRows([JCI, GDC]);

    expect(rows.map((row) => row.datetime)).toEqual([
      "2025-10-26T01:00:00+02:00",
      "2025-10-26T02:00:00+02:00",
      "2025-10-26T02:00:00+01:00",
    ]);
    expect(rows[1]?.points).toEqual({
      "89064": { datetime: "2025-10-26T02:00:00+02:00", wind_speed: 2.9 },
      "89070": { datetime: "2025-10-26T02:00:00+02:00", wind_speed: 5.0 },
    });
  });

  test("a time only one station has leaves the other out", () => {
    const [first] = toRows([JCI, GDC]);

    expect(Object.keys(first?.points ?? {})).toEqual(["89070"]);
  });
});

describe("coverage", () => {
  test("counts points with a value in any of the fields", () => {
    expect(coverage(GDC, ["wind_speed"])).toEqual({ withData: 1, total: 2 });
  });

  test("a field that was not requested does not count", () => {
    expect(coverage(JCI, ["temperature"])).toEqual({ withData: 0, total: 2 });
  });
});

describe("formatValue", () => {
  test.each<[number | null | undefined, number, string | null]>([
    [2.4, 1, "2.4"],
    [-0.5, 1, "−0.5"],
    [976.1, 2, "976.10"],
    [0, 2, "0.00"],
    [null, 1, null],
    [undefined, 1, null],
  ])("%s with %i decimals is %s", (value, decimals, shown) => {
    expect(formatValue(value, decimals)).toBe(shown);
  });

  test("raw values have one decimal, means two", () => {
    expect(decimalsFor("none")).toBe(1);
    expect(decimalsFor("hourly")).toBe(2);
  });
});

describe("formatTime", () => {
  test.each([
    ["none", "2026-01-07T05:10:00+01:00", "07 Jan 2026 05:10 +01"],
    ["hourly", "2025-10-26T02:00:00+02:00", "26 Oct 2025 02:00 +02"],
    ["hourly", "2025-10-26T02:00:00+01:00", "26 Oct 2025 02:00 +01"],
    ["daily", "2025-03-30T00:00:00+01:00", "30 Mar 2025"],
    ["monthly", "2025-12-01T00:00:00+01:00", "Dec 2025"],
  ] as const)("%s %s", (aggregation, datetime, shown) => {
    expect(formatTime(datetime, aggregation)).toBe(shown);
  });

  test("an offset with minutes keeps them", () => {
    expect(formatTime("2026-01-07T05:00:00+05:30", "hourly")).toBe("07 Jan 2026 05:00 +05:30");
  });

  test("an unexpected format is shown as received", () => {
    expect(formatTime("2026-01-07T05:00:00Z", "hourly")).toBe("2026-01-07T05:00:00Z");
  });
});

describe("formatDayRange", () => {
  test.each([
    ["2026-01-01", "2026-01-14", "1–14 Jan 2026"],
    ["2025-11-30", "2025-12-02", "30 Nov – 2 Dec 2025"],
    ["2025-12-30", "2026-01-02", "30 Dec 2025 – 2 Jan 2026"],
    ["2025-10-26", "2025-10-26", "26 Oct 2025"],
  ])("%s to %s", (from, to, shown) => {
    expect(formatDayRange(from, to)).toBe(shown);
  });
});

test("a month outside 1–12 is shown as received", () => {
  expect(formatTime("2026-13-01T00:00:00+01:00", "hourly")).toBe("2026-13-01T00:00:00+01:00");
});
