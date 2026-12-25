import type { ComponentProps } from "react";
import type { Aggregation, Field, StationResult } from "../api/types";
import type { Shown } from "../consoleState";
import { coverage, toRows } from "../series";
import { STATIONS, stationById } from "../stations";
import { chartLines, gaps } from "./chartData";
import { LineChart } from "./LineChart";

type ChartSpec = { field: Field; title: string; name: string; size: "large" | "small" };

/** Wind leads: it drives wind generation, which is what the console is for. */
const CHARTS: readonly ChartSpec[] = [
  { field: "wind_speed", title: "WIND SPEED m/s", name: "wind speed", size: "large" },
  { field: "temperature", title: "TEMPERATURE °C", name: "temperature", size: "small" },
  { field: "pressure", title: "PRESSURE hPa", name: "pressure", size: "small" },
];

/** Where a turbine typically starts generating; an assumption, so the label says so. */
const CUT_IN = { value: 3, label: "cut-in 3 m/s (assumed)" };

const AGGREGATION_NAME: Record<Aggregation, { adjective: string; unit: string }> = {
  none: { adjective: "Raw", unit: "readings" },
  hourly: { adjective: "Hourly", unit: "h" },
  daily: { adjective: "Daily", unit: "d" },
  monthly: { adjective: "Monthly", unit: "months" },
};

type ChartProps = ComponentProps<typeof LineChart> & { key: Field };

type Props = {
  shown: Shown | null;
  // Lays out the empty charts before any data has arrived.
  fields: readonly Field[];
  loading: boolean;
};

export function Charts({ shown, fields, loading }: Props) {
  const charts = shown ? dataCharts(shown, loading) : emptyCharts(fields, loading);
  return (
    <>
      {shown ? <Legend shown={shown} charts={charts} /> : <EmptyLegend loading={loading} />}
      {charts
        .filter((chart) => chart.size === "large")
        .map(({ key, ...chart }) => (
          <LineChart key={key} {...chart} />
        ))}
      <div className="chart-row">
        {charts
          .filter((chart) => chart.size === "small")
          .map(({ key, ...chart }) => (
            <LineChart key={key} {...chart} />
          ))}
      </div>
    </>
  );
}

function dataCharts({ response, filters }: Shown, loading: boolean): ChartProps[] {
  const domain: [number, number] = [Date.parse(response.start), Date.parse(response.end)];
  const timeline = toRows(response.results).map((row) => row.datetime);
  const names = response.results.map((result) => stationById(result.station_id).name);
  const where = `at ${names.join(" and ")}`;
  return visibleCharts(filters.fields).map((spec) => {
    const lines = chartLines(response.results, spec.field, response.aggregation);
    const chartGaps = lines.flatMap((chartLine) => gaps(chartLine, ...domain));
    const gapNote = chartGaps.length
      ? `, with ${chartGaps.length} ${chartGaps.length === 1 ? "gap" : "gaps"} in the data`
      : "";
    return {
      key: spec.field,
      title: spec.title,
      description: `${AGGREGATION_NAME[response.aggregation].adjective} ${spec.name} ${where}${gapNote}`,
      size: spec.size,
      lines,
      gaps: chartGaps,
      timeline,
      domain,
      dimmed: loading,
      ...(spec.field === "wind_speed" && { zeroBased: true, reference: CUT_IN }),
    };
  });
}

/** Empty frames in the loading mockup's style, so the page does not jump when data arrives. */
function emptyCharts(fields: readonly Field[], loading: boolean): ChartProps[] {
  return visibleCharts(fields).map((spec) => {
    const message = placeholder(spec, loading);
    return {
      key: spec.field,
      title: spec.title,
      description: `${spec.name} chart: ${message}`,
      size: spec.size,
      lines: [],
      gaps: [],
      timeline: [],
      domain: [0, 1],
      message,
    };
  });
}

function placeholder(spec: ChartSpec, loading: boolean): string {
  if (!loading) {
    return "No data loaded.";
  }
  return spec.size === "large" ? `loading ${spec.name}…` : "loading…";
}

function visibleCharts(fields: readonly Field[]): ChartSpec[] {
  return CHARTS.filter((spec) => fields.includes(spec.field));
}

function Legend({ shown, charts }: { shown: Shown; charts: readonly ChartProps[] }) {
  const unit = AGGREGATION_NAME[shown.response.aggregation].unit;
  return (
    <div className="legend">
      {shown.response.results.map((result: StationResult) => {
        const { withData, total } = coverage(result, shown.filters.fields);
        return (
          <span key={result.station_id} className={`station-${result.station_id}`}>
            ━ {stationById(result.station_id).name} ({withData}/{total} {unit})
          </span>
        );
      })}
      {charts.some((chart) => chart.gaps.length > 0) && (
        <span className="legend-note">Grey blocks: no data</span>
      )}
    </div>
  );
}

function EmptyLegend({ loading }: { loading: boolean }) {
  return (
    <div className="legend">
      {STATIONS.map((station) => (
        <span key={station.id} className={`station-${station.id}`}>
          ━ {station.name} ({loading ? "loading" : "no data"})
        </span>
      ))}
    </div>
  );
}
