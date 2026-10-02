# 数据字典

由 scripts/export_dictionary.py 从实际 Django models 自动生成。


## ResourceLock / `parking_resourcelock`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| key | CharField | False | PK |

## Player / `parking_player`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| nickname | CharField | False |  |
| active_nickname_key | CharField | True | UNIQUE |
| coin_balance | BigIntegerField | False |  |
| status | CharField | False |  |
| created_at | DateTimeField | False |  |
| deleted_at | DateTimeField | True |  |

## AuthSession / `parking_authsession`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| player_id | ForeignKey | False | Player |
| token_hash | CharField | False | UNIQUE |
| expires_at | DateTimeField | False |  |
| revoked_at | DateTimeField | True |  |
| created_at | DateTimeField | False |  |

## CoinTransaction / `parking_cointransaction`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| player_id | ForeignKey | False | Player |
| type | CharField | False |  |
| amount | BigIntegerField | False |  |
| balance_after | BigIntegerField | False |  |
| correlation_id | CharField | False |  |
| reference | CharField | False |  |
| created_at | DateTimeField | False |  |

## RawImport / `parking_rawimport`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| source_url | CharField | False |  |
| source_id | CharField | False |  |
| kind | CharField | False |  |
| payload | JSONField | False |  |
| sha256 | CharField | False |  |
| received_at | DateTimeField | False |  |

## ParkingLot / `parking_parkinglot`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| park_id | CharField | False | PK |
| name_en | CharField | False |  |
| name_tc | CharField | False |  |
| name_sc | CharField | False |  |
| address | TextField | False |  |
| district | CharField | False |  |
| latitude | FloatField | False |  |
| longitude | FloatField | False |  |
| opening_status | CharField | False |  |
| operational_status | CharField | False |  |
| raw_height | DecimalField | True |  |
| raw_remark | JSONField | False |  |
| remark_hash | CharField | False |  |
| source_url | CharField | False |  |
| source_updated_at | DateTimeField | True |  |
| unavailable_reason | CharField | False |  |
| unavailable_at | DateTimeField | True |  |
| missing_sync_count | PositiveIntegerField | False |  |
| last_seen_at | DateTimeField | True |  |

## ExtractionResult / `parking_extractionresult`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| park_id | ForeignKey | True | ParkingLot |
| source_id | CharField | False |  |
| raw_import_id | ForeignKey | True | RawImport |
| remark_hash | CharField | False |  |
| model_version | CharField | False |  |
| schema_version | CharField | False |  |
| status | CharField | False |  |
| evidence_json | JSONField | False |  |
| error | TextField | False |  |
| created_at | DateTimeField | False |  |

## ParkingClaim / `parking_parkingclaim`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| player_id | ForeignKey | False | Player |
| park_id | ForeignKey | False | ParkingLot |
| active_park_id | CharField | True | UNIQUE |
| claim_type | CharField | False |  |
| cost | BigIntegerField | False |  |
| claimed_at | DateTimeField | False |  |
| released_at | DateTimeField | True |  |
| release_reason | CharField | False |  |

## VehicleType / `parking_vehicletype`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| type_code | CharField | False | PK |
| type_name | CharField | False |  |

## VehicleModel / `parking_vehiclemodel`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| type_id | ForeignKey | False | VehicleType |
| brand | CharField | False |  |
| model_name | CharField | False |  |
| variant | CharField | False |  |
| height_mm | PositiveIntegerField | False |  |
| purchase_price | PositiveBigIntegerField | False |  |
| recycle_value | PositiveBigIntegerField | False |  |
| spec_source_url | CharField | False |  |
| evidence_quote | TextField | False |  |
| extracted_at | DateTimeField | False |  |
| provenance | JSONField | False |  |
| is_active | BooleanField | False |  |

## PlayerVehicle / `parking_playervehicle`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| player_id | ForeignKey | False | Player |
| model_id | ForeignKey | False | VehicleModel |
| status | CharField | False |  |
| purchased_price | PositiveBigIntegerField | False |  |
| purchased_at | DateTimeField | False |  |
| recycled_at | DateTimeField | True |  |

## ParkingAvailability / `parking_parkingavailability`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| park_id | ForeignKey | False | ParkingLot |
| type_id | ForeignKey | False | VehicleType |
| service_category | CharField | False |  |
| current_external_vacancy | IntegerField | False |  |
| vacancy_type | CharField | False |  |
| operator_lastupdate | DateTimeField | True |  |
| received_at | DateTimeField | True |  |
| effective_height_mm | PositiveIntegerField | True |  |
| height_basis | CharField | False |  |
| is_playable | BooleanField | False |  |
| opening_rules | JSONField | False |  |
| last_manual_refresh_at | DateTimeField | True |  |

## VacancySnapshot / `parking_vacancysnapshot`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| availability_id | ForeignKey | False | ParkingAvailability |
| vacancy_type | CharField | False |  |
| external_vacancy | IntegerField | False |  |
| operator_lastupdate | DateTimeField | True |  |
| received_at | DateTimeField | False |  |
| raw_payload_hash | CharField | False |  |

## RateVersion / `parking_rateversion`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| availability_id | ForeignKey | False | ParkingAvailability |
| extraction_id | ForeignKey | False | ExtractionResult |
| version | PositiveIntegerField | False |  |
| effective_from | DateTimeField | False |  |
| enabled | BooleanField | False |  |

## RateRule / `parking_raterule`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| rate_version_id | ForeignKey | False | RateVersion |
| weekdays | JSONField | False |  |
| start_minute | PositiveSmallIntegerField | False |  |
| end_minute | PositiveSmallIntegerField | False |  |
| hourly_hkd | DecimalField | False |  |
| evidence_quote | TextField | False |  |

## Reservation / `parking_reservation`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| vehicle_id | ForeignKey | False | PlayerVehicle |
| availability_id | ForeignKey | False | ParkingAvailability |
| rate_version_id | ForeignKey | False | RateVersion |
| start_at | DateTimeField | False |  |
| end_at | DateTimeField | False |  |
| status | CharField | False |  |
| failure_reason | CharField | False |  |
| created_at | DateTimeField | False |  |

## ParkingSession / `parking_parkingsession`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| vehicle_id | ForeignKey | False | PlayerVehicle |
| availability_id | ForeignKey | False | ParkingAvailability |
| rate_version_id | ForeignKey | False | RateVersion |
| reservation_id | OneToOneField | True | Reservation |
| owner_at_start_id | ForeignKey | True | Player |
| active_vehicle_id | BigIntegerField | True | UNIQUE |
| started_at | DateTimeField | False |  |
| ended_at | DateTimeField | True |  |
| status | CharField | False |  |
| end_reason | CharField | False |  |

## ParkingCharge / `parking_parkingcharge`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| session_id | OneToOneField | False | ParkingSession |
| actual_duration_seconds | PositiveBigIntegerField | False |  |
| grace_threshold_seconds | PositiveIntegerField | False |  |
| grace_exempted | BooleanField | False |  |
| billed_hours | PositiveIntegerField | False |  |
| total_fee_coins | BigIntegerField | False |  |
| status | CharField | False |  |
| settled_at | DateTimeField | False |  |
| rule_version | CharField | False |  |

## ChargeLine / `parking_chargeline`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| charge_id | ForeignKey | False | ParkingCharge |
| rate_rule_id | ForeignKey | False | RateRule |
| hour_index | PositiveIntegerField | False |  |
| block_start_at | DateTimeField | False |  |
| hourly_fee_coins | BigIntegerField | False |  |
| line_fee_coins | BigIntegerField | False |  |

## IdempotencyRecord / `parking_idempotencyrecord`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| scope | CharField | False |  |
| key | CharField | False |  |
| request_hash | CharField | False |  |
| response | JSONField | True |  |
| status_code | PositiveSmallIntegerField | False |  |
| created_at | DateTimeField | False |  |

## SyncRun / `parking_syncrun`

| 字段 | 类型 | 可空 | 键或关联 |
|---|---|---|---|
| id | BigAutoField | False | PK |
| kind | CharField | False |  |
| started_at | DateTimeField | False |  |
| finished_at | DateTimeField | True |  |
| success | BooleanField | False |  |
| stats | JSONField | False |  |
| error | TextField | False |  |
