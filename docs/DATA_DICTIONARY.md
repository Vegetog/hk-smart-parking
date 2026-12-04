# Data dictionary

Generated from Django models by scripts/export_dictionary.py.


## ResourceLock / `parking_resourcelock`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| key | CharField | 160 | False | PK | Database default |

## Player / `parking_player`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| nickname | CharField | 40 | False |  | Database default |
| active_nickname_key | CharField | 120 | True | UNIQUE | utf8mb4_0900_bin |
| coin_balance | BigIntegerField |  | False |  | Database default |
| status | CharField | 12 | False |  | Database default |
| created_at | DateTimeField |  | False |  | Database default |
| deleted_at | DateTimeField |  | True |  | Database default |

## AuthSession / `parking_authsession`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| player_id | ForeignKey |  | False | Player | Database default |
| token_hash | CharField | 64 | False | UNIQUE | Database default |
| expires_at | DateTimeField |  | False |  | Database default |
| revoked_at | DateTimeField |  | True |  | Database default |
| created_at | DateTimeField |  | False |  | Database default |

## CoinTransaction / `parking_cointransaction`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| player_id | ForeignKey |  | False | Player | Database default |
| type | CharField | 30 | False |  | Database default |
| amount | BigIntegerField |  | False |  | Database default |
| balance_after | BigIntegerField |  | False |  | Database default |
| correlation_id | CharField | 80 | False |  | Database default |
| reference | CharField | 150 | False |  | Database default |
| created_at | DateTimeField |  | False |  | Database default |

## RawImport / `parking_rawimport`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| source_url | CharField | 1000 | False |  | Database default |
| source_id | CharField | 80 | False |  | Database default |
| kind | CharField | 30 | False |  | Database default |
| payload | JSONField |  | False |  | Database default |
| sha256 | CharField | 64 | False |  | Database default |
| received_at | DateTimeField |  | False |  | Database default |

## ParkingLot / `parking_parkinglot`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| park_id | CharField | 40 | False | PK | Database default |
| name_en | CharField | 300 | False |  | Database default |
| name_tc | CharField | 300 | False |  | Database default |
| name_sc | CharField | 300 | False |  | Database default |
| address | TextField |  | False |  | Database default |
| district | CharField | 100 | False |  | Database default |
| latitude | FloatField |  | False |  | Database default |
| longitude | FloatField |  | False |  | Database default |
| opening_status | CharField | 20 | False |  | Database default |
| operational_status | CharField | 20 | False |  | Database default |
| raw_height | DecimalField | 6,3 | True |  | Database default |
| raw_remark | JSONField |  | False |  | Database default |
| remark_hash | CharField | 64 | False |  | Database default |
| source_url | CharField | 1000 | False |  | Database default |
| source_updated_at | DateTimeField |  | True |  | Database default |
| unavailable_reason | CharField | 150 | False |  | Database default |
| unavailable_at | DateTimeField |  | True |  | Database default |
| missing_sync_count | PositiveIntegerField |  | False |  | Database default |
| last_seen_at | DateTimeField |  | True |  | Database default |

## ExtractionResult / `parking_extractionresult`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| park_id | ForeignKey |  | True | ParkingLot | Database default |
| source_id | CharField | 80 | False |  | Database default |
| raw_import_id | ForeignKey |  | True | RawImport | Database default |
| remark_hash | CharField | 64 | False |  | Database default |
| model_version | CharField | 80 | False |  | Database default |
| schema_version | CharField | 30 | False |  | Database default |
| status | CharField | 30 | False |  | Database default |
| evidence_json | JSONField |  | False |  | Database default |
| error | TextField |  | False |  | Database default |
| created_at | DateTimeField |  | False |  | Database default |

## ParkingClaim / `parking_parkingclaim`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| player_id | ForeignKey |  | False | Player | Database default |
| park_id | ForeignKey |  | False | ParkingLot | Database default |
| active_park_id | CharField | 40 | True | UNIQUE | Database default |
| claim_type | CharField | 10 | False |  | Database default |
| cost | BigIntegerField |  | False |  | Database default |
| claimed_at | DateTimeField |  | False |  | Database default |
| released_at | DateTimeField |  | True |  | Database default |
| release_reason | CharField | 40 | False |  | Database default |

## VehicleType / `parking_vehicletype`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| type_code | CharField | 1 | False | PK | Database default |
| type_name | CharField | 60 | False |  | Database default |

## VehicleModel / `parking_vehiclemodel`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| type_id | ForeignKey |  | False | VehicleType | Database default |
| brand | CharField | 80 | False |  | Database default |
| model_name | CharField | 150 | False |  | Database default |
| variant | CharField | 200 | False |  | Database default |
| height_mm | PositiveIntegerField |  | False |  | Database default |
| purchase_price | PositiveBigIntegerField |  | False |  | Database default |
| recycle_value | PositiveBigIntegerField |  | False |  | Database default |
| spec_source_url | CharField | 1000 | False |  | Database default |
| evidence_quote | TextField |  | False |  | Database default |
| extracted_at | DateTimeField |  | False |  | Database default |
| provenance | JSONField |  | False |  | Database default |
| is_active | BooleanField |  | False |  | Database default |

## PlayerVehicle / `parking_playervehicle`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| player_id | ForeignKey |  | False | Player | Database default |
| model_id | ForeignKey |  | False | VehicleModel | Database default |
| status | CharField | 16 | False |  | Database default |
| purchased_price | PositiveBigIntegerField |  | False |  | Database default |
| purchased_at | DateTimeField |  | False |  | Database default |
| recycled_at | DateTimeField |  | True |  | Database default |

## ParkingAvailability / `parking_parkingavailability`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| park_id | ForeignKey |  | False | ParkingLot | Database default |
| type_id | ForeignKey |  | False | VehicleType | Database default |
| service_category | CharField | 20 | False |  | Database default |
| current_external_vacancy | IntegerField |  | False |  | Database default |
| vacancy_type | CharField | 12 | False |  | Database default |
| operator_lastupdate | DateTimeField |  | True |  | Database default |
| received_at | DateTimeField |  | True |  | Database default |
| effective_height_mm | PositiveIntegerField |  | True |  | Database default |
| height_basis | CharField | 30 | False |  | Database default |
| is_playable | BooleanField |  | False |  | Database default |
| opening_rules | JSONField |  | False |  | Database default |
| last_manual_refresh_at | DateTimeField |  | True |  | Database default |

## VacancySnapshot / `parking_vacancysnapshot`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| availability_id | ForeignKey |  | False | ParkingAvailability | Database default |
| vacancy_type | CharField | 12 | False |  | Database default |
| external_vacancy | IntegerField |  | False |  | Database default |
| operator_lastupdate | DateTimeField |  | True |  | Database default |
| received_at | DateTimeField |  | False |  | Database default |
| raw_payload_hash | CharField | 64 | False |  | Database default |

## RateVersion / `parking_rateversion`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| availability_id | ForeignKey |  | False | ParkingAvailability | Database default |
| extraction_id | ForeignKey |  | False | ExtractionResult | Database default |
| version | PositiveIntegerField |  | False |  | Database default |
| effective_from | DateTimeField |  | False |  | Database default |
| enabled | BooleanField |  | False |  | Database default |

## RateRule / `parking_raterule`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| rate_version_id | ForeignKey |  | False | RateVersion | Database default |
| weekdays | JSONField |  | False |  | Database default |
| start_minute | PositiveSmallIntegerField |  | False |  | Database default |
| end_minute | PositiveSmallIntegerField |  | False |  | Database default |
| hourly_hkd | DecimalField | 10,2 | False |  | Database default |
| evidence_quote | TextField |  | False |  | Database default |

## Reservation / `parking_reservation`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| vehicle_id | ForeignKey |  | False | PlayerVehicle | Database default |
| availability_id | ForeignKey |  | False | ParkingAvailability | Database default |
| rate_version_id | ForeignKey |  | False | RateVersion | Database default |
| start_at | DateTimeField |  | False |  | Database default |
| end_at | DateTimeField |  | False |  | Database default |
| status | CharField | 40 | False |  | Database default |
| failure_reason | CharField | 200 | False |  | Database default |
| created_at | DateTimeField |  | False |  | Database default |

## ParkingSession / `parking_parkingsession`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| vehicle_id | ForeignKey |  | False | PlayerVehicle | Database default |
| availability_id | ForeignKey |  | False | ParkingAvailability | Database default |
| rate_version_id | ForeignKey |  | False | RateVersion | Database default |
| reservation_id | OneToOneField |  | True | Reservation | Database default |
| owner_at_start_id | ForeignKey |  | True | Player | Database default |
| active_vehicle_id | BigIntegerField |  | True | UNIQUE | Database default |
| started_at | DateTimeField |  | False |  | Database default |
| ended_at | DateTimeField |  | True |  | Database default |
| status | CharField | 16 | False |  | Database default |
| end_reason | CharField | 40 | False |  | Database default |

## ParkingCharge / `parking_parkingcharge`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| session_id | OneToOneField |  | False | ParkingSession | Database default |
| actual_duration_seconds | PositiveBigIntegerField |  | False |  | Database default |
| grace_threshold_seconds | PositiveIntegerField |  | False |  | Database default |
| grace_exempted | BooleanField |  | False |  | Database default |
| billed_hours | PositiveIntegerField |  | False |  | Database default |
| total_fee_coins | BigIntegerField |  | False |  | Database default |
| status | CharField | 15 | False |  | Database default |
| settled_at | DateTimeField |  | False |  | Database default |
| rule_version | CharField | 30 | False |  | Database default |

## ChargeLine / `parking_chargeline`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| charge_id | ForeignKey |  | False | ParkingCharge | Database default |
| rate_rule_id | ForeignKey |  | False | RateRule | Database default |
| hour_index | PositiveIntegerField |  | False |  | Database default |
| block_start_at | DateTimeField |  | False |  | Database default |
| hourly_fee_coins | BigIntegerField |  | False |  | Database default |
| line_fee_coins | BigIntegerField |  | False |  | Database default |

## IdempotencyRecord / `parking_idempotencyrecord`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| scope | CharField | 100 | False |  | utf8mb4_0900_bin |
| key | CharField | 100 | False |  | utf8mb4_0900_bin |
| request_hash | CharField | 64 | False |  | Database default |
| response | JSONField |  | True |  | Database default |
| status_code | PositiveSmallIntegerField |  | False |  | Database default |
| created_at | DateTimeField |  | False |  | Database default |

## SyncRun / `parking_syncrun`

| Column | Type | Length / precision | Nullable | Key or related model | Collation |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | Database default |
| kind | CharField | 30 | False |  | Database default |
| started_at | DateTimeField |  | False |  | Database default |
| finished_at | DateTimeField |  | True |  | Database default |
| success | BooleanField |  | False |  | Database default |
| stats | JSONField |  | False |  | Database default |
| error | TextField |  | False |  | Database default |
