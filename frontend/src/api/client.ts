import type { WeatherResponse } from "./types";

/** Its message is shown to the user as it is, so it must say what to do, never be technical. */
export class ApiError extends Error {
  override name = "ApiError";
}

type Fetch = typeof fetch;

export async function fetchWeather(
  query: URLSearchParams,
  fetchFn: Fetch = fetch,
): Promise<WeatherResponse> {
  let response: Response;
  try {
    response = await fetchFn(`/v1/weather?${query}`);
  } catch {
    throw new ApiError("Could not reach the API. Check that it is running, then retry.");
  }
  if (!response.ok) {
    throw new ApiError(await errorMessage(response));
  }
  return (await response.json()) as WeatherResponse;
}

async function errorMessage(response: Response): Promise<string> {
  switch (response.status) {
    case 422:
      return `The API rejected the filters: ${await validationDetail(response)}.`;
    case 502:
      return "AEMET rejected the request, and the API has no stored data for this range.";
    case 503: {
      const seconds = response.headers.get("Retry-After");
      const when = seconds === null ? "shortly" : `in ${seconds} s`;
      return `AEMET is unavailable and part of this range is not stored yet. Retry ${when}.`;
    }
    default:
      return `The API answered with an unexpected error (HTTP ${response.status}).`;
  }
}

type ValidationBody = { detail?: { msg: string }[] };

async function validationDetail(response: Response): Promise<string> {
  const body = (await response.json()) as ValidationBody;
  return body.detail?.map((problem) => problem.msg).join("; ") ?? "invalid input";
}
