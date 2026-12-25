import { act, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, test, vi } from "vitest";
import { App } from "./App";
import { ApiError } from "./api/client";
import type { WeatherResponse } from "./api/types";

const RESPONSE: WeatherResponse = {
  aggregation: "hourly",
  timezone: "Europe/Madrid",
  start: "2026-01-01T00:00:00+01:00",
  end: "2026-01-15T00:00:00+01:00",
  stale: false,
  results: [],
};

/** A fake API whose answers the test releases one by one, to see the loading state. */
function pendingApi() {
  const answers: ((response: WeatherResponse) => void)[] = [];
  const requestWeather = vi.fn(
    () => new Promise<WeatherResponse>((resolve) => answers.push(resolve)),
  );
  const answer = (response: WeatherResponse) => act(async () => answers.shift()?.(response));
  return { requestWeather, answer };
}

async function renderLoaded(response: WeatherResponse = RESPONSE) {
  const requestWeather = vi.fn(async (_query: URLSearchParams) => response);
  render(<App requestWeather={requestWeather} />);
  await screen.findByText("Data matches the filters.");
  return requestWeather;
}

function requestedQuery(api: ReturnType<typeof vi.fn>, call: number): Record<string, string> {
  return Object.fromEntries(api.mock.calls[call]?.[0] as URLSearchParams);
}

const button = () => screen.getByRole("button");
const status = () => screen.getByRole("status");

test("shows the console title", async () => {
  await renderLoaded();

  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
    "Station comparison: Juan Carlos I / Gabriel de Castilla",
  );
});

test("loads the default filters as soon as it opens", async () => {
  const api = await renderLoaded();

  expect(api).toHaveBeenCalledTimes(1);
  expect(requestedQuery(api, 0)).toEqual({
    station: "89064,89070",
    start: "2026-01-01T00:00:00",
    end: "2026-01-15T00:00:00",
    aggregation: "hourly",
    fields: "temperature,pressure,wind_speed",
  });
  expect(button()).toHaveTextContent("Refresh data");
});

test("while loading, the filters and the button are disabled", async () => {
  const { requestWeather, answer } = pendingApi();
  render(<App requestWeather={requestWeather} />);

  expect(status()).toHaveTextContent("Requesting data from the API…");
  expect(button()).toHaveTextContent("Loading…");
  expect(button()).toBeDisabled();
  expect(screen.getByLabelText("From")).toBeDisabled();
  expect(screen.getByRole("checkbox", { name: "Juan Carlos I" })).toBeDisabled();

  await answer(RESPONSE);

  expect(button()).toBeEnabled();
  expect(screen.getByLabelText("From")).toBeEnabled();
});

test("changing a filter only marks the data out of date; the button loads it", async () => {
  const user = userEvent.setup();
  const api = await renderLoaded();

  await user.click(screen.getByRole("radio", { name: "Daily" }));

  expect(status()).toHaveTextContent(
    "Filters changed. Charts and table still show the previous request.",
  );
  expect(button()).toHaveTextContent("Load data");
  expect(api).toHaveBeenCalledTimes(1);

  await user.click(button());

  expect(await screen.findByText("Data matches the filters.")).toBeInTheDocument();
  expect(requestedQuery(api, 1)).toMatchObject({ aggregation: "daily" });
});

test("fields and dates are part of the request", async () => {
  const user = userEvent.setup();
  const api = await renderLoaded();

  await user.click(screen.getByRole("checkbox", { name: "Pressure hPa" }));
  fireEvent.change(screen.getByLabelText("From"), { target: { value: "2026-01-05" } });
  fireEvent.change(screen.getByLabelText("To"), { target: { value: "2026-01-06" } });
  await user.click(button());

  await screen.findByText("Data matches the filters.");
  expect(requestedQuery(api, 1)).toMatchObject({
    start: "2026-01-05T00:00:00",
    end: "2026-01-07T00:00:00",
    fields: "temperature,wind_speed",
  });
});

describe("invalid filters", () => {
  test("say what to fix, and the button cannot be used", async () => {
    const user = userEvent.setup();
    await renderLoaded();

    await user.click(screen.getByRole("checkbox", { name: "Juan Carlos I" }));
    await user.click(screen.getByRole("checkbox", { name: "Gabriel de Castilla" }));

    expect(status()).toHaveTextContent("Choose at least one station.");
    expect(button()).toBeDisabled();
  });

  test("ticking a box again restores the same request", async () => {
    const user = userEvent.setup();
    await renderLoaded();
    const jci = screen.getByRole("checkbox", { name: "Juan Carlos I" });

    await user.click(jci);
    await user.click(jci);

    expect(status()).toHaveTextContent("Data matches the filters.");
  });
});

describe("failures", () => {
  test("show the API's message, and Retry asks again", async () => {
    const user = userEvent.setup();
    const requestWeather = vi
      .fn<(query: URLSearchParams) => Promise<WeatherResponse>>()
      .mockRejectedValueOnce(new ApiError("AEMET is unavailable. Retry in 60 s."))
      .mockResolvedValueOnce(RESPONSE);
    render(<App requestWeather={requestWeather} />);

    expect(await screen.findByText("AEMET is unavailable. Retry in 60 s.")).toBeInTheDocument();
    expect(button()).toHaveTextContent("Retry");

    await user.click(button());

    expect(await screen.findByText("Data matches the filters.")).toBeInTheDocument();
    expect(requestWeather).toHaveBeenCalledTimes(2);
  });

  test("an unreadable response gets a message too", async () => {
    const requestWeather = vi.fn(async () => {
      throw new SyntaxError("Unexpected token <");
    });
    render(<App requestWeather={requestWeather} />);

    expect(
      await screen.findByText(
        "The API sent a response the console could not read. Retry, or check the API logs.",
      ),
    ).toBeInTheDocument();
  });
});

describe("stale badge", () => {
  test("shows when the API served stored data because AEMET failed", async () => {
    await renderLoaded({ ...RESPONSE, stale: true });

    expect(screen.getByText("AEMET unavailable · showing stored data")).toBeInTheDocument();
  });

  test("is absent for fresh data", async () => {
    await renderLoaded();

    expect(screen.queryByText("AEMET unavailable · showing stored data")).not.toBeInTheDocument();
  });
});
