# ParkLab — Hong Kong Parking Lab

A DSC5003 database project using real government parking data with a separate local simulation of vehicles, operating rights, reservations and coin settlement. **No real parking spaces are reserved and no payment service is connected.** The interface, report and technical video are in English.

## Stack and status

Django 5.2, MySQL 8.4 InnoDB at READ COMMITTED, React 19, Vite, TanStack Query and OpenLayers. Gemini extracts candidate facts; the backend and database enforce all business rules. Seven vehicle classes have specific variants with manufacturer height evidence. The full recorded source import processed 554 parks and published 47. Current availability may differ.

The local implementation passes 75 MySQL tests. Actual group details, member contributions, independent reproduction, course-facing access checks and course submission remain pending. See [acceptance evidence](docs/ACCEPTANCE.md) and the [English report](docs/report/report.md).

## First release and team collaboration

Repository: [Vegetog/hk-smart-parking](https://github.com/Vegetog/hk-smart-parking) (private). The shared branch is `main`; [v0.1.0](https://github.com/Vegetog/hk-smart-parking/releases/tag/v0.1.0) is the first technical release, with the source delivery ZIP, English PDF draft and narrated video draft as release assets.

The repository owner can invite teammates through **Settings → Collaborators → Add people**. Invited teammates must accept the invitation and sign in before accessing the code or release downloads.

```sh
git clone https://github.com/Vegetog/hk-smart-parking.git
cd hk-smart-parking
```

Follow the container startup instructions below. GitHub hosts the code and release files; it does not run this Django/MySQL application. The owner's local players, coin balances and database are not part of the repository; each fresh setup starts with its own database and needs the real-data imports.

For changes, update `main`, create a feature branch, and submit a pull request:

```sh
git switch main
git pull --ff-only
git switch -c feature/your-change
# Make and verify your changes, then commit them.
git add <changed-files>
git commit -m "Describe your change"
git push -u origin feature/your-change
```

Open a pull request targeting `main`, describe the change and its verification, and ask a teammate to review it. Keep Gemini keys, `.env`, database files and session cookies outside Git. Share any required key through a separate private channel, never an issue or commit.

## Container startup

Copy `.env.example` to `.env`, set a random `DJANGO_SECRET_KEY`, and point `GEMINI_API_KEY_FILE` to your external Gemini key file. Docker mounts the key as a read-only secret; it is not included in the image.

```sh
cp .env.example .env
docker compose -f compose.yaml -f compose.app.yaml up --build -d
```

Open http://127.0.0.1:8080. On an empty database, import real data:

```sh
docker compose -f compose.yaml -f compose.app.yaml exec api python backend/manage.py import_vehicles
docker compose -f compose.yaml -f compose.app.yaml exec api python backend/manage.py sync_parking --workers 2
```

Imports call Gemini and can incur API charges. Initial full imports may take time. Identical complete inputs can reuse validated candidates; failed extractions are not cached as confirmed unsupported tariffs. Stop any host scheduler before running the container scheduler.

## Host development

Requirements: Docker, Python 3.12, uv, Node/npm, MySQL development headers and Poppler's `pdftotext`. Dependencies are pinned by uv.lock and package-lock.json. The MySQL service binds to `127.0.0.1:3308`, separately from other local instances.

```sh
cp .env.example .env
# Set a random DJANGO_SECRET_KEY and GEMINI_API_KEY_FILE=../key.
docker compose up -d --wait
uv sync --frozen
uv run python backend/manage.py migrate
cd frontend
npm ci
cd ..
uv run python backend/manage.py import_vehicles
uv run python backend/manage.py sync_parking --park-id tdc6p11 --park-id tdc6p8 --park-id tdc6p9 --park-id tdc72p1 --park-id tdcp10
```

For mysqlclient compilation on macOS, `scripts/bootstrap-macos.sh` locates headers and linker flags through `brew --prefix mysql`. Linux commonly needs `default-libmysqlclient-dev`, `pkg-config` and `python3-dev`.

Start these processes in separate terminals:

```sh
uv run python backend/manage.py runserver 127.0.0.1:8000
```

```sh
cd frontend
npm run dev
```

```sh
uv run python backend/manage.py run_scheduler
```

The development UI is at http://127.0.0.1:5173. Nickname-only sign-in is intended for controlled classroom use. A new player receives 10,000 coins and one random operating right. Buy a vehicle, then select a compatible park that you do not operate. Data older than 300 seconds blocks new parking; refreshing does not replace the operator's timestamp with the current time.

The scheduler has independent workers for reservations (5 seconds), vacancy (60 seconds) and basic data (3,600 seconds), coordinated with MySQL advisory locks. `--job reservations`, `--job vacancy` and `--job basic` run individual jobs; `--once` runs one cycle; `--no-sync` runs reservations only. Closing the browser does not end the game.

## Verification

```sh
uv run pytest -q --junitxml=docs/evidence/tests.xml
uv run ruff check backend tests
uv run python backend/manage.py check
uv run python backend/manage.py makemigrations --check --dry-run
cd frontend
npm run build
```

Tests use a separate real MySQL database, `test_hk_parking`. Controlled clocks, source fixtures and fault injection stay there. Concurrent tests use separate database connections. Synthetic fixtures never replace real government snapshots in the demonstration database.

## Data and rules

- Vehicle candidates and height evidence are in `data/vehicles/`. Updated specifications create a new version; owned vehicles retain the old version. English display labels do not modify specification facts or original evidence.
- Raw sources, extraction results, tariffs, vacancy snapshots, reservations and sessions are stored separately. Full local downloads in `data/raw` are excluded from Git.
- Extraction ERROR retains prior rules. Confirmed unsupported rates trigger cleanup. Government CLOSED status does not depend on successful extraction.
- Up to 600 seconds is free. Longer stays bill the **entire duration**, rounded up to hours, with the Hong Kong tariff at each hour-block start. Coins use integer hundredths. Settlement may produce a negative balance.
- Writes use an Idempotency-Key. Same key and content replay the original result; different content returns 409. Business writes and the replay record commit together.
- Seven purchasable classes do not guarantee seven classes of fresh, usable real spaces. Capacity B=1 is not treated as an exact count of one.

## Repository map

- `backend/parking/models.py`, `migrations/`: 21 business tables and database constraints.
- `services.py`, `locking.py`, `rules.py`: business transactions, resource locks and deterministic billing.
- `sync.py`, `extraction.py`, `catalog.py`: government data, Gemini validation and specification versions.
- `display.py`: English presentation of historical messages and catalogue labels.
- `management/commands/`: imports, scheduler jobs and the query experiment.
- `frontend/src/`: six application views, the map and API interaction.
- `tests/`: boundary, concurrency and rollback verification.
- `docs/evidence/`: raw verification output and browser screenshots.
- `docs/report/`, `docs/video/`: editable English report, PDF, narration and video materials.

## Reproducible experiments

```sh
# A temporary-table experiment; no live ledger is changed.
uv run python backend/manage.py benchmark_queries --output docs/evidence/query-benchmark-rerun.json
# Read-only operations and live ledger checks.
uv run python scripts/audit_operations.py
uv run python scripts/verify_ledger.py
# Full import with two workers.
uv run python backend/manage.py sync_parking --workers 2
# Collect changed manufacturer specifications and publish new versions.
uv run python backend/manage.py import_vehicles --force
```

`uv run python scripts/live_capacity_demo.py --run` repeats the normal-API last-space experiment. It creates temporary players and vehicles, occupies simulated capacity, races the final space, then settles sessions and ends those players. It needs enough unclaimed parks and fresh exact availability; it is not a load test. Historical timings and their dataset sizes are documented in [reproduction notes](docs/REPRODUCIBILITY.md).

## Sources and delivery

Parking data: HKSAR Transport Department / DATA.GOV.HK. Maps: Lands Department / CSDI Portal, with attribution and the department logo displayed. OpenLayers uses BSD-2-Clause. Vehicle specifications link to manufacturers or agents; promotional images are not bundled. See [sources and terms](docs/SOURCES.md) and THIRD_PARTY_NOTICES.

Never commit keys, `.env`, database volumes or session cookies. Example database credentials are only for the loopback-bound local classroom environment.

The editable report is `docs/report/report.md`; its PDF is `docs/report/XXXX-report-draft.pdf`. The approximately nine-minute English video is `docs/video/parking-technical-demo-draft.mp4`, excluded from Git but included in the delivery ZIP. Its labelled synthetic narration uses macOS Daniel. Generation requires ReportLab, Poppler, FFmpeg, ffprobe and that installed voice; these are material-generation dependencies, not application runtime dependencies.

`deliverables/hk-smart-parking.zip` includes committed source, the report PDF, video and VERSION.txt with the delivered commit. It excludes secrets, database volumes and dependency caches. The same materials are attached to the first GitHub release. Team details, independent review, course-facing publication permissions and submission still need to be completed.

Additional design notes: [plan](PLAN.md), [decisions](docs/decisions.md), [API](docs/API.md), [database](docs/DATABASE.md), [coverage](docs/SOURCE_COVERAGE.md), [status](docs/STATUS.md). Internal implementation notes remain in Chinese; the application and course-facing report/video are English.
