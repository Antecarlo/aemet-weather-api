# AEMET Antarctic Weather API

A Python web API that serves historical weather data (temperature, pressure, wind speed) from
AEMET's two Spanish Antarctic stations, with time-zone-aware aggregation, a local database and
resilience against a slow or rate-limited source.

> **Status:** in development. The design is complete and the project scaffold with its quality
> gates is in place; the API logic is being built step by step.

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

If AEMET fails, the API answers with the data it already has, marked as stale; only when it has
nothing for the requested range does it return `503`.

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
| **pandas** for aggregation | **Polars**, if volumes grow (many stations, raw data at scale) | Aggregation is one module with records in and buckets out, so swapping libraries touches only that module. |
| API key in a **`.env` file** | A secret store such as **Azure Key Vault** | Nothing else changes: the key is read from settings and never logged. |
| Open API | **Authentication** and a **rate limit per client** | Not asked for in the challenge; FastAPI supports both with little code. |
