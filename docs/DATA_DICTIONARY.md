# 数据字典

由 scripts/export_dictionary.py 从实际 Django models 自动生成。


## ResourceLock / `parking_resourcelock`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| key | CharField | 160 | False | PK | 数据库默认 |

## Player / `parking_player`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| nickname | CharField | 40 | False |  | 数据库默认 |
| active_nickname_key | CharField | 120 | True | UNIQUE | utf8mb4_0900_bin |
| coin_balance | BigIntegerField |  | False |  | 数据库默认 |
| status | CharField | 12 | False |  | 数据库默认 |
| created_at | DateTimeField |  | False |  | 数据库默认 |
| deleted_at | DateTimeField |  | True |  | 数据库默认 |

## AuthSession / `parking_authsession`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| player_id | ForeignKey |  | False | Player | 数据库默认 |
| token_hash | CharField | 64 | False | UNIQUE | 数据库默认 |
| expires_at | DateTimeField |  | False |  | 数据库默认 |
| revoked_at | DateTimeField |  | True |  | 数据库默认 |
| created_at | DateTimeField |  | False |  | 数据库默认 |

## CoinTransaction / `parking_cointransaction`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| player_id | ForeignKey |  | False | Player | 数据库默认 |
| type | CharField | 30 | False |  | 数据库默认 |
| amount | BigIntegerField |  | False |  | 数据库默认 |
| balance_after | BigIntegerField |  | False |  | 数据库默认 |
| correlation_id | CharField | 80 | False |  | 数据库默认 |
| reference | CharField | 150 | False |  | 数据库默认 |
| created_at | DateTimeField |  | False |  | 数据库默认 |

## RawImport / `parking_rawimport`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| source_url | CharField | 1000 | False |  | 数据库默认 |
| source_id | CharField | 80 | False |  | 数据库默认 |
| kind | CharField | 30 | False |  | 数据库默认 |
| payload | JSONField |  | False |  | 数据库默认 |
| sha256 | CharField | 64 | False |  | 数据库默认 |
| received_at | DateTimeField |  | False |  | 数据库默认 |

## ParkingLot / `parking_parkinglot`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| park_id | CharField | 40 | False | PK | 数据库默认 |
| name_en | CharField | 300 | False |  | 数据库默认 |
| name_tc | CharField | 300 | False |  | 数据库默认 |
| name_sc | CharField | 300 | False |  | 数据库默认 |
| address | TextField |  | False |  | 数据库默认 |
| district | CharField | 100 | False |  | 数据库默认 |
| latitude | FloatField |  | False |  | 数据库默认 |
| longitude | FloatField |  | False |  | 数据库默认 |
| opening_status | CharField | 20 | False |  | 数据库默认 |
| operational_status | CharField | 20 | False |  | 数据库默认 |
| raw_height | DecimalField | 6,3 | True |  | 数据库默认 |
| raw_remark | JSONField |  | False |  | 数据库默认 |
| remark_hash | CharField | 64 | False |  | 数据库默认 |
| source_url | CharField | 1000 | False |  | 数据库默认 |
| source_updated_at | DateTimeField |  | True |  | 数据库默认 |
| unavailable_reason | CharField | 150 | False |  | 数据库默认 |
| unavailable_at | DateTimeField |  | True |  | 数据库默认 |
| missing_sync_count | PositiveIntegerField |  | False |  | 数据库默认 |
| last_seen_at | DateTimeField |  | True |  | 数据库默认 |

## ExtractionResult / `parking_extractionresult`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| park_id | ForeignKey |  | True | ParkingLot | 数据库默认 |
| source_id | CharField | 80 | False |  | 数据库默认 |
| raw_import_id | ForeignKey |  | True | RawImport | 数据库默认 |
| remark_hash | CharField | 64 | False |  | 数据库默认 |
| model_version | CharField | 80 | False |  | 数据库默认 |
| schema_version | CharField | 30 | False |  | 数据库默认 |
| status | CharField | 30 | False |  | 数据库默认 |
| evidence_json | JSONField |  | False |  | 数据库默认 |
| error | TextField |  | False |  | 数据库默认 |
| created_at | DateTimeField |  | False |  | 数据库默认 |

## ParkingClaim / `parking_parkingclaim`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| player_id | ForeignKey |  | False | Player | 数据库默认 |
| park_id | ForeignKey |  | False | ParkingLot | 数据库默认 |
| active_park_id | CharField | 40 | True | UNIQUE | 数据库默认 |
| claim_type | CharField | 10 | False |  | 数据库默认 |
| cost | BigIntegerField |  | False |  | 数据库默认 |
| claimed_at | DateTimeField |  | False |  | 数据库默认 |
| released_at | DateTimeField |  | True |  | 数据库默认 |
| release_reason | CharField | 40 | False |  | 数据库默认 |

## VehicleType / `parking_vehicletype`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| type_code | CharField | 1 | False | PK | 数据库默认 |
| type_name | CharField | 60 | False |  | 数据库默认 |

## VehicleModel / `parking_vehiclemodel`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| type_id | ForeignKey |  | False | VehicleType | 数据库默认 |
| brand | CharField | 80 | False |  | 数据库默认 |
| model_name | CharField | 150 | False |  | 数据库默认 |
| variant | CharField | 200 | False |  | 数据库默认 |
| height_mm | PositiveIntegerField |  | False |  | 数据库默认 |
| purchase_price | PositiveBigIntegerField |  | False |  | 数据库默认 |
| recycle_value | PositiveBigIntegerField |  | False |  | 数据库默认 |
| spec_source_url | CharField | 1000 | False |  | 数据库默认 |
| evidence_quote | TextField |  | False |  | 数据库默认 |
| extracted_at | DateTimeField |  | False |  | 数据库默认 |
| provenance | JSONField |  | False |  | 数据库默认 |
| is_active | BooleanField |  | False |  | 数据库默认 |

## PlayerVehicle / `parking_playervehicle`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| player_id | ForeignKey |  | False | Player | 数据库默认 |
| model_id | ForeignKey |  | False | VehicleModel | 数据库默认 |
| status | CharField | 16 | False |  | 数据库默认 |
| purchased_price | PositiveBigIntegerField |  | False |  | 数据库默认 |
| purchased_at | DateTimeField |  | False |  | 数据库默认 |
| recycled_at | DateTimeField |  | True |  | 数据库默认 |

## ParkingAvailability / `parking_parkingavailability`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| park_id | ForeignKey |  | False | ParkingLot | 数据库默认 |
| type_id | ForeignKey |  | False | VehicleType | 数据库默认 |
| service_category | CharField | 20 | False |  | 数据库默认 |
| current_external_vacancy | IntegerField |  | False |  | 数据库默认 |
| vacancy_type | CharField | 12 | False |  | 数据库默认 |
| operator_lastupdate | DateTimeField |  | True |  | 数据库默认 |
| received_at | DateTimeField |  | True |  | 数据库默认 |
| effective_height_mm | PositiveIntegerField |  | True |  | 数据库默认 |
| height_basis | CharField | 30 | False |  | 数据库默认 |
| is_playable | BooleanField |  | False |  | 数据库默认 |
| opening_rules | JSONField |  | False |  | 数据库默认 |
| last_manual_refresh_at | DateTimeField |  | True |  | 数据库默认 |

## VacancySnapshot / `parking_vacancysnapshot`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| availability_id | ForeignKey |  | False | ParkingAvailability | 数据库默认 |
| vacancy_type | CharField | 12 | False |  | 数据库默认 |
| external_vacancy | IntegerField |  | False |  | 数据库默认 |
| operator_lastupdate | DateTimeField |  | True |  | 数据库默认 |
| received_at | DateTimeField |  | False |  | 数据库默认 |
| raw_payload_hash | CharField | 64 | False |  | 数据库默认 |

## RateVersion / `parking_rateversion`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| availability_id | ForeignKey |  | False | ParkingAvailability | 数据库默认 |
| extraction_id | ForeignKey |  | False | ExtractionResult | 数据库默认 |
| version | PositiveIntegerField |  | False |  | 数据库默认 |
| effective_from | DateTimeField |  | False |  | 数据库默认 |
| enabled | BooleanField |  | False |  | 数据库默认 |

## RateRule / `parking_raterule`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| rate_version_id | ForeignKey |  | False | RateVersion | 数据库默认 |
| weekdays | JSONField |  | False |  | 数据库默认 |
| start_minute | PositiveSmallIntegerField |  | False |  | 数据库默认 |
| end_minute | PositiveSmallIntegerField |  | False |  | 数据库默认 |
| hourly_hkd | DecimalField | 10,2 | False |  | 数据库默认 |
| evidence_quote | TextField |  | False |  | 数据库默认 |

## Reservation / `parking_reservation`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| vehicle_id | ForeignKey |  | False | PlayerVehicle | 数据库默认 |
| availability_id | ForeignKey |  | False | ParkingAvailability | 数据库默认 |
| rate_version_id | ForeignKey |  | False | RateVersion | 数据库默认 |
| start_at | DateTimeField |  | False |  | 数据库默认 |
| end_at | DateTimeField |  | False |  | 数据库默认 |
| status | CharField | 40 | False |  | 数据库默认 |
| failure_reason | CharField | 200 | False |  | 数据库默认 |
| created_at | DateTimeField |  | False |  | 数据库默认 |

## ParkingSession / `parking_parkingsession`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| vehicle_id | ForeignKey |  | False | PlayerVehicle | 数据库默认 |
| availability_id | ForeignKey |  | False | ParkingAvailability | 数据库默认 |
| rate_version_id | ForeignKey |  | False | RateVersion | 数据库默认 |
| reservation_id | OneToOneField |  | True | Reservation | 数据库默认 |
| owner_at_start_id | ForeignKey |  | True | Player | 数据库默认 |
| active_vehicle_id | BigIntegerField |  | True | UNIQUE | 数据库默认 |
| started_at | DateTimeField |  | False |  | 数据库默认 |
| ended_at | DateTimeField |  | True |  | 数据库默认 |
| status | CharField | 16 | False |  | 数据库默认 |
| end_reason | CharField | 40 | False |  | 数据库默认 |

## ParkingCharge / `parking_parkingcharge`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| session_id | OneToOneField |  | False | ParkingSession | 数据库默认 |
| actual_duration_seconds | PositiveBigIntegerField |  | False |  | 数据库默认 |
| grace_threshold_seconds | PositiveIntegerField |  | False |  | 数据库默认 |
| grace_exempted | BooleanField |  | False |  | 数据库默认 |
| billed_hours | PositiveIntegerField |  | False |  | 数据库默认 |
| total_fee_coins | BigIntegerField |  | False |  | 数据库默认 |
| status | CharField | 15 | False |  | 数据库默认 |
| settled_at | DateTimeField |  | False |  | 数据库默认 |
| rule_version | CharField | 30 | False |  | 数据库默认 |

## ChargeLine / `parking_chargeline`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| charge_id | ForeignKey |  | False | ParkingCharge | 数据库默认 |
| rate_rule_id | ForeignKey |  | False | RateRule | 数据库默认 |
| hour_index | PositiveIntegerField |  | False |  | 数据库默认 |
| block_start_at | DateTimeField |  | False |  | 数据库默认 |
| hourly_fee_coins | BigIntegerField |  | False |  | 数据库默认 |
| line_fee_coins | BigIntegerField |  | False |  | 数据库默认 |

## IdempotencyRecord / `parking_idempotencyrecord`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| scope | CharField | 100 | False |  | utf8mb4_0900_bin |
| key | CharField | 100 | False |  | utf8mb4_0900_bin |
| request_hash | CharField | 64 | False |  | 数据库默认 |
| response | JSONField |  | True |  | 数据库默认 |
| status_code | PositiveSmallIntegerField |  | False |  | 数据库默认 |
| created_at | DateTimeField |  | False |  | 数据库默认 |

## SyncRun / `parking_syncrun`

| 字段 | 类型 | 长度/精度 | 可空 | 键或关联 | 显式排序规则 |
|---|---|---|---|---|---|
| id | BigAutoField |  | False | PK | 数据库默认 |
| kind | CharField | 30 | False |  | 数据库默认 |
| started_at | DateTimeField |  | False |  | 数据库默认 |
| finished_at | DateTimeField |  | True |  | 数据库默认 |
| success | BooleanField |  | False |  | 数据库默认 |
| stats | JSONField |  | False |  | 数据库默认 |
| error | TextField |  | False |  | 数据库默认 |
