-- Django migration SQL: apply 0001 then 0002; use manage.py migrate for installation.

--
-- Create model ParkingLot
--
CREATE TABLE `parking_parkinglot` (`park_id` varchar(40) NOT NULL PRIMARY KEY, `name_en` varchar(300) NOT NULL, `name_tc` varchar(300) NOT NULL, `name_sc` varchar(300) NOT NULL, `address` longtext NOT NULL, `district` varchar(100) NOT NULL, `latitude` double precision NOT NULL, `longitude` double precision NOT NULL, `opening_status` varchar(20) NOT NULL, `operational_status` varchar(20) NOT NULL, `raw_height` numeric(6, 3) NULL, `raw_remark` json NOT NULL, `remark_hash` varchar(64) NOT NULL, `source_url` varchar(1000) NOT NULL, `source_updated_at` datetime(6) NULL, `unavailable_reason` varchar(150) NOT NULL, `unavailable_at` datetime(6) NULL, `missing_sync_count` integer UNSIGNED NOT NULL CHECK (`missing_sync_count` >= 0), `last_seen_at` datetime(6) NULL);
--
-- Create model Player
--
CREATE TABLE `parking_player` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `nickname` varchar(40) NOT NULL, `active_nickname_key` varchar(120) NULL UNIQUE, `coin_balance` bigint NOT NULL, `status` varchar(12) NOT NULL, `created_at` datetime(6) NOT NULL, `deleted_at` datetime(6) NULL);
--
-- Create model RawImport
--
CREATE TABLE `parking_rawimport` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `source_url` varchar(1000) NOT NULL, `source_id` varchar(80) NOT NULL, `kind` varchar(30) NOT NULL, `payload` json NOT NULL, `sha256` varchar(64) NOT NULL, `received_at` datetime(6) NOT NULL);
--
-- Create model ResourceLock
--
CREATE TABLE `parking_resourcelock` (`key` varchar(160) NOT NULL PRIMARY KEY);
--
-- Create model SyncRun
--
CREATE TABLE `parking_syncrun` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `kind` varchar(30) NOT NULL, `started_at` datetime(6) NOT NULL, `finished_at` datetime(6) NULL, `success` bool NOT NULL, `stats` json NOT NULL, `error` longtext NOT NULL);
--
-- Create model VehicleModel
--
CREATE TABLE `parking_vehiclemodel` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `brand` varchar(80) NOT NULL, `model_name` varchar(150) NOT NULL, `variant` varchar(200) NOT NULL, `height_mm` integer UNSIGNED NOT NULL CHECK (`height_mm` >= 0), `purchase_price` bigint UNSIGNED NOT NULL CHECK (`purchase_price` >= 0), `recycle_value` bigint UNSIGNED NOT NULL CHECK (`recycle_value` >= 0), `spec_source_url` varchar(1000) NOT NULL, `evidence_quote` longtext NOT NULL, `extracted_at` datetime(6) NOT NULL, `provenance` json NOT NULL, `is_active` bool NOT NULL);
--
-- Create model VehicleType
--
CREATE TABLE `parking_vehicletype` (`type_code` varchar(1) NOT NULL PRIMARY KEY, `type_name` varchar(60) NOT NULL);
--
-- Create model IdempotencyRecord
--
CREATE TABLE `parking_idempotencyrecord` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `scope` varchar(100) NOT NULL, `key` varchar(100) NOT NULL, `request_hash` varchar(64) NOT NULL, `response` json NULL, `status_code` smallint UNSIGNED NOT NULL CHECK (`status_code` >= 0), `created_at` datetime(6) NOT NULL, CONSTRAINT `idempotency_unique` UNIQUE (`scope`, `key`));
--
-- Create model ParkingAvailability
--
CREATE TABLE `parking_parkingavailability` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `service_category` varchar(20) NOT NULL, `current_external_vacancy` integer NOT NULL, `vacancy_type` varchar(12) NOT NULL, `operator_lastupdate` datetime(6) NULL, `received_at` datetime(6) NULL, `effective_height_mm` integer UNSIGNED NULL CHECK (`effective_height_mm` >= 0), `height_basis` varchar(30) NOT NULL, `is_playable` bool NOT NULL, `opening_rules` json NOT NULL, `last_manual_refresh_at` datetime(6) NULL, `park_id` varchar(40) NOT NULL, `type_id` varchar(1) NOT NULL);
--
-- Create model ExtractionResult
--
CREATE TABLE `parking_extractionresult` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `source_id` varchar(80) NOT NULL, `remark_hash` varchar(64) NOT NULL, `model_version` varchar(80) NOT NULL, `schema_version` varchar(30) NOT NULL, `status` varchar(30) NOT NULL, `evidence_json` json NOT NULL, `error` longtext NOT NULL, `created_at` datetime(6) NOT NULL, `park_id` varchar(40) NULL, `raw_import_id` bigint NULL);
--
-- Create model ParkingSession
--
CREATE TABLE `parking_parkingsession` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `started_at` datetime(6) NOT NULL, `ended_at` datetime(6) NULL, `status` varchar(16) NOT NULL, `end_reason` varchar(40) NOT NULL, `availability_id` bigint NOT NULL, `owner_at_start_id` bigint NULL);
--
-- Create model ParkingCharge
--
CREATE TABLE `parking_parkingcharge` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `actual_duration_seconds` bigint UNSIGNED NOT NULL CHECK (`actual_duration_seconds` >= 0), `grace_threshold_seconds` integer UNSIGNED NOT NULL CHECK (`grace_threshold_seconds` >= 0), `grace_exempted` bool NOT NULL, `billed_hours` integer UNSIGNED NOT NULL CHECK (`billed_hours` >= 0), `total_fee_coins` bigint NOT NULL, `status` varchar(15) NOT NULL, `settled_at` datetime(6) NOT NULL, `rule_version` varchar(30) NOT NULL, `session_id` bigint NOT NULL UNIQUE);
--
-- Create model ParkingClaim
--
CREATE TABLE `parking_parkingclaim` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `active_park_id` varchar(40) GENERATED ALWAYS AS (CASE WHEN `released_at` IS NULL THEN `park_id` ELSE NULL END) STORED UNIQUE, `claim_type` varchar(10) NOT NULL, `cost` bigint NOT NULL, `claimed_at` datetime(6) NOT NULL, `released_at` datetime(6) NULL, `release_reason` varchar(40) NOT NULL, `park_id` varchar(40) NOT NULL, `player_id` bigint NOT NULL);
--
-- Create model AuthSession
--
CREATE TABLE `parking_authsession` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `token_hash` varchar(64) NOT NULL UNIQUE, `expires_at` datetime(6) NOT NULL, `revoked_at` datetime(6) NULL, `created_at` datetime(6) NOT NULL, `player_id` bigint NOT NULL);
--
-- Create model PlayerVehicle
--
CREATE TABLE `parking_playervehicle` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `status` varchar(16) NOT NULL, `purchased_price` bigint UNSIGNED NOT NULL CHECK (`purchased_price` >= 0), `purchased_at` datetime(6) NOT NULL, `recycled_at` datetime(6) NULL, `player_id` bigint NOT NULL, `model_id` bigint NOT NULL);
--
-- Add field vehicle to parkingsession
--
ALTER TABLE `parking_parkingsession` ADD COLUMN `vehicle_id` bigint NOT NULL , ADD CONSTRAINT `parking_parkingsessi_vehicle_id_a39840cf_fk_parking_p` FOREIGN KEY (`vehicle_id`) REFERENCES `parking_playervehicle`(`id`);
--
-- Create model RateVersion
--
CREATE TABLE `parking_rateversion` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `version` integer UNSIGNED NOT NULL CHECK (`version` >= 0), `effective_from` datetime(6) NOT NULL, `enabled` bool NOT NULL, `availability_id` bigint NOT NULL, `extraction_id` bigint NOT NULL);
--
-- Create model RateRule
--
CREATE TABLE `parking_raterule` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `weekdays` json NOT NULL, `start_minute` smallint UNSIGNED NOT NULL CHECK (`start_minute` >= 0), `end_minute` smallint UNSIGNED NOT NULL CHECK (`end_minute` >= 0), `hourly_hkd` numeric(10, 2) NOT NULL, `evidence_quote` longtext NOT NULL, `rate_version_id` bigint NOT NULL);
--
-- Add field rate_version to parkingsession
--
ALTER TABLE `parking_parkingsession` ADD COLUMN `rate_version_id` bigint NOT NULL , ADD CONSTRAINT `parking_parkingsessi_rate_version_id_2c6898b7_fk_parking_r` FOREIGN KEY (`rate_version_id`) REFERENCES `parking_rateversion`(`id`);
--
-- Create model Reservation
--
CREATE TABLE `parking_reservation` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `start_at` datetime(6) NOT NULL, `end_at` datetime(6) NOT NULL, `status` varchar(40) NOT NULL, `failure_reason` varchar(200) NOT NULL, `created_at` datetime(6) NOT NULL, `availability_id` bigint NOT NULL, `rate_version_id` bigint NOT NULL, `vehicle_id` bigint NOT NULL);
--
-- Add field reservation to parkingsession
--
ALTER TABLE `parking_parkingsession` ADD COLUMN `reservation_id` bigint NULL UNIQUE , ADD CONSTRAINT `parking_parkingsessi_reservation_id_4f83ffe2_fk_parking_r` FOREIGN KEY (`reservation_id`) REFERENCES `parking_reservation`(`id`);
--
-- Create model VacancySnapshot
--
CREATE TABLE `parking_vacancysnapshot` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `vacancy_type` varchar(12) NOT NULL, `external_vacancy` integer NOT NULL, `operator_lastupdate` datetime(6) NULL, `received_at` datetime(6) NOT NULL, `raw_payload_hash` varchar(64) NOT NULL, `availability_id` bigint NOT NULL);
--
-- Add field type to vehiclemodel
--
ALTER TABLE `parking_vehiclemodel` ADD COLUMN `type_id` varchar(1) NOT NULL , ADD CONSTRAINT `parking_vehiclemodel_type_id_e5670548_fk_parking_v` FOREIGN KEY (`type_id`) REFERENCES `parking_vehicletype`(`type_code`);
--
-- Create model CoinTransaction
--
CREATE TABLE `parking_cointransaction` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `type` varchar(30) NOT NULL, `amount` bigint NOT NULL, `balance_after` bigint NOT NULL, `correlation_id` varchar(80) NOT NULL, `reference` varchar(150) NOT NULL, `created_at` datetime(6) NOT NULL, `player_id` bigint NOT NULL, CONSTRAINT `coin_event_once` UNIQUE (`player_id`, `type`, `reference`));
--
-- Create model ChargeLine
--
CREATE TABLE `parking_chargeline` (`id` bigint AUTO_INCREMENT NOT NULL PRIMARY KEY, `hour_index` integer UNSIGNED NOT NULL CHECK (`hour_index` >= 0), `block_start_at` datetime(6) NOT NULL, `hourly_fee_coins` bigint NOT NULL, `line_fee_coins` bigint NOT NULL, `charge_id` bigint NOT NULL, `rate_rule_id` bigint NOT NULL, CONSTRAINT `charge_hour_unique` UNIQUE (`charge_id`, `hour_index`));
--
-- Create constraint rate_version_unique on model rateversion
--
ALTER TABLE `parking_rateversion` ADD CONSTRAINT `rate_version_unique` UNIQUE (`availability_id`, `version`);
--
-- Create constraint rate_valid_interval on model raterule
--
ALTER TABLE `parking_raterule` ADD CONSTRAINT `rate_valid_interval` CHECK (`start_minute` < (`end_minute`));
--
-- Create constraint rate_valid_day on model raterule
--
ALTER TABLE `parking_raterule` ADD CONSTRAINT `rate_valid_day` CHECK (`end_minute` <= 1440);
--
-- Create constraint rate_nonnegative on model raterule
--
ALTER TABLE `parking_raterule` ADD CONSTRAINT `rate_nonnegative` CHECK (`hourly_hkd` >= 0);
--
-- Create index extraction_version on field(s) source_id, remark_hash, model_version, schema_version of model extractionresult
--
CREATE INDEX `extraction_version` ON `parking_extractionresult` (`source_id`, `remark_hash`, `model_version`, `schema_version`);
--
-- Create index reservation_overlap on field(s) availability, status, start_at, end_at of model reservation
--
CREATE INDEX `reservation_overlap` ON `parking_reservation` (`availability_id`, `status`, `start_at`, `end_at`);
--
-- Create constraint reservation_valid_interval on model reservation
--
ALTER TABLE `parking_reservation` ADD CONSTRAINT `reservation_valid_interval` CHECK (`start_at` < (`end_at`));
--
-- Create index session_occupancy on field(s) availability, status of model parkingsession
--
CREATE INDEX `session_occupancy` ON `parking_parkingsession` (`availability_id`, `status`);
--
-- Create index vacancy_latest on field(s) availability, -received_at of model vacancysnapshot
--
CREATE INDEX `vacancy_latest` ON `parking_vacancysnapshot` (`availability_id`, `received_at` DESC);
--
-- Create constraint vehicle_height_positive on model vehiclemodel
--
ALTER TABLE `parking_vehiclemodel` ADD CONSTRAINT `vehicle_height_positive` CHECK (`height_mm` > 0);
--
-- Create constraint availability_unique on model parkingavailability
--
ALTER TABLE `parking_parkingavailability` ADD CONSTRAINT `availability_unique` UNIQUE (`park_id`, `type_id`, `service_category`);
--
-- Add field active_vehicle_id to parkingsession
--
ALTER TABLE `parking_parkingsession` ADD COLUMN `active_vehicle_id` bigint GENERATED ALWAYS AS (CASE WHEN `status` = 'ACTIVE' THEN `vehicle_id` ELSE NULL END) STORED UNIQUE;
CREATE INDEX `parking_parkinglot_district_b6e8082b` ON `parking_parkinglot` (`district`);
CREATE INDEX `parking_parkinglot_operational_status_1b58db52` ON `parking_parkinglot` (`operational_status`);
CREATE INDEX `parking_rawimport_source_id_0b7089f5` ON `parking_rawimport` (`source_id`);
ALTER TABLE `parking_parkingavailability` ADD CONSTRAINT `parking_parkingavail_park_id_463b3c62_fk_parking_p` FOREIGN KEY (`park_id`) REFERENCES `parking_parkinglot` (`park_id`);
ALTER TABLE `parking_parkingavailability` ADD CONSTRAINT `parking_parkingavail_type_id_64368b0e_fk_parking_v` FOREIGN KEY (`type_id`) REFERENCES `parking_vehicletype` (`type_code`);
ALTER TABLE `parking_extractionresult` ADD CONSTRAINT `parking_extractionre_park_id_125d8f6f_fk_parking_p` FOREIGN KEY (`park_id`) REFERENCES `parking_parkinglot` (`park_id`);
ALTER TABLE `parking_extractionresult` ADD CONSTRAINT `parking_extractionre_raw_import_id_9b900115_fk_parking_r` FOREIGN KEY (`raw_import_id`) REFERENCES `parking_rawimport` (`id`);
ALTER TABLE `parking_parkingsession` ADD CONSTRAINT `parking_parkingsessi_availability_id_918e87fc_fk_parking_p` FOREIGN KEY (`availability_id`) REFERENCES `parking_parkingavailability` (`id`);
ALTER TABLE `parking_parkingsession` ADD CONSTRAINT `parking_parkingsessi_owner_at_start_id_72b37557_fk_parking_p` FOREIGN KEY (`owner_at_start_id`) REFERENCES `parking_player` (`id`);
ALTER TABLE `parking_parkingcharge` ADD CONSTRAINT `parking_parkingcharg_session_id_03f98aa4_fk_parking_p` FOREIGN KEY (`session_id`) REFERENCES `parking_parkingsession` (`id`);
ALTER TABLE `parking_parkingclaim` ADD CONSTRAINT `parking_parkingclaim_park_id_e2f848f1_fk_parking_p` FOREIGN KEY (`park_id`) REFERENCES `parking_parkinglot` (`park_id`);
ALTER TABLE `parking_parkingclaim` ADD CONSTRAINT `parking_parkingclaim_player_id_a36691e6_fk_parking_player_id` FOREIGN KEY (`player_id`) REFERENCES `parking_player` (`id`);
ALTER TABLE `parking_authsession` ADD CONSTRAINT `parking_authsession_player_id_354dc81e_fk_parking_player_id` FOREIGN KEY (`player_id`) REFERENCES `parking_player` (`id`);
ALTER TABLE `parking_playervehicle` ADD CONSTRAINT `parking_playervehicle_player_id_f21508e8_fk_parking_player_id` FOREIGN KEY (`player_id`) REFERENCES `parking_player` (`id`);
ALTER TABLE `parking_playervehicle` ADD CONSTRAINT `parking_playervehicl_model_id_2928ba84_fk_parking_v` FOREIGN KEY (`model_id`) REFERENCES `parking_vehiclemodel` (`id`);
ALTER TABLE `parking_rateversion` ADD CONSTRAINT `parking_rateversion_availability_id_ee48dd0c_fk_parking_p` FOREIGN KEY (`availability_id`) REFERENCES `parking_parkingavailability` (`id`);
ALTER TABLE `parking_rateversion` ADD CONSTRAINT `parking_rateversion_extraction_id_b2db5bde_fk_parking_e` FOREIGN KEY (`extraction_id`) REFERENCES `parking_extractionresult` (`id`);
ALTER TABLE `parking_raterule` ADD CONSTRAINT `parking_raterule_rate_version_id_3adbfa24_fk_parking_r` FOREIGN KEY (`rate_version_id`) REFERENCES `parking_rateversion` (`id`);
ALTER TABLE `parking_reservation` ADD CONSTRAINT `parking_reservation_availability_id_fdc0329e_fk_parking_p` FOREIGN KEY (`availability_id`) REFERENCES `parking_parkingavailability` (`id`);
ALTER TABLE `parking_reservation` ADD CONSTRAINT `parking_reservation_rate_version_id_d6bf6a5d_fk_parking_r` FOREIGN KEY (`rate_version_id`) REFERENCES `parking_rateversion` (`id`);
ALTER TABLE `parking_reservation` ADD CONSTRAINT `parking_reservation_vehicle_id_b5cd77ae_fk_parking_p` FOREIGN KEY (`vehicle_id`) REFERENCES `parking_playervehicle` (`id`);
ALTER TABLE `parking_vacancysnapshot` ADD CONSTRAINT `parking_vacancysnaps_availability_id_6d5d3dae_fk_parking_p` FOREIGN KEY (`availability_id`) REFERENCES `parking_parkingavailability` (`id`);
ALTER TABLE `parking_cointransaction` ADD CONSTRAINT `parking_cointransaction_player_id_f515f135_fk_parking_player_id` FOREIGN KEY (`player_id`) REFERENCES `parking_player` (`id`);
CREATE INDEX `parking_cointransaction_correlation_id_874aa036` ON `parking_cointransaction` (`correlation_id`);
CREATE INDEX `coin_player_time` ON `parking_cointransaction` (`player_id`, `created_at` DESC);
ALTER TABLE `parking_chargeline` ADD CONSTRAINT `parking_chargeline_charge_id_44967467_fk_parking_p` FOREIGN KEY (`charge_id`) REFERENCES `parking_parkingcharge` (`id`);
ALTER TABLE `parking_chargeline` ADD CONSTRAINT `parking_chargeline_rate_rule_id_e0498ec0_fk_parking_raterule_id` FOREIGN KEY (`rate_rule_id`) REFERENCES `parking_raterule` (`id`);

--
-- Alter field key on idempotencyrecord
--
ALTER TABLE `parking_idempotencyrecord` MODIFY `key` varchar(100) NOT NULL COLLATE `utf8mb4_0900_bin`;
--
-- Alter field scope on idempotencyrecord
--
ALTER TABLE `parking_idempotencyrecord` MODIFY `scope` varchar(100) NOT NULL COLLATE `utf8mb4_0900_bin`;
--
-- Alter field active_nickname_key on player
--
ALTER TABLE `parking_player` MODIFY `active_nickname_key` varchar(120) NULL COLLATE `utf8mb4_0900_bin`;

-- Migration 0003 is a Python data migration for English source addresses and vehicle labels.
-- Run manage.py migrate to apply it; it does not alter the table schema.
