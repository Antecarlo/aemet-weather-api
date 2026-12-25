import { describe, expect, test } from "vitest";
import {
  addDays,
  DEFAULT_FILTERS,
  type Filters,
  filtersProblem,
  inclusiveDays,
  toSearchParams,
} from "./filters";

function filters(changes: Partial<Filters>): Filters {
  return { ...DEFAULT_FILTERS, ...changes };
}

describe("toSearchParams", () => {
  test("the included end day becomes an exclusive end at the next midnight", () => {
    const params = toSearchParams(DEFAULT_FILTERS);

    expect(Object.fromEntries(params)).toEqual({
      station: "89064,89070",
      start: "2026-01-01T00:00:00",
      end: "2026-01-15T00:00:00",
      aggregation: "hourly",
      fields: "temperature,pressure,wind_speed",
    });
  });

  test("a single day is a one-day range", () => {
    const params = toSearchParams(filters({ from: "2025-10-26", to: "2025-10-26" }));

    expect(params.get("start")).toBe("2025-10-26T00:00:00");
    expect(params.get("end")).toBe("2025-10-27T00:00:00");
  });
});

describe("filtersProblem", () => {
  test.each<[string, Partial<Filters>, string]>([
    ["no start date", { from: "" }, "Choose a start and an end date."],
    ["no end date", { to: "" }, "Choose a start and an end date."],
    [
      "end before start",
      { from: "2026-01-02", to: "2026-01-01" },
      "The end date must be on or after the start date.",
    ],
    ["no station", { stations: [] }, "Choose at least one station."],
    ["no field", { fields: [] }, "Choose at least one field."],
    [
      "raw data over 31 days",
      { aggregation: "none", from: "2026-01-01", to: "2026-02-01" },
      "Raw data is limited to 31 days. Choose a shorter range or an aggregation.",
    ],
    [
      "over 366 days",
      { from: "2025-01-01", to: "2026-01-02" },
      "The range is limited to 366 days.",
    ],
  ])("%s", (_case, changes, problem) => {
    expect(filtersProblem(filters(changes))).toBe(problem);
  });

  test.each<[string, Partial<Filters>]>([
    ["the defaults", {}],
    ["one day", { from: "2026-01-01", to: "2026-01-01" }],
    ["raw data for exactly 31 days", { aggregation: "none", from: "2026-01-01", to: "2026-01-31" }],
    ["exactly 366 days", { from: "2025-01-01", to: "2026-01-01" }],
  ])("accepts %s", (_case, changes) => {
    expect(filtersProblem(filters(changes))).toBeNull();
  });
});

describe("calendar arithmetic", () => {
  test("is not shifted by daylight saving", () => {
    expect(inclusiveDays("2025-03-30", "2025-03-30")).toBe(1);
    expect(inclusiveDays("2025-10-01", "2025-10-31")).toBe(31);
    expect(addDays("2025-10-26", 1)).toBe("2025-10-27");
  });

  test("crosses month and year ends", () => {
    expect(addDays("2024-02-28", 1)).toBe("2024-02-29");
    expect(addDays("2025-12-31", 1)).toBe("2026-01-01");
  });
});
