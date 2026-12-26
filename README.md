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
protection against a slow or rate-limited source. It comes with a frontend whose charts compare
the two stations.

<p align="center">
  <img src="images/demo.gif" alt="The frontend: switching from hourly to daily means, then loading the day the clocks went back, where the table shows two 02:00 hours with offsets +02 and +01.">
</p>

| | |
|---|---|
| 🕐 **Time-zone aware** | Hourly, daily and monthly means on the Europe/Madrid clock, correct on daylight-saving days (23- and 25-hour days, the repeated 02:00 hour). |
| 💾 **Local database** | Each month is downloaded from AEMET once and served from SQLite afterwards: a few weeks of stored data answer in tens of milliseconds, a full year of hourly data for both stations in about 3 seconds. |
| 🔄 **Background refresh** | Months that can still change are kept up to date while the app runs, so callers rarely wait for AEMET. |
| 🛡️ **Resilient** | Timeouts, retries with backoff, a concurrency limit, a circuit breaker and one AEMET call per month however many requests need it. If AEMET fails, stored data is still served. |
| 📈 **Frontend** | Wind, temperature and pressure charts for both stations, with gaps in the data shown, and a table of every value. |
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
| **Frontend** | ![React](https://img.shields.io/badge/React-19.3-61DAFB?style=flat-square&logo=react&logoColor=black) ![TypeScript](https://img.shields.io/badge/TypeScript-7.1-3178C6?style=flat-square&logo=typescript&logoColor=white) ![Vite](https://img.shields.io/badge/Vite-8.4-646CFF?style=flat-square&logo=vite&logoColor=white) | Single-page app; strict types, development server with a proxy to the API, production build. |
| **Charts** | ![D3](https://img.shields.io/badge/d3--scale_%26_d3--shape-F9A03C?style=flat-square&logo=d3&logoColor=white) | Scales and line paths only; React draws the SVG. |
| **Frontend testing & quality** | ![Vitest](https://img.shields.io/badge/Vitest-5.1-6E9F18?style=flat-square&logo=vitest&logoColor=white) ![Testing Library](https://img.shields.io/badge/Testing_Library-React-E33332?style=flat-square&logo=testinglibrary&logoColor=white) ![Playwright](https://img.shields.io/badge/Playwright-1.66-2EAD33?style=flat-square&logo=playwright&logoColor=white) ![Biome](https://img.shields.io/badge/Biome-2.6-60A5FA?style=flat-square&logo=biome&logoColor=white) | Component and logic tests as a user sees them, end-to-end tests in a real browser, lint and format. |
| **Serving** | ![nginx](https://img.shields.io/badge/nginx-1.29-009639?style=flat-square&logo=nginx&logoColor=white) | Serves the built frontend and passes `/v1` to the API. |
| **Tooling & delivery** | ![uv](https://img.shields.io/badge/uv-0.14-DE5FE9?style=flat-square&logo=uv&logoColor=white) ![Docker](https://img.shields.io/badge/Docker-compose-2496ED?style=flat-square&logo=docker&logoColor=white) ![Podman](https://img.shields.io/badge/Podman-compatible-892CA0?style=flat-square&logo=podman&logoColor=white) ![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?style=flat-square&logo=githubactions&logoColor=white) | Locked dependencies, one-command run, CI on three Python versions and for the frontend. |

## Quick start

You need Docker and an AEMET API key (free, from AEMET's OpenData portal, with a personal
e-mail address).

```bash
cp .env.example .env          # then put your key in AEMET_API_KEY
docker compose up --build
```

With Podman, `podman-compose up --build` does the same. The frontend opens at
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

and, for the frontend (Node 24), from `frontend/` while the API runs:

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

**Reading the response.** Datetimes are Europe/Madrid with their offset, and each bucket is
labelled with its start. `count` is the number of readings behind each mean (6 for a full hour,
144 for a day), and `stale: true` means part of the answer comes from data stored earlier
because AEMET could not be reached.

**Errors.**

| Status | When |
|--------|------|
| `422` | Invalid input, with a message saying what is wrong: unknown station (the valid IDs are listed), malformed date, a local time that does not exist (e.g. `2025-03-30T02:30:00`), `end` not after `start`, a range over 366 days, or an unknown parameter. |
| `503` + `Retry-After` | AEMET is unavailable and part of the range was never stored. |
| `502` | AEMET rejected the request (e.g. an invalid key) and part of the range was never stored. |

When AEMET fails but the data is already stored, the API answers normally, with `stale: true`.

## Using the frontend

![The frontend with two weeks of hourly data: the wind chart with the turbine cut-in line, temperature and pressure charts, and the values table.](images/console.png)

Choose the days, stations, aggregation and fields, then **Load data**. Times are always
Madrid's, gaps in the data are shown rather than drawn over, and errors say what happened and
when to retry.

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
with the challenge's daylight-saving examples. The frontend in `frontend/` is the optional
part; `frontend/src/App.tsx` is its entry point and can be skimmed.

## Design

**Architecture.** Layers depend inwards only; each box names the technology behind it.

```mermaid
flowchart LR
    Browser([Browser]) -->|HTTP| Web
    Client([Other clients]) -->|HTTP| API

    subgraph Front["Frontend container"]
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

**Testing.** About 170 tests for the API and 110 for the frontend, none of them calling AEMET.
The ones to read first are the specification tests, which check the challenge's rules and
daylight-saving examples one by one. CI runs every check on Python 3.13, 3.14 and 3.15, and
two Playwright tests drive the frontend in a real browser.

**Logging.** One JSON object per line, each carrying the request ID, which is also returned in
the `X-Request-ID` header.

## Decisions and trade-offs

- **Whole months from AEMET.** AEMET allows at most 31 days per call, so I fetch one station
  and one UTC month at a time and store the raw readings in order to take advantage of the request. The first request for a single day
  takes about a second, and after that, any range in that month is served from the database.
- **Stale data rather than an error.** If AEMET fails, the service answers with what is stored and mark it
  `stale`. Only a month that was never stored gives a 503.
- **Designed for the brief, not only for today's data.** AEMET actually publishes once a year,
  but the brief describes data that changes during the day, so a background task refreshes
  months that can still change every hour. I think this is also closer to Axpo's use cases.
- **Half-open ranges.** `end` is excluded, so consecutive ranges never overlap. AEMET's own end
  date is inclusive, so its extra reading is dropped.

## Configuration

Only `AEMET_API_KEY` is required. Every other setting is listed with its default in
`.env.example`.

## What I would change for production

The MVP runs as a single process with no extra infrastructure, so it is easy to review and
run. Each choice below is the simple version of something that has a clear production
upgrade; the code is layered so that each upgrade touches one place.

| Today (MVP) | In production |
|-------------|---------------|
| **SQLite** file in a Docker volume | **PostgreSQL** with **TimescaleDB** (readings as a time-partitioned hypertable), same schema |
| Tables created at startup | **Alembic** migrations |
| Background refresh as an **asyncio task inside the API** | A separate **worker**: **Celery** (with Celery Beat as the scheduler), or a cron job / Azure Functions timer |
| Single flight and circuit breaker **in memory** | **Redis** for a shared lock per station-month, shared breaker state, and Celery's broker |
| Structured **JSON logs** with a request ID | **OpenTelemetry**: traces of FastAPI, httpx and SQLAlchemy, metrics (AEMET calls, latency, stale answers, breaker state), exported to Azure Monitor or Grafana |
| Each request **reads its readings and aggregates them** | **Stored hourly and daily means** (TimescaleDB continuous aggregates), so a year is read as 8,760 rows instead of about 105,000 per station |
| **pandas** for aggregation | **Polars**, if volumes grow (many stations, raw data at scale) |
| API key in a **`.env` file** | A secret store such as **Azure Key Vault** |
| Open API | **Authentication** and a **rate limit per client** |

## Use of AI

I built this project with Claude (Anthropic) through Claude Code as a pair programmer: for
checking AEMET's documentation and behaviour, discussing design options, writing code and tests,
and reviewing them. I made every design decision and reviewed every change before it was
committed.
