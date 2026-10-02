# ParkLab: Hong Kong Smart Parking

DSC5003 Group Project / Technical Report Draft

Version date: 2 October 2026. This report separates implemented features, observed verification and pending course deliverables. ParkLab simulates vehicles, coins, operating rights and parking. It does not reserve real spaces or process real payments.

## 1. Group information

The group number, names and undergraduate majors of the 4–8 members have not been provided. These fields must be completed before submission. The final deadline, submission portal and any course policy on AI assistance must be checked against the instructor's instructions.

## 2. Contribution statement

The implementation was developed with Codex assistance for code, documentation and verification. Gemini extracts structured candidates from public parking remarks and manufacturer specifications. Actual members must record their own implementation, review, experiments, writing and presentation work. No names, percentages or independent contributions are invented here.

Suggested responsibilities are data extraction, database and transaction design, frontend and maps, testing and evaluation, and report and presentation. Each member should understand their assigned modules, retain evidence of their contribution, and independently reproduce the project before final submission.

## 3. Project overview

Hong Kong's public parking data contains locations, vehicle categories, availability and free-text remarks. Those remarks are not a uniform executable tariff, and recently downloaded availability is not necessarily fresh. ParkLab uses this setting to demonstrate a database application with consistent balances, resource exclusivity, versioned rules and reliable concurrent transactions.

The system implements OPS 01–15: nickname registration and sign-in, map and details, vehicle purchase and recycling, operating rights, immediate parking, settlement, reservations and cancellation, reservation history, wallet, operator income, and ending the game. Players start with 10,000 coins and one randomly assigned car park. Each additional claim costs 1,000 coins; a player can operate up to five parks and cannot park at their own park.

The recorded full import processed all 554 source parks. It published 47 and classified 507 as having no supported tariff, with no final extraction errors or unattempted records. This is the snapshot in docs/evidence/source-coverage.json, not a promise of present availability. Seven vehicle classes, P/M/L/H/C/T/B, have specific variants and manufacturer height evidence. That does not imply fresh real spaces exist for every class.

![English interface showing published car parks and source availability](../evidence/english-home.png)

## 4. Technical design

The frontend uses React, Vite, TanStack Query and OpenLayers. Django serves the API; MySQL 8.4 InnoDB persists state at READ COMMITTED isolation. Government synchronisation and Gemini calls run on the backend. Interface text and API messages are English, and source-provided English names and addresses are preferred. Original multilingual evidence is preserved.

The data path has four layers: raw downloads and hashes; model candidates and verbatim evidence; validated vehicle and tariff versions; and local player transactions. Gemini cannot modify business balances or allocate capacity. The program checks the JSON schema, field bounds, price units, time intervals, full ordinary-week coverage and evidence locations before publication.

PASS means a candidate can be published. NO_SUPPORTED_RATE is a confirmed unsupported tariff. ERROR denotes an extraction or validation failure and preserves the previously published rules. An explicit government CLOSED status triggers cleanup even if extraction fails. Ambiguous or complex rates are rejected rather than guessed.

Vehicle height belongs to an identifiable variant. Seat height, ground clearance and interior height cannot substitute for overall height. The H seed is a 30-tonne chassis without an added cargo body; T is a tractor without a trailer; C is an identified European manufacturer variant, not a claim of Hong Kong registration. New specifications create new versions; owned vehicles keep their old version.

Identical complete extraction inputs may reuse a validated candidate when the model and schema versions match. Each source still receives its own raw record and audit result. Rejected outputs are retained. A failed extraction is never cached as a confirmed unsupported rate.

Separate workers run basic-data updates every 3,600 seconds, vacancy updates every 60 seconds and reservation processing every five seconds. MySQL advisory locks coordinate duplicate workers. Network and model requests occur outside business transactions. Writes refresh a received cache older than 60 seconds, then check the operator's own timestamp against the 300-second freshness limit inside the transaction.

The application uses CSRF protection, HttpOnly session cookies, hashed session tokens, 24-hour expiry, ownership checks and an external Gemini key file. Nickname-only authentication is intended for a controlled classroom demo, not production identity verification.

## 5. Database design

The main path is Player → PlayerVehicle → ParkingSession → ParkingCharge → ChargeLine. VehicleModel represents a specification version, distinct from a purchased vehicle. ParkingAvailability separates each park by vehicle class and service category. RateVersion and RateRule preserve tariffs. Reservation records an intended interval, while ParkingSession records actual simulated occupancy. ParkingClaim preserves operator history; CoinTransaction records every coin event.

RawImport and ExtractionResult retain source data and rejected candidates even before publication. VacancySnapshot preserves external history separately from local occupancy. ResourceLock coordinates concurrent mutations, and IdempotencyRecord stores replayable results. The project includes 21 business tables, a generated field dictionary, migrations and SQL DDL.

The design separates entity facts and version dependencies. Vehicle height belongs to a model version; tariff intervals belong to a rate version. Balance is a deliberate denormalised total and changes in the same transaction as its ledger entry. JSON stores source payloads, evidence and weekday sets without replacing the relational business model.

Database constraints enforce unique active nicknames, one unreleased claim per park, one active session per vehicle, one charge per session, unique hourly charge lines, unique ledger event references and unique idempotency scope/key pairs. Nullable generated columns implement active-only uniqueness while retaining historical rows. Nicknames use NFKC, trimming and casefold before storage; explicit binary collation preserves distinctions that normalisation does not remove. Opaque idempotency keys distinguish case and trailing spaces.

A mutation discovers affected players, parks and vehicles, acquires resource locks in a fixed order, then discovers the set again. A larger set causes rollback and retry. Balances, ownership, compatibility and capacity are rechecked under the locks. Network operations never hold these business locks.

Settlement atomically writes the charge, hourly lines, payer debit, operator credit, both balances, session end state and linked reservation state. Any failure rolls back the entire operation. The rate version and income recipient are frozen at parking start, so later rule changes or operator exit cannot redirect an existing charge.

Effective current capacity is max(0, exact external A-count − active local sessions − due reservation holds). B=1 means spaces are reported available but does not mean exactly one space. Future reservations do not reduce the current map count. Open-ended parking conservatively protects the peak capacity already promised to accepted future reservations.

Reservations use half-open intervals [start,end). Capacity is based on the maximum simultaneous overlap, not the total number of reservations touching a range. End events are processed before start events at the same timestamp. The scheduler ends due sessions before starting bookings, and converts a hold into a session atomically.

Rates are selected in Hong Kong time. Stays of at most 600 seconds are free. Longer stays are billed for the entire duration, rounded up to hours: 70 minutes means two charged hours. Each hour block uses the rate at its own start. Coins use integer minor units and Decimal conversion. Settlement may make a balance negative; new parking requires a positive balance.

![Core business relations; source and audit tables are detailed in the full data dictionary](core-er.png)

## 6. Evaluation and results

The current suite passes 75 tests on real MySQL 8.4.11 at READ COMMITTED, with JUnit output in docs/evidence/tests.xml. Test fixtures and controlled clocks stay in the separate test_hk_parking database. They are not presented as real government availability experiments. The full requirement-to-evidence mapping is docs/ACCEPTANCE.md.

Rule tests cover 599, 600, 601, 3,600, 3,601 and 4,200 seconds; Hong Kong midnight and weekday changes; full-week coverage; and rounding. A seeded set of 250 interval cases is checked against an independent time-point reference. Concurrent connections test the last space, competing claims, one vehicle at two parks and purchases sharing one balance.

Fault tests cover registration rollback, insufficient initial capacity, frozen income ownership, negative settlement, unique free charges and rollback when income creation fails. User settlement, scheduler settlement and cleanup can race without duplicate payment. An injected database deadlock validates rollback before retry. Refresh tests verify request coalescing, cooldown, cache age and rejection of out-of-order source timestamps.

API checks cover CSRF, HttpOnly cookies, vehicle ownership and private data boundaries. Invalid map filters return 400. Replaying an end-game request after its cookie has been cleared returns only the original exit receipt, without restoring authentication. Model updates leave owned-vehicle specifications unchanged; extraction ERROR retains existing rules; two complete missing-source runs trigger removal.

The query experiment creates 50,000 synthetic ledger rows in a connection-local temporary table, with seed 5003 and 1,000 players. It queries player 42, orders by descending time and returns 50 rows. Each phase has one warm-up and 30 measured repetitions. A player/time index reduced the observed median from 3.715 ms to 0.257 ms; both phases returned the same IDs. Raw samples and EXPLAIN JSON are retained. This supports that query and distribution, not production throughput.

A batched map query used seven SQL statements for the original five-park dataset, with a query-count regression check. Filters match vehicle height and price within the same category. The historical loopback HTTP measurement made 30 sequential requests after warm-up, with 11.77 ms median and 19.01 ms P95, all 200 responses. It includes nginx, Gunicorn, Django and MySQL. It is not a fresh latency measurement for the later 47-park import.

A real-clock two-player session lasted 706 seconds and charged 20 coins. The payer moved from 8,800 to 8,780 and the recorded operator from 9,000 to 9,020. One charge, debit and credit agree in real-settlement.json. The English screenshot below displays the retained record after the interface update; it is not a new paid experiment.

![English view of the retained real-clock settlement](../evidence/english-parking.png)

For the live capacity test, the government source reported 26 A-class spaces at Aberdeen Car Park. Twenty-five normal simulated parking requests left one effective space. Two simultaneous public HTTP requests then returned 201 and 409. All sessions were subsequently settled and temporary players exited through the API. Government snapshots and product time were not modified. See live-capacity-race.json.

A real reservation started automatically at 15:35:02 Hong Kong time and ended at 15:40:00, generating one zero-value charge. The approximately 2.8-second start delay is consistent with five-second polling. See real-reservation.json.

## 7. Challenges, limitations and lessons

Receiving data now does not make the operator's data fresh. The system stores both timestamps and blocks new actions on stale availability. It also distinguishes an unavailable exact count from a genuine zero.

Syntactically valid model output may still be semantically wrong. Deterministic checks reduce obvious errors but cannot guarantee correct interpretation. Raw hashes, quotations and versions support audit. The interface identifies AI extraction, unconfirmed tariffs and the simulation boundary.

A vehicle name does not establish its class. An initial 16-tonne FVR34 candidate had an MGV classification ambiguity and was retired from new purchases. The replacement is an identified HGV 30-tonne chassis. Body configurations, trailers and overall height require separate evidence.

Concurrent cleanup and settlement can change the participant set. Locking only the current payer would not protect previous operators and reservation vehicles. Ordered locks, rediscovery, unique constraints and rollback tests address that problem without claiming exhaustive coverage of every possible interleaving.

A new verify_hk_parking database was migrated from empty and populated through actual manufacturer, Gemini and government requests. Two players registered, bought vehicles, parked and settled through a CSRF-enforcing Django client. This proves same-machine empty-database reproduction. It does not replace another member's verification on a separate machine. The temporary verification database was removed afterwards.

Member details, individual contributions, independent reproduction, published delivery links and the course receipt remain pending. No production load, production authentication or multi-region deployment claims are made.

## 8. References

[1] DSC5003 Hong Kong Smart Parking Product Requirements, v1.7, 1 October 2026; supplied project document.

[2] DSC5003 Group Project Requirements and Execution Guide; supplied course guide. The 30% code / 20% video / 50% report split is within the project assessment, not the overall course grade.

[3] Transport Department parking data: https://data.gov.hk/en-data/dataset/hk-td-tis_5-real-time-parking-vacancy-data . Field specification and terms are linked in docs/SOURCES.md.

[4] Transport Department first-registered vehicle data, March 2026. Source URLs and collection records are in data/vehicles/government-candidates.json.

[5] Lands Department CSDI Topographic Map API: https://tools.csdi.gov.hk/csdi-webpage/apidoc/TopographicMapAPI . Required map attribution is displayed in the application.

[6] Toyota Hong Kong, Honda Hong Kong, Isuzu Hong Kong and Mercedes-Benz Bus specifications. Exact variants, heights, URLs and evidence are recorded in docs/SOURCES.md and data/vehicles/*-evidence.json.

[7] Django, MySQL, React, Vite, TanStack Query and OpenLayers documentation. Installed versions are fixed in uv.lock and package-lock.json. OpenLayers uses BSD-2-Clause; third-party notices are retained.

## 9. Delivery and reproduction

README.md explains dependencies, configuration, data import, startup, tests and experiments. API contracts, database design, the field dictionary and DDL are in docs/. docs/REPRODUCIBILITY.md distinguishes historical measurements from later source updates. The package's VERSION.txt identifies the delivered Git commit.

The local application runs at http://127.0.0.1:8080. The English technical video is approximately nine minutes with explicitly labelled synthetic narration. Online repository and video links, the actual group number and the course receipt are still pending. Rename the final approved report to XXXX-report.pdf using the instructor's group-number rule, and have another member verify access permissions and reproduction before submission.
