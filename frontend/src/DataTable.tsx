import type { Field, StationId } from "./api/types";
import type { Shown } from "./consoleState";
import type { Filters } from "./filters";
import { aggregationById, stationById } from "./options";
import { decimalsFor, formatDayRange, formatTime, formatValue, toRows } from "./series";

/** Same order and short names as the mockup: wind first, as on the charts. */
const COLUMNS: readonly { field: Field; label: string }[] = [
  { field: "wind_speed", label: "Wind" },
  { field: "temperature", label: "°C" },
  { field: "pressure", label: "hPa" },
];

/** As many skeleton rows as the loading mockup shows; fixed keys, as they have no data. */
const SKELETON_ROWS = Array.from({ length: 8 }, (_, index) => `skeleton-${index}`);

type Column = { key: string; field: Field; stationId: StationId; label: string };

type Props = {
  shown: Shown | null;
  // Lays out the empty table before any data has arrived.
  filters: Filters;
  loading: boolean;
};

export function DataTable({ shown, filters, loading }: Props) {
  const { aggregation, fields, stations } = shown?.filters ?? filters;
  const columns: Column[] = COLUMNS.filter((column) => fields.includes(column.field)).flatMap(
    (column) =>
      stations.map((stationId) => ({
        key: `${column.field}-${stationId}`,
        field: column.field,
        stationId,
        label: `${column.label} ${stationById(stationId).short}`,
      })),
  );
  const rows = shown ? toRows(shown.response.results) : [];
  const title = `${aggregationById(aggregation).adjective} values`;

  return (
    <>
      <div className="table-heading">
        <h2>
          {shown ? `${title} · ${formatDayRange(shown.filters.from, shown.filters.to)}` : title}
        </h2>
        <span className="tone-muted">{rowCount(shown ? rows.length : null, loading)}</span>
      </div>
      <div className={`table-scroll${shown && loading ? " dimmed" : ""}`}>
        <table className="data-table">
          <thead>
            <tr>
              <th scope="col">Time</th>
              {columns.map((column) => (
                <th key={column.key} scope="col">
                  {column.label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {shown
              ? rows.map((row) => (
                  <tr key={row.datetime}>
                    <th scope="row">{formatTime(row.datetime, shown.response.aggregation)}</th>
                    {columns.map((column) => (
                      <Cell
                        key={column.key}
                        value={row.points[column.stationId]?.[column.field]}
                        decimals={decimalsFor(shown.response.aggregation)}
                      />
                    ))}
                  </tr>
                ))
              : loading && <SkeletonRows columns={columns} />}
          </tbody>
        </table>
      </div>
    </>
  );
}

function Cell({ value, decimals }: { value: number | null | undefined; decimals: number }) {
  const shown = formatValue(value, decimals);
  return shown === null ? <td className="missing">no data</td> : <td>{shown}</td>;
}

function SkeletonRows({ columns }: { columns: readonly Column[] }) {
  return SKELETON_ROWS.map((row) => (
    <tr key={row}>
      {["time", ...columns.map((column) => column.key)].map((cell) => (
        <td key={cell}>
          <div className="skeleton" />
        </td>
      ))}
    </tr>
  ));
}

function rowCount(count: number | null, loading: boolean): string {
  if (count === null) {
    return loading ? "Waiting for rows" : "No rows loaded";
  }
  return `${count} ${count === 1 ? "row" : "rows"}`;
}
