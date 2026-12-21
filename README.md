# AEMET Antarctic Weather API

A Python web API that serves historical weather data (temperature, pressure, wind speed) from
AEMET's two Spanish Antarctic stations, with time-zone-aware aggregation, caching and resilience
against a slow or rate-limited source.

> **Status:** design phase. The API is not implemented yet; this README records how I am
> building the solution, step by step.

## How I am building it

### 1. Study the challenge → specifications
I turned the challenge PDF into a numbered list of requirements and acceptance examples, and
listed what the PDF leaves undefined: for example, whether `end` is inclusive, or what to return
when AEMET is down. Each open design question is recorded with its options, a recommendation
and a status, in the style of lightweight ADRs (*Architecture Decision Records*).

### 2. Verify the source API
Before writing any parser, I checked AEMET against two sources, so as not to build on
assumptions:
- **AEMET's official OpenAPI specification:** endpoint, date format, station IDs, error codes.
- **Real calls** with a small exploratory script: record format, limits, edge cases, and where
  the documentation or the PDF is wrong.

### 3. What I learned

| Finding | Impact on the design |
|---------|----------------------|
| **Data is published yearly**, not "a few times per day" as the PDF says. The latest data is **2026-03-13**, so the PDF's daylight-saving examples (2026) have no real data. | I still design for the PDF's intraday scenario (see below). Daylight-saving tests use synthetic data; demos use real daylight-saving days from 2025. |
| At most **31 days per AEMET call**. | Cache and fetch data in **monthly chunks per station**. |
| AEMET's end date is **inclusive**, and records come **unsorted**. | Sort records and trim the extra end point. My API uses a half-open range `[start, end)`. |
| Errors such as "no data" come back as **HTTP 200**, with the real code in the body. Unknown stations are not rejected. | Check the body's status code, not only HTTP. Validate stations on my side. |
| Missing values are the **string `"NaN"`**. | Treated as missing; never output as NaN. |
| The documented encoding (ISO-8859-15) and the metadata field names are **out of date**. | Follow the real responses. Decode UTF-8 first, then fall back to ISO-8859-15. |
| Only `89064` (Juan Carlos I) and `89070` (Gabriel de Castilla) report temperature, pressure and wind. | Accept these two stations; reject other IDs with a clear message. |
| Rate limit of ~500 calls per short window, reported in a response header. | Log it; caching keeps usage far below it. |

**The intraday use case.** The real endpoint updates yearly, but Axpo's traders work with data
that changes during the day, and the PDF asks for that scenario. The design therefore includes a
**background refresh task**: it periodically fetches only the most recent month per station
(every hour for the PDF scenario, daily for this endpoint), so callers always read from the cache
and never wait for AEMET. Older months are never refetched, and normal cache expiry with stale
data as a fallback remains the safety net if the task or AEMET fails.
