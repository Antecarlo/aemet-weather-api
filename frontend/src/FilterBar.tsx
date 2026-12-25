import type { Filters } from "./filters";
import { AGGREGATIONS, FIELDS, STATIONS } from "./stations";

type Props = {
  filters: Filters;
  disabled: boolean;
  onChange: (filters: Filters) => void;
};

export function FilterBar({ filters, disabled, onChange }: Props) {
  const set = <K extends keyof Filters>(key: K, value: Filters[K]) =>
    onChange({ ...filters, [key]: value });

  return (
    <div className="filters">
      <fieldset disabled={disabled}>
        <legend>Date range (Europe/Madrid)</legend>
        <div>
          <input
            type="date"
            aria-label="From"
            value={filters.from}
            onChange={(event) => set("from", event.target.value)}
          />
          <span aria-hidden="true">→</span>
          <input
            type="date"
            aria-label="To"
            value={filters.to}
            onChange={(event) => set("to", event.target.value)}
          />
        </div>
      </fieldset>
      <fieldset disabled={disabled}>
        <legend>Stations</legend>
        <div>
          {STATIONS.map((station) => (
            <label key={station.id} className={`station-${station.id}`}>
              <input
                type="checkbox"
                checked={filters.stations.includes(station.id)}
                onChange={() => set("stations", toggled(STATIONS, filters.stations, station.id))}
              />
              {station.name}
            </label>
          ))}
        </div>
      </fieldset>
      <fieldset disabled={disabled}>
        <legend>Aggregation</legend>
        <div>
          {AGGREGATIONS.map((aggregation) => (
            <label key={aggregation.id}>
              <input
                type="radio"
                name="aggregation"
                checked={filters.aggregation === aggregation.id}
                onChange={() => set("aggregation", aggregation.id)}
              />
              {aggregation.label}
            </label>
          ))}
        </div>
      </fieldset>
      <fieldset disabled={disabled}>
        <legend>Fields</legend>
        <div>
          {FIELDS.map((field) => (
            <label key={field.id}>
              <input
                type="checkbox"
                checked={filters.fields.includes(field.id)}
                onChange={() => set("fields", toggled(FIELDS, filters.fields, field.id))}
              />
              {field.label}
            </label>
          ))}
        </div>
      </fieldset>
    </div>
  );
}

// Rebuilt in the options' own order, so ticking the same boxes in any order gives the same
// filters, and so the same request.
function toggled<T>(options: readonly { id: T }[], chosen: readonly T[], id: T): T[] {
  const next = chosen.includes(id) ? chosen.filter((item) => item !== id) : [...chosen, id];
  return options.map((option) => option.id).filter((item) => next.includes(item));
}
