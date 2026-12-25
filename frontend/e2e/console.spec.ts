import { expect, type Page, test } from "@playwright/test";

const STATIONS = [
  { station_id: "89064", station: "JCI Estacion meteorologica", offset: 0 },
  { station_id: "89070", station: "GdC Estacion meteorologica", offset: 2 },
];

/** A day of hourly data per station, shaped like the API's answer. */
function weather(aggregation: string) {
  return {
    aggregation,
    timezone: "Europe/Madrid",
    start: "2026-01-01T00:00:00+01:00",
    end: "2026-01-02T00:00:00+01:00",
    stale: false,
    results: STATIONS.map(({ station_id, station, offset }) => ({
      station_id,
      station,
      data: Array.from({ length: 24 }, (_, hour) => ({
        datetime: `2026-01-01T${String(hour).padStart(2, "0")}:00:00+01:00`,
        temperature: 1 + offset,
        pressure: 990 + hour,
        wind_speed: 4 + offset + Math.sin(hour / 3),
        count: 6,
      })),
    })),
  };
}

/** Answers every weather request with `answer` and records the queries it was asked. */
async function mockApi(page: Page, answer: (query: URLSearchParams) => object | number) {
  const queries: URLSearchParams[] = [];
  await page.route("**/v1/weather?**", async (route) => {
    const query = new URL(route.request().url()).searchParams;
    queries.push(query);
    const body = answer(query);
    await (typeof body === "number"
      ? route.fulfill({ status: body, headers: { "Retry-After": "60" }, json: { detail: "down" } })
      : route.fulfill({ json: body }));
  });
  return queries;
}

test("loads on open, then reloads with changed filters only when asked", async ({ page }) => {
  const queries = await mockApi(page, (query) => weather(query.get("aggregation") ?? ""));

  await page.goto("/");

  await expect(page.getByRole("status")).toHaveText("Data matches the filters.");
  await expect(page.getByRole("img")).toHaveCount(3);
  await expect(page.getByText("Hourly values · 1–14 Jan 2026")).toBeVisible();
  await expect(page.getByRole("row")).toHaveCount(1 + 24);

  await page.getByRole("radio", { name: "Daily" }).check();

  await expect(page.getByRole("status")).toHaveText(
    "Filters changed. Charts and table still show the previous request.",
  );
  expect(queries).toHaveLength(1);

  await page.getByRole("button", { name: "Load data" }).click();

  await expect(page.getByRole("status")).toHaveText("Data matches the filters.");
  expect(queries.map((query) => query.get("aggregation"))).toEqual(["hourly", "daily"]);
});

test("when AEMET is unavailable, the previous data stays and Retry asks again", async ({
  page,
}) => {
  let available = true;
  const queries = await mockApi(page, () => (available ? weather("hourly") : 503));
  await page.goto("/");
  await expect(page.getByRole("status")).toHaveText("Data matches the filters.");

  available = false;
  await page.getByRole("button", { name: "Refresh data" }).click();

  await expect(page.getByRole("status")).toHaveText(
    "AEMET is unavailable and part of this range is not stored yet. Retry in 60 s.",
  );
  await expect(page.getByRole("row")).toHaveCount(1 + 24);

  available = true;
  await page.getByRole("button", { name: "Retry" }).click();

  await expect(page.getByRole("status")).toHaveText("Data matches the filters.");
  expect(queries).toHaveLength(3);
});
