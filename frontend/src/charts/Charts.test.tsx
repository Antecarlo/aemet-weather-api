import { render, screen } from "@testing-library/react";
import { describe, expect, test } from "vitest";
import type { WeatherResponse } from "../api/types";
import type { Shown } from "../consoleState";
import { DEFAULT_FILTERS } from "../filters";
import { Charts } from "./Charts";

const RESPONSE: WeatherResponse = {
  aggregation: "hourly",
  timezone: "Europe/Madrid",
  start: "2026-01-01T00:00:00+01:00",
  end: "2026-01-01T03:00:00+01:00",
  stale: false,
  results: [
    {
      station_id: "89064",
      station: "JCI",
      data: [
        {
          datetime: "2026-01-01T00:00:00+01:00",
          wind_speed: 4,
          temperature: 1,
          pressure: 990,
          count: 6,
        },
        {
          datetime: "2026-01-01T01:00:00+01:00",
          wind_speed: 5,
          temperature: 1,
          pressure: 991,
          count: 6,
        },
        {
          datetime: "2026-01-01T02:00:00+01:00",
          wind_speed: 6,
          temperature: 2,
          pressure: 992,
          count: 6,
        },
      ],
    },
    {
      station_id: "89070",
      station: "GdC",
      data: [
        {
          datetime: "2026-01-01T00:00:00+01:00",
          wind_speed: 7,
          temperature: 0,
          pressure: 989,
          count: 6,
        },
        {
          datetime: "2026-01-01T01:00:00+01:00",
          wind_speed: null,
          temperature: null,
          pressure: null,
          count: 0,
        },
        {
          datetime: "2026-01-01T02:00:00+01:00",
          wind_speed: 8,
          temperature: 0,
          pressure: 990,
          count: 6,
        },
      ],
    },
  ],
};

const SHOWN: Shown = { response: RESPONSE, filters: DEFAULT_FILTERS };

describe("with data", () => {
  test("the legend gives each station's coverage and explains the grey blocks", () => {
    render(<Charts shown={SHOWN} fields={DEFAULT_FILTERS.fields} loading={false} />);

    expect(screen.getByText("━ Juan Carlos I (3/3 h)")).toBeInTheDocument();
    expect(screen.getByText("━ Gabriel de Castilla (2/3 h)")).toBeInTheDocument();
    expect(screen.getByText("Grey blocks: no data")).toBeInTheDocument();
  });

  test("one chart per field, described for screen readers, with the gaps counted", () => {
    render(<Charts shown={SHOWN} fields={DEFAULT_FILTERS.fields} loading={false} />);

    const names = screen.getAllByRole("img").map((chart) => chart.getAttribute("aria-label"));

    expect(names).toEqual([
      "Hourly wind speed at Juan Carlos I and Gabriel de Castilla, with 1 gap in the data",
      "Hourly temperature at Juan Carlos I and Gabriel de Castilla, with 1 gap in the data",
      "Hourly pressure at Juan Carlos I and Gabriel de Castilla, with 1 gap in the data",
    ]);
  });

  test("only the wind chart has the cut-in line", () => {
    render(<Charts shown={SHOWN} fields={DEFAULT_FILTERS.fields} loading={false} />);

    expect(screen.getAllByText("cut-in 3 m/s (assumed)")).toHaveLength(1);
  });

  test("charts follow the fields of the data shown, not the filter bar", () => {
    const shown = { ...SHOWN, filters: { ...DEFAULT_FILTERS, fields: ["pressure" as const] } };

    render(<Charts shown={shown} fields={DEFAULT_FILTERS.fields} loading={false} />);

    expect(screen.getAllByRole("img")).toHaveLength(1);
    expect(screen.getByRole("img")).toHaveAccessibleName(/^Hourly pressure/);
  });

  test("complete data has no gap note", () => {
    const complete = { ...RESPONSE, results: RESPONSE.results.slice(0, 1) };

    render(<Charts shown={{ ...SHOWN, response: complete }} fields={[]} loading={false} />);

    expect(screen.queryByText("Grey blocks: no data")).not.toBeInTheDocument();
    expect(screen.getAllByRole("img")[0]).toHaveAccessibleName(
      "Hourly wind speed at Juan Carlos I",
    );
  });

  test("raw data counts readings and multiple gaps are plural", () => {
    const raw: WeatherResponse = {
      ...RESPONSE,
      aggregation: "none",
      results: [
        {
          station_id: "89070",
          station: "GdC",
          data: [
            { datetime: "2026-01-01T00:00:00+01:00", wind_speed: null },
            { datetime: "2026-01-01T00:10:00+01:00", wind_speed: 3 },
            { datetime: "2026-01-01T00:20:00+01:00", wind_speed: null },
          ],
        },
      ],
    };
    const shown = {
      response: raw,
      filters: { ...DEFAULT_FILTERS, fields: ["wind_speed" as const] },
    };

    render(<Charts shown={shown} fields={[]} loading={false} />);

    expect(screen.getByText("━ Gabriel de Castilla (1/3 readings)")).toBeInTheDocument();
    expect(screen.getByRole("img")).toHaveAccessibleName(/with 2 gaps in the data$/);
  });

  test("the previous data is dimmed while newer data loads", () => {
    render(<Charts shown={SHOWN} fields={DEFAULT_FILTERS.fields} loading={true} />);

    for (const chart of screen.getAllByRole("img")) {
      expect(chart).toHaveClass("dimmed");
    }
  });
});

describe("before any data", () => {
  test("loading shows empty frames, as in the loading design", () => {
    render(<Charts shown={null} fields={DEFAULT_FILTERS.fields} loading={true} />);

    expect(screen.getByText("━ Juan Carlos I (loading)")).toBeInTheDocument();
    expect(screen.getByText("loading wind speed…")).toBeInTheDocument();
    expect(screen.getAllByText("loading…")).toHaveLength(2);
  });

  test("after a failure, the frames say no data was loaded", () => {
    render(<Charts shown={null} fields={["temperature"]} loading={false} />);

    expect(screen.getByText("━ Gabriel de Castilla (no data)")).toBeInTheDocument();
    expect(screen.getByRole("img")).toHaveAccessibleName("temperature chart: No data loaded.");
  });
});
