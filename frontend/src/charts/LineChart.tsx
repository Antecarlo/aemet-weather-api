import { scaleLinear } from "d3-scale";
import { line } from "d3-shape";
import { stationById } from "../stations";
import { type ChartLine, type ChartPoint, type Gap, timeTicks } from "./chartData";

// The mockup's two chart frames, in its own SVG units; the SVG scales to the page width.
const FRAMES = {
  large: {
    width: 1376,
    height: 412,
    left: 48,
    right: 1368,
    top: 24,
    bottom: 384,
    titleY: 14,
    tickLabelY: 404,
    yTicks: 4,
    timeTicks: 14,
    stroke: 1.5,
  },
  small: {
    width: 676,
    height: 188,
    left: 40,
    right: 668,
    top: 24,
    bottom: 162,
    titleY: 10,
    tickLabelY: 182,
    yTicks: 3,
    timeTicks: 7,
    stroke: 1.2,
  },
} as const;

/** A gap label needs this much room (SVG units) to fit without overlapping its neighbours. */
const MIN_LABELLED_GAP = 60;

type Props = {
  title: string;
  description: string;
  size: keyof typeof FRAMES;
  lines: ChartLine[];
  gaps: Gap[];
  // Every datetime in the data, in time order; the time labels are picked from it.
  timeline: readonly string[];
  domain: [number, number];
  // Speeds start at zero; temperature and pressure would be flattened by it.
  zeroBased?: boolean;
  reference?: { value: number; label: string };
  message?: string;
  dimmed?: boolean;
};

export function LineChart(props: Props) {
  const { title, description, size, lines, gaps, timeline, domain, reference, message } = props;
  const frame = FRAMES[size];
  const ticks = timeTicks(timeline, frame.timeTicks);
  const x = scaleLinear().domain(domain).range([frame.left, frame.right]);
  const values = valuesOf(lines, props.zeroBased ? [0, reference?.value] : [reference?.value]);
  const y = scaleLinear()
    .domain(values.length ? [lowest(values), highest(values)] : [0, 1])
    .nice(frame.yTicks)
    .range([frame.bottom, frame.top]);
  const yTicks = values.length ? y.ticks(frame.yTicks) : [];
  // "~f": no thousands separator, so pressure reads 1000 as in the mockup, not 1,000.
  const formatY = y.tickFormat(frame.yTicks, "~f");
  const path = line<ChartPoint>()
    .defined((point) => point.value !== null)
    .x((point) => x(point.time))
    // `defined` keeps nulls away from here; the fallback only satisfies the type checker.
    .y((point) => y(point.value ?? 0));

  return (
    <svg
      viewBox={`0 0 ${frame.width} ${frame.height}`}
      className={`chart chart-${size}${props.dimmed ? " dimmed" : ""}`}
      role="img"
      aria-label={description}
    >
      {gaps.map((gap) => (
        <rect
          key={`${gap.stationId}-${gap.from}`}
          className="gap"
          x={x(gap.from)}
          y={frame.top}
          width={x(gap.to) - x(gap.from)}
          height={frame.bottom - frame.top}
        />
      ))}
      <path
        className="grid"
        d={yTicks
          .filter((tick) => tick !== y.domain()[0])
          .map((tick) => `M${frame.left} ${y(tick)}H${frame.right}`)
          .join("")}
      />
      {size === "large" && (
        <path
          className="grid-faint"
          d={ticks.map((tick) => `M${x(tick.time)} ${frame.top}V${frame.bottom}`).join("")}
        />
      )}
      <path className="axis" d={`M${frame.left} ${frame.bottom}H${frame.right}`} />
      {reference && values.length > 0 && (
        <path className="reference" d={`M${frame.left} ${y(reference.value)}H${frame.right}`} />
      )}
      <text x={frame.left + 4} y={frame.titleY}>
        {title}
      </text>
      <g textAnchor="end">
        {yTicks.map((tick) => (
          <text key={tick} x={frame.left - 8} y={y(tick) + 4}>
            {formatY(tick)}
          </text>
        ))}
      </g>
      <g fill="none" strokeLinejoin="round" strokeWidth={frame.stroke}>
        {lines.map((chartLine) => (
          <path
            key={chartLine.stationId}
            className={`line station-${chartLine.stationId}`}
            // d3 returns null only when drawing to a canvas, never for SVG.
            d={path(chartLine.points) ?? ""}
          />
        ))}
      </g>
      {/* After the lines, which SVG would otherwise paint over it. */}
      {reference && values.length > 0 && (
        <text className="halo" x={frame.right - 2} y={y(reference.value) - 5} textAnchor="end">
          {reference.label}
        </text>
      )}
      {gaps.map((gap, index) => {
        const width = x(gap.to) - x(gap.from);
        return width < MIN_LABELLED_GAP ? null : (
          <text
            key={`${gap.stationId}-${gap.from}-label`}
            x={x(gap.from) + width / 2}
            y={frame.top + 16 + (index % 2) * 14}
            textAnchor="middle"
          >
            {`${stationById(gap.stationId).short} no data`}
          </text>
        );
      })}
      {ticks.map((tick) => (
        <text key={tick.time} x={x(tick.time)} y={frame.tickLabelY}>
          {tick.label}
        </text>
      ))}
      {message && (
        <text
          x={(frame.left + frame.right) / 2}
          y={(frame.top + frame.bottom) / 2}
          textAnchor="middle"
        >
          {message}
        </text>
      )}
    </svg>
  );
}

function valuesOf(lines: readonly ChartLine[], extra: readonly (number | undefined)[]): number[] {
  const measured = lines.flatMap((chartLine) =>
    chartLine.points.flatMap((point) => (point.value === null ? [] : [point.value])),
  );
  return measured.length ? [...measured, ...extra.filter((value) => value !== undefined)] : [];
}

// Reduced rather than spread into Math.min, which fails beyond about 100,000 arguments.
function lowest(values: readonly number[]): number {
  return values.reduce((low, value) => Math.min(low, value));
}

function highest(values: readonly number[]): number {
  return values.reduce((high, value) => Math.max(high, value));
}
