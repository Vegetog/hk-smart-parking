# Database design

ParkLab uses MySQL 8.4 InnoDB with READ COMMITTED isolation. The [schema](schema.sql) and [field dictionary](DATA_DICTIONARY.md) describe the tables. The diagram shows the relationships from source observation through settlement.

```mermaid
erDiagram
  Player ||--o{ AuthSession : authenticates
  Player ||--o{ CoinTransaction : owns
  Player ||--o{ PlayerVehicle : buys
  VehicleType ||--o{ VehicleModel : categorizes
  VehicleModel ||--o{ PlayerVehicle : specifies
  Player ||--o{ ParkingClaim : claims
  ParkingLot ||--o{ ParkingClaim : history
  ParkingLot ||--o{ ParkingAvailability : categories
  VehicleType ||--o{ ParkingAvailability : serves
  ParkingAvailability ||--o{ VacancySnapshot : observes
  ParkingAvailability ||--o{ RateVersion : versions
  RateVersion ||--|{ RateRule : contains
  PlayerVehicle ||--o{ Reservation : books
  ParkingAvailability ||--o{ Reservation : capacity
  PlayerVehicle ||--o{ ParkingSession : parks
  ParkingAvailability ||--o{ ParkingSession : occupies
  Reservation o|--o| ParkingSession : starts
  RateVersion ||--o{ ParkingSession : freezes
  Player o|--o{ ParkingSession : owner_at_start
  ParkingSession ||--o| ParkingCharge : settles
  ParkingCharge ||--o{ ChargeLine : itemizes
  RateRule ||--o{ ChargeLine : prices
  RawImport ||--o{ ExtractionResult : evidence
  ExtractionResult ||--o{ RateVersion : publishes
```

A vehicle model records a specific variant and height. A player's vehicle references that version even after a newer specification becomes available. Each parking availability row describes a park, vehicle type and service category. Vacancy snapshots preserve observed counts independently of simulated occupancy.

A reservation can create one parking session, and a completed session has one charge. The session fixes the rate version and operator at admission. Settlement writes the charge, hourly lines, ledger entries, balance changes and completed states in one transaction. A free stay has a charge with no hourly lines or transfer.

Nullable generated unique keys enforce one active claim per park and one active session per vehicle. Ledger entries are unique by player, transaction type and reference. Idempotency records commit alongside the corresponding business writes. Nickname keys and idempotency keys use binary collation after any application-level normalization.

## Operational queries

The first query sums income by park for the operator captured at admission. The second finds balances that differ from their ledger totals.

```sql
SELECT a.park_id, SUM(c.total_fee_coins) AS earned_minor
FROM parking_parkingcharge c
JOIN parking_parkingsession s ON s.id = c.session_id
JOIN parking_parkingavailability a ON a.id = s.availability_id
WHERE s.owner_at_start_id = ?
GROUP BY a.park_id;

SELECT p.id,p.coin_balance,COALESCE(SUM(t.amount),0) AS ledger_sum
FROM parking_player p LEFT JOIN parking_cointransaction t ON t.player_id=p.id
GROUP BY p.id,p.coin_balance
HAVING p.coin_balance <> COALESCE(SUM(t.amount),0);
```
