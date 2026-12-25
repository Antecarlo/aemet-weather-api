import { render, screen, within } from "@testing-library/react";
import { describe, expect, test } from "vitest";
import type { WeatherResponse } from "./api/types";
import type { Shown } from "./consoleState";
import { DataTable } from "./DataTable";
import { DEFAULT_FILTERS, type Filters } from "./filters";

// The day clocks go back: two different hours are both 02:00 on the Madrid clock.
const RESPONSE: WeatherResponse = {
  aggregation: "hourly",
  timezone: "Europe/Madrid",
  start: "2025-10-26T02:00:00+02:00",
  end: "2025-10-26T03:00:00+01:00",
  stale: false,
  results: [
    {
      station_id: "89064",
      station: "JCI",
      data: [
        { datetime: "2025-10-26T02:00:00+02:00", wind_speed: 3.5, temperature: -2.25, count: 6 },
        { datetime: "2025-10-26T02:00:00+01:00", wind_speed: null, temperature: null, count: 0 },
      ],
    },
    {
      station_id: "89070",
      station: "GdC",
      data: [{ datetime: "2025-10-26T02:00:00+02:00", wind_speed: 7, temperature: -3, count: 6 }],
    },
  ],
};

const FILTERS: Filters = {
  ...DEFAULT_FILTERS,
  from: "2025-10-26",
  to: "2025-10-26",
  fields: ["temperature", "wind_speed"],
};

const SHOWN: Shown = { response: RESPONSE, filters: FILTERS };

const cellsOf = (row: HTMLElement) =>
  within(row)
    .getAllByRole("cell")
    .map((cell) => cell.textContent);

describe("with data", () => {
  test("a heading with the range and the row count", () => {
    render(<DataTable shown={SHOWN} filters={DEFAULT_FILTERS} loading={false} />);

    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent(
      "Hourly values · 26 Oct 2025",
    );
    expect(screen.getByText("2 rows")).toBeInTheDocument();
  });

  test("columns per field and station, wind first, as in the design", () => {
    render(<DataTable shown={SHOWN} filters={DEFAULT_FILTERS} loading={false} />);

    const headers = screen.getAllByRole("columnheader").map((header) => header.textContent);

    expect(headers).toEqual(["Time", "Wind JCI", "Wind GdC", "°C JCI", "°C GdC"]);
  });

  test("the two 02:00 hours are told apart by their offset", () => {
    render(<DataTable shown={SHOWN} filters={DEFAULT_FILTERS} loading={false} />);

    const times = screen.getAllByRole("rowheader").map((header) => header.textContent);

    expect(times).toEqual(["26 Oct 2025 02:00 +02", "26 Oct 2025 02:00 +01"]);
  });

  test("means have two decimals and a true minus sign; missing values say so", () => {
    render(<DataTable shown={SHOWN} filters={DEFAULT_FILTERS} loading={false} />);
    const [first, second] = screen.getAllByRole("row").slice(1);

    expect(cellsOf(first as HTMLElement)).toEqual(["3.50", "7.00", "−2.25", "−3.00"]);
    // GdC has no point at all for the second hour; JCI has one with null values.
    expect(cellsOf(second as HTMLElement)).toEqual(["no data", "no data", "no data", "no data"]);
    expect(within(second as HTMLElement).getAllByRole("cell")[0]).toHaveClass("missing");
  });

  test("raw values keep AEMET's single decimal", () => {
    const raw = { ...RESPONSE, aggregation: "none" as const };

    render(
      <DataTable
        shown={{ response: raw, filters: { ...FILTERS, aggregation: "none" } }}
        filters={DEFAULT_FILTERS}
        loading={false}
      />,
    );

    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent(/^Raw values/);
    expect(cellsOf(screen.getAllByRole("row")[1] as HTMLElement)[0]).toBe("3.5");
  });

  test("one row is singular", () => {
    const oneRow = { ...RESPONSE, results: RESPONSE.results.slice(1) };

    render(
      <DataTable
        shown={{ ...SHOWN, response: oneRow }}
        filters={DEFAULT_FILTERS}
        loading={false}
      />,
    );

    expect(screen.getByText("1 row")).toBeInTheDocument();
  });

  test("the previous rows are dimmed while newer data loads", () => {
    const { container } = render(
      <DataTable shown={SHOWN} filters={DEFAULT_FILTERS} loading={true} />,
    );

    expect(container.querySelector(".table-scroll")).toHaveClass("dimmed");
  });
});

describe("before any data", () => {
  test("loading shows skeleton rows under the requested columns", () => {
    render(<DataTable shown={null} filters={FILTERS} loading={true} />);

    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent("Hourly values");
    expect(screen.getByText("Waiting for rows")).toBeInTheDocument();
    expect(screen.getAllByRole("columnheader")).toHaveLength(5);
    expect(screen.getAllByRole("row")).toHaveLength(1 + 8);
  });

  test("after a failure, the table is empty and says so", () => {
    render(<DataTable shown={null} filters={FILTERS} loading={false} />);

    expect(screen.getByText("No rows loaded")).toBeInTheDocument();
    expect(screen.getAllByRole("row")).toHaveLength(1);
  });
});
