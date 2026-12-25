import { render, screen } from "@testing-library/react";
import { expect, test } from "vitest";
import type { ChartLine } from "./chartData";
import { LineChart } from "./LineChart";

const LINES: ChartLine[] = [
  {
    stationId: "89064",
    points: [
      { time: 0, value: 995 },
      { time: 50, value: 1002 },
      { time: 100, value: 1008 },
    ],
  },
];

function renderChart(props: Partial<Parameters<typeof LineChart>[0]> = {}) {
  render(
    <LineChart
      title="PRESSURE hPa"
      description="Pressure chart"
      size="small"
      lines={LINES}
      gaps={[]}
      timeline={["2026-01-01T00:00:00+01:00"]}
      domain={[0, 100]}
      {...props}
    />,
  );
  return screen.getByRole("img", { name: "Pressure chart" });
}

test("draws one line per station, coloured by station", () => {
  const chart = renderChart();

  const line = chart.querySelector(".line.station-89064");

  expect(line?.getAttribute("d")).toMatch(/^M40,.+L.+L668,/);
});

test("value labels have no thousands separator", () => {
  const chart = renderChart();

  expect(chart).toHaveTextContent("1000");
  expect(chart).not.toHaveTextContent("1,000");
});

test("shows the title and the time labels", () => {
  const chart = renderChart();

  expect(chart).toHaveTextContent("PRESSURE hPa");
  expect(chart).toHaveTextContent("1 Jan");
});

test("a wide gap is labelled with the station; a narrow one only shaded", () => {
  const chart = renderChart({
    gaps: [
      { stationId: "89070", from: 10, to: 60 },
      { stationId: "89064", from: 90, to: 92 },
    ],
  });

  expect(chart.querySelectorAll("rect.gap")).toHaveLength(2);
  expect(chart).toHaveTextContent("GdC no data");
  expect(chart).not.toHaveTextContent("JCI no data");
});

test("a zero-based chart starts at zero and draws its reference line", () => {
  const chart = renderChart({ zeroBased: true, reference: { value: 3, label: "cut-in" } });

  expect(chart).toHaveTextContent("cut-in");
  expect(chart.querySelector(".reference")).not.toBeNull();
  expect(chart.querySelector("g[text-anchor='end']")?.firstChild).toHaveTextContent(/^0$/);
});

test("with no lines it shows the message and no value labels or reference", () => {
  const chart = renderChart({
    lines: [],
    timeline: [],
    message: "loading…",
    reference: { value: 3, label: "cut-in" },
  });

  expect(chart).toHaveTextContent("loading…");
  expect(chart.querySelector("g[text-anchor='end']")?.childElementCount).toBe(0);
  expect(chart).not.toHaveTextContent("cut-in");
});

test("is dimmed while newer data loads", () => {
  expect(renderChart({ dimmed: true })).toHaveClass("dimmed");
});
