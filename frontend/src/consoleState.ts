import type { WeatherResponse } from "./api/types";
import { type Filters, filtersProblem } from "./filters";

/** A response with the filters it was requested with, which the filter bar may no longer show. */
export type Shown = { response: WeatherResponse; filters: Filters };

export type ConsoleState = {
  filters: Filters;
  requested: Filters;
  // Kept when a later request fails, so the user still sees the last good data.
  shown: Shown | null;
  loading: boolean;
  error: string | null;
};

export type ConsoleAction =
  | { type: "edit"; filters: Filters }
  | { type: "request"; filters: Filters }
  | { type: "success"; response: WeatherResponse }
  | { type: "failure"; message: string };

/** The console loads as soon as it opens, so it starts out loading the default filters. */
export function initialState(filters: Filters): ConsoleState {
  return { filters, requested: filters, shown: null, loading: true, error: null };
}

export function consoleReducer(state: ConsoleState, action: ConsoleAction): ConsoleState {
  switch (action.type) {
    case "edit":
      return { ...state, filters: action.filters };
    case "request":
      return { ...state, requested: action.filters, loading: true, error: null };
    case "success":
      // The button is disabled while loading, so `requested` is still this response's filters.
      return {
        ...state,
        loading: false,
        shown: { response: action.response, filters: state.requested },
      };
    case "failure":
      return { ...state, loading: false, error: action.message };
  }
}

export type Tone = "muted" | "normal" | "warning" | "error";

export type Status = {
  message: string;
  tone: Tone;
  action: string;
  emphasised: boolean;
  enabled: boolean;
};

/**
 * One place decides what the status line and button say, in priority order, so the screen
 * can never show two states at once.
 */
export function statusOf(state: ConsoleState): Status {
  if (state.loading) {
    return {
      message: "Requesting data from the API…",
      tone: "normal",
      action: "Loading…",
      emphasised: false,
      enabled: false,
    };
  }
  const problem = filtersProblem(state.filters);
  if (problem) {
    return {
      message: problem,
      tone: "warning",
      action: "Load data",
      emphasised: false,
      enabled: false,
    };
  }
  if (!sameFilters(state.filters, state.requested)) {
    return {
      message: state.shown
        ? "Filters changed. Charts and table still show the previous request."
        : "Filters changed.",
      tone: "warning",
      action: "Load data",
      emphasised: true,
      enabled: true,
    };
  }
  if (state.error) {
    return {
      message: state.error,
      tone: "error",
      action: "Retry",
      emphasised: true,
      enabled: true,
    };
  }
  return {
    message: "Data matches the filters.",
    tone: "muted",
    action: "Refresh data",
    emphasised: false,
    enabled: true,
  };
}

// Filters only ever hold plain values in a fixed order, so their JSON compares them exactly.
function sameFilters(a: Filters, b: Filters): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}
