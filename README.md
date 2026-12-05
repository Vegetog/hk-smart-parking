# ParkLab — Hong Kong Parking Simulator

ParkLab is a full-stack parking simulator built around real Hong Kong car parks, government vacancy feeds, and source-evidenced vehicle specifications. Explore the map, buy a simulated vehicle, park or reserve a space, and follow the resulting charges through parking history and a coin wallet.

For students, players, and transport researchers, it turns public observations into an interactive workflow covering vehicle compatibility, overlapping bookings, competition for the last space, and settlement between drivers and operators.

## Table of Contents

- [Features and Demo](#features-and-demo)
- [Tech Stack](#tech-stack)
- [Architecture and Project Structure](#architecture-and-project-structure)
- [Prerequisites and Environment Variables](#prerequisites-and-environment-variables)
- [Installation and Running Locally](#installation-and-running-locally)
- [Usage and API / Workflows](#usage-and-api--workflows)
- [Deployment, Testing, and Contributing](#deployment-testing-and-contributing)

## Features and Demo

| Capability | What you can do |
| --- | --- |
| Explore real car parks | Search by name or district and filter by vehicle type, height, price, and availability. |
| Manage a garage | Buy and recycle vehicles across P/M/L/H/C/T/B categories. |
| Park immediately | Start a stay, settle its charge, and inspect billing details. |
| Reserve a time | Book, track, and cancel future parking intervals. |
| Operate car parks | Claim operating rights and earn income from other players’ stays. |
| Review history and wallets | Follow parking activity, purchases, charges, income, and balances. |
| Exercise concurrent workflows | Try overlapping bookings and simultaneous requests for the last space. |

### Explore the map

![ParkLab map with car park search, filters, source availability, and Lands Department basemap](docs/images/explore-map.png)

### Inspect a car park

![Aberdeen Car Park details with source timestamps, hourly rates, height information, and local availability](docs/images/car-park-details.png)

<details>
<summary>See the garage, reservations, parking history, and wallet</summary>

**Vehicle catalogue and garage**

![Owned vehicle and vehicle catalogue with variant heights, purchase prices, and recycling values](docs/images/garage.png)

**Reservations**

![A scheduled reservation with its time interval, vehicle, and cancellation action](docs/images/reservations.png)

**Parking history**

![Completed parking session with a free short-stay charge and recorded duration](docs/images/parking-history.png)

**Coin wallet**

![Coin wallet showing the signup grant, vehicle purchase, recycling credit, and running balances](docs/images/coin-wallet.png)

</details>

Screenshots show the Docker application with real source data and simulated activity. Run it at [localhost:8080](http://127.0.0.1:8080) using the instructions below.

## Tech Stack

| Layer | Technology | Purpose |
| --- | --- | --- |
| Frontend | React / React DOM 19.3.0, TypeScript 7.0.2 | Single-page interface and typed API models |
| Frontend tooling | Vite 8.3.2, Node.js 24 build image, npm | Development server and production build |
| Client data and maps | TanStack Query 5.104.0, OpenLayers 10.10.0 | Request caching, refreshes, map tiles, and markers |
| Backend | Python 3.12, Django 5.2.17, Gunicorn 23.0.0 | JSON API, business rules, and application server |
| Database | MySQL 8.4, InnoDB, mysqlclient 2.3.0 | Relational storage, transactions, constraints, and indexes |
| Data ingestion | HTTPX 0.28.1, Beautiful Soup 4.15.0, Pydantic 2.13.5, Poppler | Source retrieval, text extraction, and validation |
| LLM | Google Gemini API, default `gemini-3.1-flash-lite` | Candidate tariff, opening-hour, and vehicle-height extraction |
| Runtime and verification | Docker Compose v2, nginx `alpine`, uv 0.12.6 in the backend image, pytest 8.4.2, Ruff 0.16.10 | Local deployment, dependency installation, tests, and linting |

## Architecture and Project Structure

```mermaid
flowchart TB
    UI["Browser · React + TanStack Query + OpenLayers"]
    Web["nginx · frontend assets and /api proxy"]
    API["Gunicorn + Django · JSON views and session checks"]
    Services["Parking services · admission, reservations, settlement"]
    DB[("MySQL 8.4 / InnoDB")]
    Scheduler["Django scheduler · independent job workers"]
    Import["Source importers · evidence validation and versioning"]
    TD["Transport Department · car parks and vacancy"]
    Specs["Manufacturers / distributors · vehicle specifications"]
    LLM["Google Gemini API"]
    Map["Lands Department · CSDI map tiles"]

    UI --> Web --> API --> Services --> DB
    UI --> Map
    Scheduler --> Services
    Scheduler --> Import
    API -->|"on-demand vacancy refresh"| TD
    Import --> TD
    Import --> Specs
    Import --> LLM
    Import --> DB
```

nginx serves React and forwards `/api/` to Django. Vite provides the API proxy during development. Shared backend services handle admission, reservations, operating rights, and settlement in MySQL InnoDB transactions at `READ COMMITTED`. Resource locks coordinate competing writes, and idempotency keys support retries.

Government vacancy observations and local stays are stored separately. Effective capacity subtracts local occupancy and reservation holds from fresh source counts. Settlement records the charge and both wallet entries together, using the tariff version and operator captured at admission.

The scheduler processes reservations every 5 seconds, refreshes vacancy every minute, and updates basic information hourly. Imports use Gemini to extract candidate facts, then validate their source evidence and rules before publication.

```text
hk-smart-parking/
├── frontend/
│   ├── src/
│   │   ├── App.tsx              # Six views and user workflows
│   │   ├── ParkingMap.tsx       # OpenLayers map
│   │   ├── api.ts               # HTTP client
│   │   └── types.ts             # API types
│   └── nginx.conf               # Frontend and API proxy
├── backend/
│   ├── config/                   # Django settings, URLs, and WSGI
│   ├── parking/
│   │   ├── models.py            # Entities, constraints, and indexes
│   │   ├── views.py             # JSON endpoints
│   │   ├── services.py          # Shared business operations
│   │   ├── rules.py             # Tariffs and capacity
│   │   ├── sync.py              # Source synchronization
│   │   └── management/commands/ # Imports, scheduler, and benchmark
│   └── manage.py
├── data/vehicles/                # Candidate variants and source evidence
├── docs/                         # API, database, sources, and screenshots
├── scripts/                      # Audits, exports, and local setup helpers
├── tests/                        # MySQL-backed functional/concurrency tests
├── compose.yaml                  # Database service
├── compose.app.yaml              # API, scheduler, and web services
├── .env.example
├── pyproject.toml
├── uv.lock
└── THIRD_PARTY_NOTICES.md
```

See the [API reference](docs/API.md), [database design](docs/DATABASE.md), [schema](docs/schema.sql), and [data dictionary](docs/DATA_DICTIONARY.md) for implementation details.

## Prerequisites and Environment Variables

### Prerequisites

- **Docker setup** — Git and Docker Desktop or Docker Engine with Compose v2. Containers provide Python, Node.js, MySQL, and system libraries.
- **Host development** — Python 3.12, uv, Node.js 24 with npm, MySQL client development headers, `pkg-config`, and Poppler’s `pdftotext`. The supplied Compose database can still be used.
- **Source imports** — A Gemini API key and network access to government feeds, manufacturer pages, and the Gemini API. Model usage follows your API plan.

### Environment configuration

Copy [`.env.example`](.env.example) to `.env`. Generate `DJANGO_SECRET_KEY` with `openssl rand -hex 32` and set `GEMINI_API_KEY_FILE` to a plain-text key file outside the repository, such as `../key`. Relative paths resolve from the project directory. Docker mounts this file as a read-only secret.

| Variable | Example or default | Use |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Generated random value | Django application secret |
| `DJANGO_DEBUG` | `1` locally | Host Django debug mode. Compose sets `0`. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Accepted hostnames. Compose sets `localhost,127.0.0.1,api`. |
| `MYSQL_HOST` | `127.0.0.1` | Host database address. Compose sets `db` for application containers. |
| `MYSQL_PORT` | `3308` | Published host database port. Application containers use `3306`. |
| `MYSQL_DATABASE` | `hk_parking` | Application database name |
| `MYSQL_USER` | `parking` | Application database user |
| `MYSQL_PASSWORD` | `parking_local_only` | Application database password |
| `MYSQL_ROOT_PASSWORD` | `root_local_only` | Database initialization password |
| `GEMINI_API_KEY_FILE` | `../key` | Gemini key file and Compose secret source |
| `GEMINI_API_KEY` | Optional | Host-process alternative to a key file, taking precedence when set |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite` | Model identifier used for extraction |

Feed URLs, coin rules, freshness thresholds, cookie lifetime, and scheduler intervals are also configurable in [`.env.example`](.env.example). Django reads the root `.env`. For Docker, add optional overrides to the shared `app_env` mapping in `compose.app.yaml` and recreate the API and scheduler. Database credentials initialize a new MySQL volume.

The frontend uses same-origin `/api/` requests through Vite or nginx. Its map-tile URL is in `frontend/src/ParkingMap.tsx`.

## Installation and Running Locally

### Docker application

1. Clone the repository and create your configuration.

   ```sh
   git clone https://github.com/Vegetog/hk-smart-parking.git
   cd hk-smart-parking
   cp .env.example .env
   ```

   Edit `.env` to set `DJANGO_SECRET_KEY` and the path to your Gemini key file.

2. Define a Compose helper and start MySQL, Django, and the frontend. Run subsequent `park` commands in the same shell.

   ```sh
   park() { docker compose -f compose.yaml -f compose.app.yaml "$@"; }
   park up --build --wait web
   ```

   The build installs locked dependencies, and API startup applies database migrations.

3. Populate a fresh database with source-backed vehicles and car parks.

   ```sh
   park exec api python backend/manage.py import_vehicles
   park exec api python backend/manage.py sync_parking --workers 2
   ```

   Imports populate the vehicle catalogue, validate car park tariffs, and download vacancy observations. Existing validated results are reused where applicable.

4. Start the scheduler and check the services.

   ```sh
   park up -d scheduler
   park ps
   curl --fail http://127.0.0.1:8080/api/health
   ```

   Open [ParkLab](http://127.0.0.1:8080) after the imports finish.

Use `park up -d` to restart, `park logs --tail=100 api scheduler` to inspect logs, and `park down` to stop. The MySQL volume retains application data.

### Host development

With `.env` configured and host prerequisites installed, prepare the database and dependencies.

```sh
docker compose -f compose.yaml -f compose.app.yaml stop api scheduler web
docker compose up -d --wait db
uv sync --frozen
uv run python backend/manage.py migrate
npm --prefix frontend ci
```

On an empty database, run the imports from the repository root.

```sh
uv run python backend/manage.py import_vehicles
uv run python backend/manage.py sync_parking --workers 2
```

Start each process in a separate terminal from the repository root.

```sh
# Terminal 1 — Django API
uv run python backend/manage.py runserver 127.0.0.1:8000

# Terminal 2 — Vite frontend
npm --prefix frontend run dev

# Terminal 3 — background jobs
uv run python backend/manage.py run_scheduler
```

Open [localhost:5173](http://127.0.0.1:5173). The API runs on port 8000 and MySQL on port 3308. The [macOS bootstrap helper](scripts/bootstrap-macos.sh) supplies compiler settings for Homebrew’s `mysql` package.

## Usage and API / Workflows

### First session

1. Choose **Create player** and enter a nickname. Registration grants 10,000 coins and one randomly assigned car park. **Sign in** retrieves an existing active player by nickname.
2. Open **My garage** and buy a vehicle.
3. In **Explore map**, filter by vehicle type and height, then enable **Ready to park**. Choose an unclaimed park or one operated by another player.
4. Choose the vehicle and select **Start simulated parking**. Open **Parking history**, select **End parking & pay**, and expand the charge details. Up to 10 minutes is free. Longer stays bill the full duration rounded up to whole hours, using the applicable rate at the start of each billing hour. One coin represents HKD 1 for simulated fees.
5. Choose **Reserve a time** to book a start 1 minute to 24 hours ahead and a stay of 5 minutes to 24 hours. Track or cancel it under **Reservations**. The scheduler checks admission at the start and ends successful stays automatically.
6. Use **My car parks** to inspect occupancy and income. Claim additional unclaimed parks for 1,000 coins each, up to five active operating rights. Review the matching transactions in **Coin wallet**.

A positive balance is required for new parking and reservations. Settle existing stays and cancel scheduled bookings before recycling a vehicle. To end a game, settle active parking and choose **End this game** in the wallet to cancel bookings and release operating rights.

If **Ready to park** returns no results, check the vehicle filters and source timestamps. Admission uses fresh, exact vacancy counts.

### Essential API endpoints

All routes below use the `/api` prefix. See [the API reference](docs/API.md) for filters, payloads, response conventions, and error handling.

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/health`, `/bootstrap` | Database health, CSRF token, and current player |
| POST | `/players`, `/sessions` | Create a player or sign in using `nickname` |
| GET | `/parking-lots`, `/parking-lots/{id}` | Search parks or inspect details |
| POST | `/parking-lots/{id}/refresh`, `/parking-lots/{id}/claim` | Refresh vacancy or acquire operating rights |
| GET | `/vehicle-models`, `/my/vehicles` | Vehicle catalogue and garage |
| POST | `/vehicles`, `/vehicles/{id}/recycle` | Purchase using `model_id`, or recycle an owned vehicle |
| POST | `/parking-sessions`, `/parking-sessions/{id}/end` | Start using `vehicle_id` and `availability_id`, or settle a stay |
| POST | `/reservations`, `/reservations/{id}/cancel` | Book using `vehicle_id`, `availability_id`, `start_at`, and `end_at`, or cancel |
| GET | `/my/parking-sessions`, `/my/reservations`, `/my/claims`, `/my/wallet` | Private history, bookings, operating rights, and ledger |
| POST | `/end-game` | End the player lifecycle with `confirm: true` |

Call `GET /api/bootstrap` first and retain its cookies. Writes send JSON, the returned `csrfToken` as `X-CSRFToken`, and an `Idempotency-Key` of 1–100 characters. Reuse the same key and payload when retrying a request. Nickname sign-in sets a 24-hour HttpOnly session cookie by default. Payload examples and HTTP status codes are covered in the [API reference](docs/API.md).

## Deployment, Testing, and Contributing

### Deployment

The Compose deployment runs nginx, two Gunicorn API workers, a scheduler, and MySQL. Rebuild with `park up --build -d`. For hosted deployment, configure public hostnames, trusted origins, TLS, secure-cookie proxy handling, secrets, and backups. Builds and tests currently run locally.

### Tests and diagnostics

With the host development dependencies installed and MySQL running, use the following commands.

```sh
uv run pytest -q
uv run ruff check backend tests
uv run python backend/manage.py makemigrations --check --dry-run
npm --prefix frontend run build
```

For the Docker setup, run the Python checks in a disposable application container. This uses the existing Compose database and mounts the test source read-only.

```sh
park run --rm --no-deps --volume "$PWD/tests:/app/tests:ro" api \
  sh -c 'uv sync --frozen && uv run pytest -q && uv run ruff check backend tests'
park exec api python backend/manage.py makemigrations --check --dry-run
```

Tests use `test_hk_parking`, with independent connections for concurrency cases. The initialization script grants the default `parking` user access. Custom users need equivalent privileges.

The Docker walkthrough passed **76 tests**, Ruff, migration checks, and the frontend build. Query benchmarks and ledger audits are covered in [the reproduction notes](docs/REPRODUCIBILITY.md).

### Current scope

The simulator supports weekly hourly tariffs and seven vehicle categories. Bookings depend on source availability at their scheduled start. Broader tariff coverage, account authentication, and hosted deployment are possible extensions.

### Contributing and credits

Open an issue or submit a focused pull request with relevant documentation and passing checks. Add regression coverage for changes to admission, reservations, settlement, or concurrency.

Developed by SONG Haojie, WANG Dong, GUO Yuhang, Taimian Qiao, and Li Zhongxin.

Parking information is provided by the Hong Kong Transport Department through DATA.GOV.HK. Map from Lands Department, accessed through the CSDI Portal. Government and other providers retain the rights to their data. Vehicle specifications retain their manufacturer or distributor attribution. See [data sources and usage terms](docs/SOURCES.md) and [third-party notices](THIRD_PARTY_NOTICES.md). A project license has not yet been declared in this repository.
