import { useCallback, useEffect, useReducer } from "react";
import { ApiError, fetchWeather } from "./api/client";
import type { WeatherResponse } from "./api/types";
import { Charts } from "./charts/Charts";
import { consoleReducer, initialState, statusOf } from "./consoleState";
import { DataTable } from "./DataTable";
import { FilterBar } from "./FilterBar";
import { DEFAULT_FILTERS, type Filters, toSearchParams } from "./filters";
import { StatusBar } from "./StatusBar";

type Props = {
  // A parameter so tests can answer for the API without a network.
  requestWeather?: (query: URLSearchParams) => Promise<WeatherResponse>;
};

export function App({ requestWeather = fetchWeather }: Props) {
  const [state, dispatch] = useReducer(consoleReducer, DEFAULT_FILTERS, initialState);

  const load = useCallback(
    async (filters: Filters) => {
      dispatch({ type: "request", filters });
      try {
        dispatch({ type: "success", response: await requestWeather(toSearchParams(filters)) });
      } catch (error) {
        dispatch({ type: "failure", message: failureMessage(error) });
      }
    },
    [requestWeather],
  );

  useEffect(() => {
    void load(DEFAULT_FILTERS);
  }, [load]);

  return (
    <main className="console">
      <header className="console-header">
        <h1>Station comparison: Juan Carlos I / Gabriel de Castilla</h1>
        {state.shown?.response.stale && (
          <div className="badge">AEMET unavailable · showing stored data</div>
        )}
      </header>
      <FilterBar
        filters={state.filters}
        disabled={state.loading}
        onChange={(filters) => dispatch({ type: "edit", filters })}
      />
      {state.loading && (
        <div className="progress" aria-hidden="true">
          <div className="progress-bar" />
        </div>
      )}
      <StatusBar
        status={statusOf(state)}
        busy={state.loading}
        onAction={() => void load(state.filters)}
      />
      <Charts shown={state.shown} fields={state.filters.fields} loading={state.loading} />
      <DataTable shown={state.shown} filters={state.filters} loading={state.loading} />
    </main>
  );
}

function failureMessage(error: unknown): string {
  return error instanceof ApiError
    ? error.message
    : "The API sent a response the console could not read. Retry, or check the API logs.";
}
