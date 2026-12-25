import { describe, expect, test } from "vitest";
import { ApiError, fetchWeather } from "./client";
import type { WeatherResponse } from "./types";

const QUERY = new URLSearchParams({ station: "89064", aggregation: "hourly" });

const BODY: WeatherResponse = {
  aggregation: "hourly",
  timezone: "Europe/Madrid",
  start: "2026-01-01T00:00:00+01:00",
  end: "2026-01-01T01:00:00+01:00",
  stale: false,
  results: [{ station_id: "89064", station: "JCI", data: [] }],
};

function answering(response: Response) {
  const requested: string[] = [];
  const fetchFn = async (url: string | URL | Request) => {
    requested.push(String(url));
    return response;
  };
  return { fetchFn: fetchFn as typeof fetch, requested };
}

async function failure(response: Response): Promise<string> {
  const { fetchFn } = answering(response);
  const error = await fetchWeather(QUERY, fetchFn).catch((caught: unknown) => caught);
  expect(error).toBeInstanceOf(ApiError);
  return (error as ApiError).message;
}

test("requests the weather endpoint with the query and returns the body", async () => {
  const { fetchFn, requested } = answering(Response.json(BODY));

  const body = await fetchWeather(QUERY, fetchFn);

  expect(body).toEqual(BODY);
  expect(requested).toEqual(["/v1/weather?station=89064&aggregation=hourly"]);
});

describe("error messages", () => {
  test("422 lists what the API rejected", async () => {
    const body = { detail: [{ msg: "unknown station" }, { msg: "bad date" }] };

    const message = await failure(Response.json(body, { status: 422 }));

    expect(message).toBe("The API rejected the filters: unknown station; bad date.");
  });

  test("422 without details still says it was rejected", async () => {
    const message = await failure(Response.json({}, { status: 422 }));

    expect(message).toBe("The API rejected the filters: invalid input.");
  });

  test("503 gives the retry delay from Retry-After", async () => {
    const response = Response.json({}, { status: 503, headers: { "Retry-After": "60" } });

    const message = await failure(response);

    expect(message).toBe(
      "AEMET is unavailable and part of this range is not stored yet. Retry in 60 s.",
    );
  });

  test("503 without Retry-After", async () => {
    const message = await failure(Response.json({}, { status: 503 }));

    expect(message).toContain("Retry shortly.");
  });

  test("502 says AEMET rejected the request", async () => {
    const message = await failure(Response.json({}, { status: 502 }));

    expect(message).toBe(
      "AEMET rejected the request, and the API has no stored data for this range.",
    );
  });

  test("any other status shows the code", async () => {
    const message = await failure(Response.json({}, { status: 500 }));

    expect(message).toBe("The API answered with an unexpected error (HTTP 500).");
  });

  test("a proxy's 502 page means the API is down, not that AEMET rejected the request", async () => {
    const proxyPage = new Response("Bad Gateway", {
      status: 502,
      headers: { "Content-Type": "text/plain" },
    });

    const message = await failure(proxyPage);

    expect(message).toBe("Could not reach the API. Check that it is running, then retry.");
  });

  test("a network failure says the API could not be reached", async () => {
    const fetchFn = (async () => {
      throw new TypeError("Failed to fetch");
    }) as typeof fetch;

    const error = await fetchWeather(QUERY, fetchFn).catch((caught: unknown) => caught);

    expect((error as ApiError).message).toBe(
      "Could not reach the API. Check that it is running, then retry.",
    );
  });
});
