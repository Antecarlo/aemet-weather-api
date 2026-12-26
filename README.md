<div align="center">

# AEMET Antarctic Weather API

**Historical weather from AEMET's two Spanish Antarctic stations, aggregated on the Madrid clock**

[![CI](https://github.com/Antecarlo/aemet-weather-api/actions/workflows/ci.yml/badge.svg)](https://github.com/Antecarlo/aemet-weather-api/actions/workflows/ci.yml)
![Coverage](https://img.shields.io/badge/coverage-high-brightgreen?style=flat-square)
![Python](https://img.shields.io/badge/python-3.13_%7C_3.14_%7C_3.15-3776AB?style=flat-square&logo=python&logoColor=white)
![mypy](https://img.shields.io/badge/mypy-strict-2A6DB2?style=flat-square)
![Ruff](https://img.shields.io/badge/lint-ruff-D7FF64?style=flat-square&logo=ruff&logoColor=black)
![uv](https://img.shields.io/badge/deps-uv-DE5FE9?style=flat-square&logo=uv&logoColor=white)

![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?style=flat-square&logo=fastapi&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-2.14-E92063?style=flat-square&logo=pydantic&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.1_async-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-WAL-003B57?style=flat-square&logo=sqlite&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-3.1-150458?style=flat-square&logo=pandas&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-compose-2496ED?style=flat-square&logo=docker&logoColor=white)

![React](https://img.shields.io/badge/React-19.3-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-7.1_strict-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-8.4-646CFF?style=flat-square&logo=vite&logoColor=white)
![D3](https://img.shields.io/badge/D3-scale_%26_shape-F9A03C?style=flat-square&logo=d3&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-e2e-2EAD33?style=flat-square&logo=playwright&logoColor=white)

</div>

---

A Python web API that serves historical weather data (temperature, pressure, wind speed) from
AEMET's two Spanish Antarctic stations, with time-zone-aware aggregation, a local database and
resilience against a slow or rate-limited source; and a web console that charts and compares
the two stations.

> **Status:** both parts are complete: the API (Part 1) and the console (Part 2).

<p align="center">
  <img src="images/demo.gif" alt="The console: switching from hourly to daily means, then loading the day the clocks went back, where the table shows two 02:00 hours with offsets +02 and +01.">
</p>

| | |
|---|---|
| 🕐 **Time-zone aware** | Hourly, daily and monthly means on the Europe/Madrid clock, correct on daylight-saving days (23- and 25-hour days, the repeated 02:00 hour). |
| 💾 **Local database** | Each month is downloaded from AEMET once and served from SQLite afterwards: a few weeks of stored data answer in tens of milliseconds, a full year of hourly data for both stations in about 3 seconds. |
| 🔄 **Background refresh** | Months that can still change are kept up to date while the app runs, so callers rarely wait for AEMET. |
| 🛡️ **Resilient** | Timeouts, retries with backoff, a concurrency limit, a circuit breaker and one AEMET call per month however many requests need it. If AEMET fails, stored data is still served. |
| 📈 **Console** | Wind, temperature and pressure charts for both stations, with gaps in the data shown, and a table of every value. |
| ✅ **Quality gates** | Strict typing, linting, complexity limits and about 280 tests with high coverage, on every commit and every push. |

## Tech stack

| Layer | Technology | What it does here |
|-------|------------|-------------------|
| **Web API** | ![FastAPI](https://img.shields.io/badge/FastAPI-0.168-009688?style=flat-square&logo=fastapi&logoColor=white) ![Uvicorn](https://img.shields.io/badge/Uvicorn-0.58-2C2C2C?style=flat-square) | Routes, OpenAPI documentation at `/docs`, async server. |
| **Validation & settings** | ![Pydantic](https://img.shields.io/badge/Pydantic-2.14-E92063?style=flat-square&logo=pydantic&logoColor=white) | Query parameters, responses and environment settings; the API key is held as a secret. |
| **AEMET client** | ![httpx](https://img.shields.io/badge/httpx-0.29-3776AB?style=flat-square&logo=python&logoColor=white) | Async HTTP calls with timeouts; retries and circuit breaker are my own small modules. |
| **Aggregation** | ![pandas](https://img.shields.io/badge/pandas-3.1-150458?style=flat-square&logo=pandas&logoColor=white) | Time-zone-aware bucketing and means. |
| **Database** | ![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.1-D71F00?style=flat-square&logo=sqlalchemy&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite-aiosqlite-003B57?style=flat-square&logo=sqlite&logoColor=white) | Async ORM over a SQLite file: three tables in third normal form, upserts, WAL mode. |
| **Testing** | ![pytest](https://img.shields.io/badge/pytest-9.2-0A9EDC?style=flat-square&logo=pytest&logoColor=white) ![respx](https://img.shields.io/badge/respx-0.23-3776AB?style=flat-square) | Unit, specification, integration and API tests, with AEMET mocked. |
| **Code quality** | ![Ruff](https://img.shields.io/badge/Ruff-0.17-D7FF64?style=flat-square&logo=ruff&logoColor=black) ![mypy](https://img.shields.io/badge/mypy-strict-2A6DB2?style=flat-square) ![complexipy](https://img.shields.io/badge/complexipy-max_10-6E6E6E?style=flat-square) ![pre-commit](https://img.shields.io/badge/pre--commit-hooks-FAB040?style=flat-square&logo=precommit&logoColor=black) | Lint and format, strict typing, cognitive-complexity limit, checks before each commit and push. |
| **Console** | ![React](https://img.shields.io/badge/React-19.3-61DAFB?style=flat-square&logo=react&logoColor=black) ![TypeScript](https://img.shields.io/badge/TypeScript-7.1-3178C6?style=flat-square&logo=typescript&logoColor=white) ![Vite](https://img.shields.io/badge/Vite-8.4-646CFF?style=flat-square&logo=vite&logoColor=white) | Single-page app; strict types, development server with a proxy to the API, production build. |
| **Charts** | ![D3](https://img.shields.io/badge/d3--scale_%26_d3--shape-F9A03C?style=flat-square&logo=d3&logoColor=white) | Scales and line paths only; React draws the SVG. |
| **Console testing & quality** | ![Vitest](https://img.shields.io/badge/Vitest-5.1-6E9F18?style=flat-square&logo=vitest&logoColor=white) ![Testing Library](https://img.shields.io/badge/Testing_Library-React-E33332?style=flat-square&logo=testinglibrary&logoColor=white) ![Playwright](https://img.shields.io/badge/Playwright-1.66-2EAD33?style=flat-square&logo=playwright&logoColor=white) ![Biome](https://img.shields.io/badge/Biome-2.6-60A5FA?style=flat-square&logo=biome&logoColor=white) | Component and logic tests as a user sees them, end-to-end tests in a real browser, lint and format. |
| **Serving** | ![nginx](https://img.shields.io/badge/nginx-1.29-009639?style=flat-square&logo=nginx&logoColor=white) | Serves the built console and passes `/v1` to the API. |
| **Tooling & delivery** | ![uv](https://img.shields.io/badge/uv-0.14-DE5FE9?style=flat-square&logo=uv&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-compose-2496ED?style=flat-square&logo=docker&logoColor=white) ![Podman](https://img.shields.io/badge/Podman-compatible-892CA0?style=flat-square&logo=podman&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?style=flat-square&logo=githubactions&logoColor=white) | Locked dependencies, one-command run, CI on three Python versions and for the console. |

## Quick start

You need Docker and an AEMET API key (free, from AEMET's OpenData portal, with a personal
e-mail address).

```bash
cp .env.example .env          # then put your key in AEMET_API_KEY
docker compose up --build
```

With Podman, `podman-compose up --build` does the same. The console opens at
`http://localhost:8080`. The API listens on `http://localhost:8000`; interactive
documentation, where every request can be tried, is at `http://localhost:8000/docs`.
Downloaded data is kept in a Docker volume between runs.

```bash
curl "http://localhost:8000/v1/weather?station=89064&start=2025-10-26T00:00:00&end=2025-10-27T00:00:00&aggregation=daily"
```

**Without Docker** (Python 3.13+ and [uv](https://docs.astral.sh/uv/)), from `backend/`:

```bash
uv sync
uv run poe serve              # development server on http://localhost:8000
uv run poe check              # lint, formatting, types, complexity and tests
```

and, for the console (Node 24), from `frontend/` while the API runs:

```bash
npm ci
npm run dev                   # http://localhost:5173, with /v1 passed to the API
npm run check                 # lint, formatting, types and tests
npm run e2e                   # end-to-end tests in a real browser, with the API mocked
```

## Using the API

`GET /v1/weather`

| Parameter | Values | Notes |
|-----------|--------|-------|
| `station` | `89064` (Juan Carlos I), `89070` (Gabriel de Castilla) | One or more: repeat it or use commas. |
| `start`, `end` | `YYYY-MM-DDTHH:MM:SS`, with or without an offset | Without an offset, the time is Europe/Madrid. `start` is included, `end` is excluded. At most 366 days. |
| `aggregation` | `none`, `hourly`, `daily`, `monthly` | Omitted or empty means `none`: the raw 10-minute readings. |
| `fields` | `temperature`, `pressure`, `wind_speed` | Zero or more; all three when omitted. |

**Daylight saving, with real AEMET data.** Buckets follow the Madrid clock, so the day clocks go
back has a repeated 02:00 hour:

```bash
curl "http://localhost:8000/v1/weather?station=89064&start=2025-10-26T01:00:00%2B02:00&end=2025-10-26T04:00:00%2B01:00&aggregation=hourly&fields=temperature"
```

```json
{
  "aggregation": "hourly",
  "timezone": "Europe/Madrid",
  "start": "2025-10-26T01:00:00+02:00",
  "end": "2025-10-26T04:00:00+01:00",
  "stale": false,
  "results": [
    {
      "station_id": "89064",
      "station": "JCI Estacion meteorologica",
      "data": [
        { "datetime": "2025-10-26T01:00:00+02:00", "temperature": -2.25, "count": 6 },
        { "datetime": "2025-10-26T02:00:00+02:00", "temperature": -2.25, "count": 6 },
        { "datetime": "2025-10-26T02:00:00+01:00", "temperature": -2.32, "count": 6 },
        { "datetime": "2025-10-26T03:00:00+01:00", "temperature": -2.45, "count": 6 }
      ]
    }
  ]
}
```

The same holds for the other daylight-saving cases: 26 October 2025 as a daily bucket is one
row with `count: 150` (25 hours); 30 March 2025 is one row with `count: 138` (23 hours), and
hourly it jumps from `01:00+01:00` to `03:00+02:00`.

**Reading the response.**
- All datetimes are Europe/Madrid, with their offset. Each bucket is labelled with its start.
- `count` (aggregated data only) is the number of readings in the bucket with at least one of
  the requested values: 6 for a full hour, 144 for a normal day. A partial or gappy bucket shows
  a lower number. Each field's mean uses only that field's values, so it can rest on fewer
  readings than `count` when one field is missing more often. A bucket with no values returns
  `null` and `count: 0`.
- `stale: true` means AEMET could not be reached and part of the answer comes from data stored
  earlier.
- Only the requested fields appear. Duplicated stations or fields are returned once.

**Errors.**

| Status | When |
|--------|------|
| `422` | Invalid input, with a message saying what is wrong: unknown station (the valid IDs are listed), malformed date, a local time that does not exist (e.g. `2025-03-30T02:30:00`), `end` not after `start`, a range over 366 days, or an unknown parameter. |
| `503` + `Retry-After` | AEMET is unavailable and part of the range was never stored. |
| `502` | AEMET rejected the request (e.g. an invalid key) and part of the range was never stored. |

When AEMET fails but the data is already stored, the API answers normally, with `stale: true`.

## Using the console

![The console with two weeks of hourly data: the wind chart with the turbine cut-in line, temperature and pressure charts, and the values table.](images/console.png)

Choose the days, stations, aggregation and fields, then **Load data**. The charts and table
keep showing the last answer until a new one arrives, and the status line says when the
filters no longer match what is shown.

- **Times are Madrid's**, whoever opens the page, and keep their offset: on the day the
  clocks go back, the table shows `02:00 +02` and then `02:00 +01`.
- **Gaps are visible:** grey blocks on the charts and "no data" in the table, never a line
  drawn across missing readings.
- **Problems are explained before and after a request:** filters the API would reject (an
  end before the start, more than 31 days of raw data) disable the button with the reason;
  API errors say what happened and, when AEMET is down, when to retry. If the API answers from
  stored data while AEMET is unavailable, a badge says so.
- **The wind chart is the largest**, with a dashed line at 3 m/s, an assumed turbine cut-in
  speed, because the console was designed for comparing the two sites' wind.

While the first answer is on its way, the console shows its layout with placeholders:

![The console loading: a progress bar under the filters, empty charts and skeleton table rows.](images/loading.png)

## Reviewing the code

The API is the required part, so I suggest starting there and following one request through
the backend, in this order:

| # | File | What to look at |
|---|------|-----------------|
| 1 | `backend/app/api/routes/weather.py` | The endpoint, and where service errors become 502 and 503. |
| 2 | `backend/app/services/weather.py` | When a month is read from the database and when it is fetched from AEMET; stale data when AEMET fails. |
| 3 | `backend/app/clients/aemet/client.py` | The two-step AEMET call, with retries, the concurrency limit and the circuit breaker. |
| 4 | `backend/app/processing/buckets.py` | Hourly, daily and monthly buckets on the Madrid clock, including 23- and 25-hour days. |
| 5 | `backend/app/processing/aggregation.py` | Raw readings or bucket means, and the `count` behind each mean. |

The time zone rules are tested on their own in `backend/tests/spec/test_time_zone_rules.py`,
with the challenge's daylight-saving examples. The console in `frontend/` is the optional
part; `frontend/src/App.tsx` is its entry point and can be skimmed.

## How I built it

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
| At most **31 days per AEMET call**. | Fetch and store data in **monthly chunks per station**. |
| AEMET's end date is **inclusive**, and records come **unsorted**. | Sort records and trim the extra end point. My API uses a half-open range `[start, end)`. |
| Errors such as "no data" come back as **HTTP 200**, with the real code in the body. Unknown stations are not rejected. | Check the body's status code, not only HTTP. Validate stations on my side. |
| Missing values are the **string `"NaN"`**. | Treated as missing; never output as NaN. |
| The documented encoding (ISO-8859-15) and the metadata field names are **out of date**. | Follow the real responses. Decode UTF-8 first, then fall back to ISO-8859-15. |
| Only `89064` (Juan Carlos I) and `89070` (Gabriel de Castilla) report temperature, pressure and wind. | Accept these two stations; reject other IDs with a clear message. |
| Rate limit of ~500 calls per short window, reported in a response header. | Log it; storing data locally keeps usage far below it. |

**The intraday use case.** The real endpoint updates yearly, but Axpo's traders work with data
that changes during the day, and the PDF asks for that scenario. The design therefore includes a
**background refresh task** that keeps recent months up to date, so callers read from the local
database and never wait for AEMET.

### 4. Design

**Architecture.** Layers depend inwards only; each box names the technology behind it.

```mermaid
flowchart LR
    Browser([Browser]) -->|HTTP| Web
    Client([Other clients]) -->|HTTP| API

    subgraph Front["Console container"]
        Web["nginx<br/>React build · /v1 proxy"]
    end
    Web -->|/v1| API

    subgraph App["API container"]
        API["API layer<br/>FastAPI · Pydantic"]
        Service["Weather service<br/>freshness · single flight"]
        Processing["Processing<br/>pandas · zoneinfo"]
        Client2["AEMET client<br/>httpx · retries · breaker"]
        Repo["Repository<br/>SQLAlchemy async"]
        Refresh["Background refresh<br/>asyncio task"]

        API --> Service
        Refresh --> Service
        Service --> Processing
        Service --> Client2
        Service --> Repo
    end

    Client2 -->|HTTPS| AEMET[(AEMET OpenData)]
    Repo --> DB[(SQLite<br/>Docker volume)]
```

**How a request is answered.** Each month is downloaded from AEMET once and kept in a local
SQLite database; afterwards, requests are answered from the database.

```mermaid
sequenceDiagram
    actor Client
    participant API as Weather API
    participant DB as SQLite
    participant AEMET

    Client->>API: GET /v1/weather (stations, start, end, aggregation, fields)
    API->>API: Validate input, convert times to UTC
    API->>DB: Which months are already stored?
    opt A month is missing or outdated
        API->>AEMET: Request the month
        AEMET-->>API: 10-minute readings
        API->>DB: Save readings
    end
    API->>DB: Read readings in the range
    API->>API: Aggregate in Europe/Madrid time
    API-->>Client: JSON, one series per station
```

If 50 requests need the same month at once, only one AEMET call is made and the others wait for
it. AEMET calls have a timeout, retries with backoff, a concurrency limit and a circuit breaker
that counts every failed attempt: if AEMET stops answering, a first request for a whole year
gives up after about 20 seconds instead of retrying each of its 26 station-months for minutes.
If AEMET fails, the API answers with the data it already has, marked as stale.

**Keeping data fresh.** A background task runs while the app is up, so new AEMET data is picked
up without any user waiting for it.

```mermaid
sequenceDiagram
    participant Task as Refresh task
    participant AEMET
    participant DB as SQLite

    loop Every hour
        Task->>AEMET: Request months that can still change
        AEMET-->>Task: Readings
        Task->>DB: Save readings
    end
```

**Data model.** Station details are stored once; readings keep only what changes every
10 minutes; a third table remembers which months were already requested, including months with
no data, so AEMET is never asked twice for the same thing.

```mermaid
erDiagram
    STATIONS ||--o{ READINGS : records
    STATIONS ||--o{ FETCHED_MONTHS : tracks

    STATIONS {
        text station_id PK
        text name
        real latitude
        real longitude
        real altitude
    }
    READINGS {
        text station_id PK
        int observed_at PK "UTC"
        real temperature
        real pressure
        real wind_speed
        bool quality_bad
    }
    FETCHED_MONTHS {
        text station_id PK
        text month PK "YYYY-MM"
        int fetched_at
        int records_received
    }
```

**Engineering principles.**
- **SOLID**, composition over inheritance, high cohesion and low coupling: layers depend inwards
  only (API → services → logic, AEMET client, database).
- **Pure core, I/O at the edges:** time handling and aggregation are pure functions, easy to test.
- **Simple, short functions:** complexity limits are enforced automatically.
- **Comments explain why, not what.**
- **Quality gates** run on every commit (pre-commit) and every push (GitHub Actions): lint,
  formatting, strict typing, complexity and tests with a 90 % coverage floor.

**Testing.** About 170 API tests with high coverage, no network access, in four layers:
- **Unit:** time parsing, buckets, aggregation, the AEMET parser, retries and circuit breaker.
- **Specification:** the challenge's rules and daylight-saving examples, named after the
  requirement they check and copied word for word.
- **Integration:** the AEMET client against a mocked AEMET (with a real AEMET sample), the
  database on a real SQLite file, the service and the refresh rules.
- **API:** the whole app over HTTP: validation messages, errors, headers, logging.

CI runs every check on Python 3.13, 3.14 and 3.15.

The console has about 110 tests of its own (Vitest and Testing Library, 90 % coverage floor):
date ranges, time formatting on daylight-saving days, the chart data and gaps, the API's errors,
and each screen state as a user meets it. Two Playwright tests drive the production build in a
real browser with the API mocked: loading, changing filters, and AEMET being unavailable.

**Logging.** One JSON object per line, on standard output. Every line written while handling
a request carries its request ID (sent back in the `X-Request-ID` header), and each request
gets one summary line. AEMET calls, retries, stale answers and refresh runs are logged with
searchable fields.

## Configuration

Settings come from environment variables or `.env`; only the key is required. Every setting is
listed, with its default, in `.env.example`. The ones most worth knowing:

| Setting | Default | Meaning |
|---------|---------|---------|
| `AEMET_API_KEY` | (required) | Sent in a header, never in a URL; never logged. |
| `REFRESH_ENABLED`, `REFRESH_INTERVAL_SECONDS` | `true`, `3600` | Background refresh, and how old a month that can still change may get before it is fetched again. |
| `FINAL_AFTER_DAYS` | `400` | A month fetched this long after it ended is final and never fetched again. AEMET publishes yearly, so a month can fill in up to about a year later. |
| `DROP_BAD_QUALITY` | `true` | Values AEMET flags as bad quality are treated as missing. |
| `ROUND_DECIMALS` | `2` | Decimals of aggregated means; raw values are returned as received. |
| `LOG_FORMAT`, `LOG_LEVEL` | `json`, `INFO` | `text` gives readable lines for local development. |

## What I would change for production

The MVP runs as a single process with no extra infrastructure, so it is easy to review and
run. Each choice below is the simple version of something that has a clear production
upgrade; the code is layered so that each upgrade touches one place.

| Today (MVP) | In production | Why it is not needed yet |
|-------------|---------------|--------------------------|
| **SQLite** file in a Docker volume | **PostgreSQL** with **TimescaleDB** (readings as a time-partitioned hypertable), same schema | One instance and ~105k rows a year. Queries go through SQLAlchemy and stay portable; only two small SQLite-specific pieces in the database layer would change: the upsert statement and the connection settings. |
| Tables created at startup | **Alembic** migrations | The schema has not changed after release yet. |
| Background refresh as an **asyncio task inside the API** | A separate **worker**: **Celery** (with Celery Beat as the scheduler), or a cron job / Azure Functions timer | With several API instances, each would run its own refresh. One scheduler runs it once, and a refresh never competes with requests for the same process. |
| Single flight and circuit breaker **in memory** | **Redis** for a shared lock per station-month, shared breaker state, and Celery's broker | Locks in memory only protect one process. With several instances, Redis makes them coordinate so AEMET is still called once. |
| Structured **JSON logs** with a request ID | **OpenTelemetry**: traces of FastAPI, httpx and SQLAlchemy, metrics (AEMET calls, latency, stale answers, breaker state), exported to Azure Monitor or Grafana | JSON logs already make every event searchable, and they are the format an OpenTelemetry collector ingests. |
| Each request **reads its readings and aggregates them** | **Stored hourly and daily means** (TimescaleDB continuous aggregates), so a year is read as 8,760 rows instead of about 105,000 per station | A full year of hourly data for both stations takes about 3 seconds, fine for a console; a few weeks take tens of milliseconds. |
| **pandas** for aggregation | **Polars**, if volumes grow (many stations, raw data at scale) | Aggregation is one module with records in and buckets out, so swapping libraries touches only that module. |
| API key in a **`.env` file** | A secret store such as **Azure Key Vault** | Nothing else changes: the key is read from settings and never logged. |
| Open API | **Authentication** and a **rate limit per client** | Not asked for in the challenge; FastAPI supports both with little code. |

## Use of AI

I built this project with Claude (Anthropic) through Claude Code as a pair programmer: for
checking AEMET's documentation and behaviour, discussing design options, writing code and tests,
and reviewing them. I made every design decision, reviewed every change before it was committed,
and can explain each part of the code.
