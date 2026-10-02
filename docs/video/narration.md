# ParkLab technical presentation — approximately nine minutes

English narration for the technical draft. Synthetic voice is labelled in the video. Members must review the content and add their actual contributions before submission.

## 00:00–01:00 The problem and the simulation

Welcome to ParkLab, a classroom parking simulator built around real Hong Kong public data. The map and source availability come from government services. Vehicles, coins, operating rights and parking activity belong to our local database. No action here reserves a real parking space or spends real money. The project demonstrates a database application rather than simply displaying a map. Players can create a nickname, buy a vehicle, operate a car park, park immediately, make a reservation, and inspect their transaction history. These actions share resources and must remain consistent when requests arrive together. Our recorded full import processed five hundred and fifty-four source parks. Forty-seven had supported tariffs and were published. The others remained outside the playable catalogue. That number describes the recorded import, not a promise that every published park has a fresh available space at this moment.

Visual: English home page, published car park list and government map.

## 01:00–02:00 From source text to validated rules

Parking remarks are written for people, not as a uniform price table. We preserve the original source, its hash and the retrieval time, then ask Gemini for structured candidates and verbatim evidence. The program checks the schema, vehicle class, units, ranges, time intervals and ordinary-week coverage before publishing a tariff. Gemini does not decide wallet balances or allocate spaces. A passing candidate may be published. A confirmed unsupported tariff stays unavailable. A network or extraction error preserves the last valid rules. These outcomes must remain distinct: an uncertain model response is not proof that a park has no supported rate. Identical complete inputs can reuse a validated candidate when the model and schema versions match, while each park still receives a separate audit record. The interface explains that AI extraction has not been confirmed by an operator and that simulated holiday charges may differ from actual charges.

Visual: English car park details, source timestamps, rates and evidence disclosure.

## 02:00–03:00 Vehicle classes and specific versions

Our catalogue contains seven source vehicle classes: private cars, motorcycles, light goods vehicles, heavy goods vehicles, coaches or buses, container vehicles, and light buses. Each seed model identifies a specific variant and has manufacturer height evidence. A model name alone is not enough to establish compatibility. Seat height, ground clearance and interior height cannot replace overall vehicle height. The heavy goods seed is an identified thirty-tonne chassis without an added cargo body. The container vehicle is a tractor without a trailer. The coach seed uses a clearly identified European specification, without claiming that it was registered in Hong Kong in the sampled month. Purchase and recycling values are classroom settings rather than market prices. When a specification changes, we publish a new model version. Existing owned vehicles continue to reference the earlier version, so their historical height and parking records do not change silently.

Visual: English garage, all seven catalogue classes and manufacturer source links.

## 03:00–04:00 Availability before a write

Government availability and simulated occupancy are stored separately. For a fresh, exact category A count, effective current capacity subtracts active local parking and reservation holds that are already due. Category B can report that spaces are available without giving an exact number. It must not be treated as one allocatable space. Receiving a response now also does not make its contents fresh. The operator's timestamp is checked separately, and data older than five minutes blocks new parking. Before a write, a received cache older than sixty seconds is refreshed. The transaction then rechecks freshness, vehicle ownership, height, class, balance, operating rights and capacity under the relevant locks. Two browsers seeing the same final space therefore do not imply two successful writes. Future reservations do not reduce the current map count, but open-ended parking conservatively protects capacity already committed to accepted future bookings.

Visual: English details showing source spaces, local occupancy, effective spaces and timestamps.

## 04:00–05:00 Transactions and concurrent requests

We acquire resource locks in a fixed order: request identifiers, players, car parks, and vehicles. Cleanup can involve a payer, a previous operator and several reservation vehicles, so the transaction discovers the complete participant set again after locking. If that set has grown, it rolls back and retries. Each mutation also carries an idempotency key. The same key and request return the original result. Reusing a key for different content is rejected. The result is committed with the business changes. Unique constraints provide additional protection: one active session per vehicle, one unreleased claim per park, and one charge per parking session. In the recorded real-source HTTP test, twenty-six exact spaces were reduced to one effective space through twenty-five normal simulated parking actions. Two simultaneous requests then returned success and conflict. Afterwards, all sessions were settled and the temporary players exited normally, without changing government snapshots or accelerating time.

Visual: English transaction diagram and the retained HTTP capacity-race result.

## 05:00–06:00 Charging and operator income

A stay of at most six hundred seconds is free. Beyond that threshold, the entire stay is rounded up to complete billing hours; the first ten minutes are not subtracted. Seventy minutes therefore creates two charged hour blocks. Each block uses the tariff at its start in Hong Kong time. The rate version and income recipient are frozen when parking begins. Settlement writes the charge, hourly details, payer debit, operator credit, balances and final session state in one transaction. If income creation fails, the debit rolls back too. A previous operator still receives income from sessions assigned to them at the start, even after ending their game. In our recorded real-clock experiment, parking lasted seven hundred and six seconds and cost twenty coins. The payer and operator balances changed by matching amounts, with one charge and one entry on each side. The English history view shows that retained result.

Visual: English parking history and charge details for the recorded 706-second session.

## 06:00–07:00 Reservations and cleanup

Reservations use half-open intervals. One booking can start at the exact moment another ends. Capacity is the maximum number of simultaneous overlaps, not the total number of bookings touching a time range. Our scheduler ends due sessions before starting new reservations, and converts a due hold into a session in one transaction. At the start, source freshness, available capacity, balance and compatibility are checked again. A reservation can fail with an explicit reason when conditions have changed; it is never a promise that the real operator has saved a space. When a source confirms closure or a park loses all supported rules, cleanup settles active sessions, cancels future reservations and releases operating rights while retaining history. Ordinary fullness and temporary network failures do not trigger this removal. A recorded live reservation started automatically and ended five minutes later with a single zero-value charge, consistent with the free-period rule.

Visual: English reservation history and the recorded automatic start and end.

## 07:00–08:00 Verification and the query experiment

Seventy-five automated tests pass on real MySQL eight point four at read-committed isolation. They cover charging boundaries, midnight transitions, competing requests, retries, negative settlement, source freshness and rollback. Test fixtures and controlled clocks stay in an independent test database. They are not presented as live government experiments. A separate query experiment generated fifty thousand synthetic ledger rows with a fixed seed and one thousand players. We measured the same wallet query thirty times after warming the cache. A compound index on player and time reduced the observed median from about three point seven one milliseconds to zero point two six milliseconds. Both versions returned the same record identifiers. These numbers describe that query and data distribution, not whole-site production throughput. The project retains the execution plans, raw samples, commands and evidence boundaries so another member can reproduce the experiment and assess what it actually establishes.

Visual: English performance chart, 75-test result and experiment conditions.

## 08:00–09:00 Delivery and remaining review

The local delivery contains the application, dependency locks, migrations, database documentation, source evidence, tests, experiment results, an editable report and this technical video. The README explains how to start MySQL, configure the external Gemini key, import real data and run the application. A new empty database was also migrated and populated through real external requests before two players completed a parking workflow. That proves same-machine reproduction, not independent verification by another team member. The current interface, report and narration are in English. This video uses a labelled synthetic voice and must be reviewed by the group. The actual group number, member details, individual contributions and final online links still need to be supplied. The report and video are technical drafts, and no course submission receipt is claimed. Our central result is a traceable database workflow connecting real source information to consistent simulated actions under concurrency.

Visual: English mobile interface and a delivery checklist with pending team information clearly labelled.
