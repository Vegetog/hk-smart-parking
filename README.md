# ParkLab | Hong Kong Parking Simulator

ParkLab lets you explore Hong Kong car parks, buy a simulated vehicle, and try parking or reserving a space against the latest published vacancy. Each stay creates a record you can follow from the map to the driver's wallet and the operator's income. Parking, bookings and coins exist only inside the simulation.

![ParkLab map with car park search and availability](docs/evidence/english-home.png)

## Run locally with Docker

You need Git, Docker with Compose v2, and a Google Gemini API key for the data imports. The importers read government feeds and manufacturer specifications over the network. Gemini extracts candidate tariff and vehicle facts from those sources. Importing data can incur API charges.

1. Clone the project and create the local configuration.

   ```sh
   git clone https://github.com/Vegetog/hk-smart-parking.git
   cd hk-smart-parking
   cp .env.example .env
   ```

2. In `.env`, set `DJANGO_SECRET_KEY` to a random value (generate one with `openssl rand -hex 32`). Set `GEMINI_API_KEY_FILE` to the path of a plain-text file containing your key, outside the repository. Compose mounts that file read-only for the API and scheduler.

3. Start the database, API and web frontend. The shell function below selects the two Compose files used by the application. Run the remaining commands in the same shell.

   ```sh
   park() { docker compose -f compose.yaml -f compose.app.yaml "$@"; }
   park up --build --wait web
   ```

4. On a fresh database, import the vehicle catalogue and car parks. Then start the scheduler for ongoing updates and reservation processing.

   ```sh
   park exec api python backend/manage.py import_vehicles
   park exec api python backend/manage.py sync_parking --workers 2
   park up -d scheduler
   ```

5. Open [ParkLab on localhost](http://127.0.0.1:8080). To inspect startup or import problems, run `park ps` and `park logs --tail=100 api scheduler`. The [health endpoint](http://127.0.0.1:8080/api/health) is available through the same web server.

Use `park down` to stop the stack. MySQL keeps players, imports and transactions in a named volume. For later sessions, run `park up -d` from the configured project.

## Try your first parking session

1. Select **Create player** and choose a nickname. Registration gives you 10,000 coins and the operating rights to one car park.
2. In **My garage**, buy a private car. In **Explore map**, select its vehicle type and enable **Ready to park**. Choose a compatible park operated by someone else or one that is unclaimed.
3. Select your car and click **Start simulated parking**. In **Parking history**, choose **End parking & pay** and expand the charge details. A stay of up to 10 minutes is free. A longer stay bills the entire duration, rounded up to whole hours at the applicable Hong Kong tariffs.
4. To try a booking, choose **Reserve a time** on a park's detail panel. Follow it under **Reservations**. At the start time, the scheduler rechecks capacity, source freshness and balance. Successful bookings end automatically.
5. Open **My car parks** for occupancy and operator income, or **Coin wallet** for the transactions behind your balance.

If **Ready to park** returns no results, check the vehicle filter and the source timestamp on a park's detail panel. New starts require a fresh, exact vacancy count. A feed that only says “spaces available” cannot establish how many cars the simulator can admit.

## How it works

| Component | Role |
| --- | --- |
| React, TypeScript, Vite | Render the six application views. OpenLayers displays the map and TanStack Query loads and refreshes API data. |
| nginx, Gunicorn, Django | nginx serves the built frontend and proxies `/api/` to Django. The API checks sessions and CSRF tokens before passing writes to the parking services. |
| MySQL 8.4 / InnoDB | Stores source observations, versioned tariffs, bookings, stays and the coin ledger. Transactions lock shared resources before admitting a vehicle or settling a charge. |
| Django scheduler | Checks reservations every 5 seconds, refreshes vacancy every minute and updates basic car park information hourly by default. |

A government vacancy observation and a local parking session are stored separately. ParkLab subtracts active local stays and due reservation holds from the operator's count. At the start of a stay it records the tariff version and operator, so later changes to rates or ownership do not change that bill. Settlement records the charge and wallet entries in one transaction. An idempotency key lets the client retry a write without charging twice.

## Develop and test

For a host development setup, use Python 3.12, uv, Node.js 24 with npm, MySQL client development headers, pkg-config and Poppler's `pdftotext`. Set up `.env` as above. Stop the container stack before running host services against the same database.

```sh
docker compose up -d --wait db
uv sync --frozen
uv run python backend/manage.py migrate
npm --prefix frontend ci
```

If this database is empty, run the two import commands above with `uv run python backend/manage.py` in place of `park exec api python backend/manage.py`. Start these processes in separate terminals from the project root:

```sh
uv run python backend/manage.py runserver 127.0.0.1:8000
npm --prefix frontend run dev
uv run python backend/manage.py run_scheduler
```

Open [the Vite development server](http://127.0.0.1:5173). It proxies API requests to Django on port 8000. The default host database port is 3308.

```sh
uv run pytest -q
uv run ruff check backend tests
npm --prefix frontend run build
```

The tests use a separate MySQL database, `test_hk_parking`, and cover reservation overlap, contention for the last space, retry handling and settlement rollback. The [reproduction notes](docs/REPRODUCIBILITY.md) describe the query benchmark and recorded results.

## Explore the source

| Start here | What to look for |
| --- | --- |
| [Frontend](frontend/src/) | Map filters, car park details, garage and wallet views |
| [API routes](backend/config/urls.py) · [API reference](docs/API.md) | HTTP entry points, request bodies, session handling and errors |
| [Parking services](backend/parking/services.py) · [Rules](backend/parking/rules.py) | Admission, reservation lifecycle and billing |
| [Management commands](backend/parking/management/commands/) · [Vehicle evidence](data/vehicles/) | Source imports, catalogue validation and scheduled jobs |
| [Database design](docs/DATABASE.md) · [Schema](docs/schema.sql) | Entity relationships, constraints and indexes |
| [Tests](tests/) | Executable examples of the business rules |

Parking data comes from the Hong Kong Transport Department through DATA.GOV.HK. The basemap comes from the Lands Department through the CSDI Portal. See [data sources](docs/SOURCES.md) and [third-party notices](THIRD_PARTY_NOTICES.md) for attribution and terms.
