from django.db import models
from django.db.models import Case, F, Q, Value, When


class ResourceLock(models.Model):
    key = models.CharField(max_length=160, primary_key=True)


class Player(models.Model):
    nickname = models.CharField(max_length=40)
    active_nickname_key = models.CharField(
        max_length=120, unique=True, null=True, db_collation="utf8mb4_0900_bin"
    )
    coin_balance = models.BigIntegerField(default=0)  # 1 coin = 100 minor units
    status = models.CharField(max_length=12, default="ACTIVE")
    created_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(null=True)


class AuthSession(models.Model):
    player = models.ForeignKey(Player, on_delete=models.PROTECT)
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)


class CoinTransaction(models.Model):
    player = models.ForeignKey(Player, on_delete=models.PROTECT, related_name="transactions")
    type = models.CharField(max_length=30)
    amount = models.BigIntegerField()
    balance_after = models.BigIntegerField()
    correlation_id = models.CharField(max_length=80, db_index=True)
    reference = models.CharField(max_length=150)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["player", "-created_at"], name="coin_player_time")]
        constraints = [
            models.UniqueConstraint(fields=["player", "type", "reference"], name="coin_event_once")
        ]


class RawImport(models.Model):
    source_url = models.URLField(max_length=1000)
    source_id = models.CharField(max_length=80, db_index=True)
    kind = models.CharField(max_length=30)
    payload = models.JSONField()
    sha256 = models.CharField(max_length=64)
    received_at = models.DateTimeField(auto_now_add=True)


class ParkingLot(models.Model):
    park_id = models.CharField(max_length=40, primary_key=True)
    name_en = models.CharField(max_length=300)
    name_tc = models.CharField(max_length=300, blank=True)
    name_sc = models.CharField(max_length=300, blank=True)
    address = models.TextField(blank=True)
    district = models.CharField(max_length=100, blank=True, db_index=True)
    latitude = models.FloatField()
    longitude = models.FloatField()
    opening_status = models.CharField(max_length=20, blank=True)
    operational_status = models.CharField(max_length=20, default="ACTIVE", db_index=True)
    raw_height = models.DecimalField(max_digits=6, decimal_places=3, null=True)
    raw_remark = models.JSONField(default=dict)
    remark_hash = models.CharField(max_length=64)
    source_url = models.URLField(max_length=1000)
    source_updated_at = models.DateTimeField(null=True)
    unavailable_reason = models.CharField(max_length=150, blank=True)
    unavailable_at = models.DateTimeField(null=True)
    missing_sync_count = models.PositiveIntegerField(default=0)
    last_seen_at = models.DateTimeField(null=True)


class ExtractionResult(models.Model):
    park = models.ForeignKey(ParkingLot, on_delete=models.PROTECT, null=True)
    source_id = models.CharField(max_length=80)
    raw_import = models.ForeignKey(RawImport, on_delete=models.PROTECT, null=True)
    remark_hash = models.CharField(max_length=64)
    model_version = models.CharField(max_length=80)
    schema_version = models.CharField(max_length=30)
    status = models.CharField(max_length=30)
    evidence_json = models.JSONField(default=dict)
    error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["source_id", "remark_hash", "model_version", "schema_version"],
                name="extraction_version",
            )
        ]


class ParkingClaim(models.Model):
    player = models.ForeignKey(Player, on_delete=models.PROTECT, related_name="claims")
    park = models.ForeignKey(ParkingLot, on_delete=models.PROTECT, related_name="claims")
    active_park_id = models.GeneratedField(
        expression=Case(When(released_at__isnull=True, then=F("park_id")), default=Value(None)),
        output_field=models.CharField(max_length=40),
        max_length=40,
        db_persist=True,
        unique=True,
        null=True,
    )
    claim_type = models.CharField(max_length=10)
    cost = models.BigIntegerField(default=0)
    claimed_at = models.DateTimeField(auto_now_add=True)
    released_at = models.DateTimeField(null=True)
    release_reason = models.CharField(max_length=40, blank=True)


class VehicleType(models.Model):
    type_code = models.CharField(max_length=1, primary_key=True)
    type_name = models.CharField(max_length=60)


class VehicleModel(models.Model):
    type = models.ForeignKey(VehicleType, on_delete=models.PROTECT)
    brand = models.CharField(max_length=80)
    model_name = models.CharField(max_length=150)
    variant = models.CharField(max_length=200)
    height_mm = models.PositiveIntegerField()
    purchase_price = models.PositiveBigIntegerField()
    recycle_value = models.PositiveBigIntegerField()
    spec_source_url = models.URLField(max_length=1000)
    evidence_quote = models.TextField()
    extracted_at = models.DateTimeField()
    provenance = models.JSONField(default=dict)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=Q(height_mm__gt=0), name="vehicle_height_positive")]


class PlayerVehicle(models.Model):
    player = models.ForeignKey(Player, on_delete=models.PROTECT, related_name="vehicles")
    model = models.ForeignKey(VehicleModel, on_delete=models.PROTECT)
    status = models.CharField(max_length=16, default="ACTIVE")
    purchased_price = models.PositiveBigIntegerField()
    purchased_at = models.DateTimeField(auto_now_add=True)
    recycled_at = models.DateTimeField(null=True)


class ParkingAvailability(models.Model):
    park = models.ForeignKey(ParkingLot, on_delete=models.PROTECT, related_name="availability")
    type = models.ForeignKey(VehicleType, on_delete=models.PROTECT)
    service_category = models.CharField(max_length=20, default="HOURLY")
    current_external_vacancy = models.IntegerField(default=-1)
    vacancy_type = models.CharField(max_length=12, default="UNKNOWN")
    operator_lastupdate = models.DateTimeField(null=True)
    received_at = models.DateTimeField(null=True)
    effective_height_mm = models.PositiveIntegerField(null=True)
    height_basis = models.CharField(max_length=30, default="UNKNOWN")
    is_playable = models.BooleanField(default=False)
    opening_rules = models.JSONField(default=list)
    last_manual_refresh_at = models.DateTimeField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["park", "type", "service_category"], name="availability_unique")
        ]


class VacancySnapshot(models.Model):
    availability = models.ForeignKey(ParkingAvailability, on_delete=models.PROTECT, related_name="snapshots")
    vacancy_type = models.CharField(max_length=12)
    external_vacancy = models.IntegerField()
    operator_lastupdate = models.DateTimeField(null=True)
    received_at = models.DateTimeField()
    raw_payload_hash = models.CharField(max_length=64)

    class Meta:
        indexes = [models.Index(fields=["availability", "-received_at"], name="vacancy_latest")]


class RateVersion(models.Model):
    availability = models.ForeignKey(ParkingAvailability, on_delete=models.PROTECT, related_name="rates")
    extraction = models.ForeignKey(ExtractionResult, on_delete=models.PROTECT)
    version = models.PositiveIntegerField()
    effective_from = models.DateTimeField()
    enabled = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["availability", "version"], name="rate_version_unique")
        ]


class RateRule(models.Model):
    rate_version = models.ForeignKey(RateVersion, on_delete=models.PROTECT, related_name="rules")
    weekdays = models.JSONField()  # Monday=0, Sunday=6
    start_minute = models.PositiveSmallIntegerField()
    end_minute = models.PositiveSmallIntegerField()
    hourly_hkd = models.DecimalField(max_digits=10, decimal_places=2)
    evidence_quote = models.TextField()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(start_minute__lt=F("end_minute")), name="rate_valid_interval"),
            models.CheckConstraint(condition=Q(end_minute__lte=1440), name="rate_valid_day"),
            models.CheckConstraint(condition=Q(hourly_hkd__gte=0), name="rate_nonnegative"),
        ]


class Reservation(models.Model):
    vehicle = models.ForeignKey(PlayerVehicle, on_delete=models.PROTECT, related_name="reservations")
    availability = models.ForeignKey(
        ParkingAvailability, on_delete=models.PROTECT, related_name="reservations"
    )
    rate_version = models.ForeignKey(RateVersion, on_delete=models.PROTECT)
    start_at = models.DateTimeField()
    end_at = models.DateTimeField()
    status = models.CharField(max_length=40, default="SCHEDULED")
    failure_reason = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=Q(start_at__lt=F("end_at")), name="reservation_valid_interval")
        ]
        indexes = [
            models.Index(fields=["availability", "status", "start_at", "end_at"], name="reservation_overlap")
        ]


class ParkingSession(models.Model):
    vehicle = models.ForeignKey(PlayerVehicle, on_delete=models.PROTECT, related_name="parking_sessions")
    availability = models.ForeignKey(
        ParkingAvailability, on_delete=models.PROTECT, related_name="parking_sessions"
    )
    rate_version = models.ForeignKey(RateVersion, on_delete=models.PROTECT)
    reservation = models.OneToOneField(
        Reservation, on_delete=models.PROTECT, null=True, related_name="parking_session"
    )
    owner_at_start = models.ForeignKey(
        Player, on_delete=models.PROTECT, null=True, related_name="owned_sessions"
    )
    active_vehicle_id = models.GeneratedField(
        expression=Case(When(status="ACTIVE", then=F("vehicle_id")), default=Value(None)),
        output_field=models.BigIntegerField(),
        db_persist=True,
        unique=True,
        null=True,
    )
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True)
    status = models.CharField(max_length=16, default="ACTIVE")
    end_reason = models.CharField(max_length=40, blank=True)

    class Meta:
        indexes = [models.Index(fields=["availability", "status"], name="session_occupancy")]


class ParkingCharge(models.Model):
    session = models.OneToOneField(ParkingSession, on_delete=models.PROTECT, related_name="charge")
    actual_duration_seconds = models.PositiveBigIntegerField()
    grace_threshold_seconds = models.PositiveIntegerField(default=600)
    grace_exempted = models.BooleanField()
    billed_hours = models.PositiveIntegerField()
    total_fee_coins = models.BigIntegerField()
    status = models.CharField(max_length=15, default="SETTLED")
    settled_at = models.DateTimeField()
    rule_version = models.CharField(max_length=30, default="hourly-v1")


class ChargeLine(models.Model):
    charge = models.ForeignKey(ParkingCharge, on_delete=models.PROTECT, related_name="lines")
    rate_rule = models.ForeignKey(RateRule, on_delete=models.PROTECT)
    hour_index = models.PositiveIntegerField()
    block_start_at = models.DateTimeField()
    hourly_fee_coins = models.BigIntegerField()
    line_fee_coins = models.BigIntegerField()

    class Meta:
        constraints = [models.UniqueConstraint(fields=["charge", "hour_index"], name="charge_hour_unique")]


class IdempotencyRecord(models.Model):
    scope = models.CharField(max_length=100, db_collation="utf8mb4_0900_bin")
    key = models.CharField(max_length=100, db_collation="utf8mb4_0900_bin")
    request_hash = models.CharField(max_length=64)
    response = models.JSONField(null=True)
    status_code = models.PositiveSmallIntegerField(default=200)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["scope", "key"], name="idempotency_unique")]


class SyncRun(models.Model):
    kind = models.CharField(max_length=30)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)
    success = models.BooleanField(default=False)
    stats = models.JSONField(default=dict)
    error = models.TextField(blank=True)
