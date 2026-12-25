import { describe, expect, test } from "vitest";
import type { WeatherResponse } from "./api/types";
import { type ConsoleState, consoleReducer, initialState, statusOf } from "./consoleState";
import { DEFAULT_FILTERS } from "./filters";

const RESPONSE = { stale: false, results: [] } as unknown as WeatherResponse;
const OTHER_FILTERS = { ...DEFAULT_FILTERS, aggregation: "daily" } as const;

function stateAfter(...actions: Parameters<typeof consoleReducer>[1][]): ConsoleState {
  return actions.reduce(consoleReducer, initialState(DEFAULT_FILTERS));
}

describe("consoleReducer", () => {
  test("starts out loading the initial filters", () => {
    expect(initialState(DEFAULT_FILTERS)).toMatchObject({
      requested: DEFAULT_FILTERS,
      loading: true,
    });
  });

  test("a request remembers the filters it was made with and clears the last error", () => {
    const state = stateAfter(
      { type: "failure", message: "down" },
      { type: "edit", filters: OTHER_FILTERS },
      { type: "request", filters: OTHER_FILTERS },
    );

    expect(state).toMatchObject({ requested: OTHER_FILTERS, loading: true, error: null });
  });

  test("a failure keeps the last good response", () => {
    const state = stateAfter(
      { type: "success", response: RESPONSE },
      { type: "request", filters: DEFAULT_FILTERS },
      { type: "failure", message: "down" },
    );

    expect(state).toMatchObject({ loading: false, error: "down" });
    expect(state.shown?.response).toBe(RESPONSE);
  });
});

describe("statusOf", () => {
  test("loading", () => {
    expect(statusOf(stateAfter())).toEqual({
      message: "Requesting data from the API…",
      tone: "normal",
      action: "Loading…",
      emphasised: false,
      enabled: false,
    });
  });

  test("data matches the filters", () => {
    const status = statusOf(stateAfter({ type: "success", response: RESPONSE }));

    expect(status).toMatchObject({ message: "Data matches the filters.", action: "Refresh data" });
    expect(status).toMatchObject({ emphasised: false, enabled: true });
  });

  test("filters changed after data was shown", () => {
    const status = statusOf(
      stateAfter({ type: "success", response: RESPONSE }, { type: "edit", filters: OTHER_FILTERS }),
    );

    expect(status).toEqual({
      message: "Filters changed. Charts and table still show the previous request.",
      tone: "warning",
      action: "Load data",
      emphasised: true,
      enabled: true,
    });
  });

  test("filters changed with no data shown yet", () => {
    const status = statusOf(
      stateAfter({ type: "failure", message: "down" }, { type: "edit", filters: OTHER_FILTERS }),
    );

    expect(status.message).toBe("Filters changed.");
  });

  test("invalid filters disable the button and say what to fix", () => {
    const filters = { ...DEFAULT_FILTERS, stations: [] };

    const status = statusOf(
      stateAfter({ type: "success", response: RESPONSE }, { type: "edit", filters }),
    );

    expect(status).toMatchObject({
      message: "Choose at least one station.",
      tone: "warning",
      enabled: false,
    });
  });

  test("a failed request offers a retry", () => {
    const status = statusOf(stateAfter({ type: "failure", message: "AEMET is unavailable." }));

    expect(status).toEqual({
      message: "AEMET is unavailable.",
      tone: "error",
      action: "Retry",
      emphasised: true,
      enabled: true,
    });
  });
});

test("a response is shown with the filters it was requested with", () => {
  const state = stateAfter(
    { type: "edit", filters: OTHER_FILTERS },
    { type: "request", filters: OTHER_FILTERS },
    { type: "success", response: RESPONSE },
    { type: "edit", filters: DEFAULT_FILTERS },
  );

  expect(state.shown?.filters).toEqual(OTHER_FILTERS);
});
