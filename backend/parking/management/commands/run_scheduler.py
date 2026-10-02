"""Independent workers prevent slow external requests from delaying reservations."""

import os
import threading
import time

from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.db import close_old_connections, connection
from django.utils import timezone

from parking.models import Reservation
from parking.services import process_reservation
from parking.sync import refresh_for_write, sync_vacancy


def reservation_tick():
    now = timezone.now()
    # End sessions first: adjoining half-open reservations can reuse the released slot.
    for rid in (
        Reservation.objects.filter(status="ACTIVE", end_at__lte=now)
        .order_by("end_at", "pk")
        .values_list("pk", flat=True)
    ):
        process_reservation(rid, now)
    for rid in (
        Reservation.objects.filter(status="SCHEDULED", start_at__lte=now)
        .order_by("start_at", "pk")
        .values_list("pk", flat=True)
    ):
        record = Reservation.objects.get(pk=rid)
        refresh_for_write(record.availability_id)
        process_reservation(rid, timezone.now())


class Command(BaseCommand):
    help = "Run independent reservation/basic/vacancy workers with MySQL advisory leader locks."

    def add_arguments(self, parser):
        parser.add_argument("--once", action="store_true")
        parser.add_argument("--no-sync", action="store_true")
        parser.add_argument("--job", choices=["all", "reservations", "vacancy", "basic"], default="all")

    def handle(self, *args, **options):
        stop = threading.Event()
        jobs = {
            "reservations": (reservation_tick, int(os.getenv("SCHEDULER_POLL_SECONDS", "5"))),
            "vacancy": (sync_vacancy, int(os.getenv("VACANCY_SYNC_SECONDS", "60"))),
            "basic": (
                lambda: call_command("sync_parking", skip_vacancy=True),
                int(os.getenv("BASIC_INFO_SYNC_SECONDS", "3600")),
            ),
        }

        def worker(name, action, period):
            while not stop.is_set():
                close_old_connections()
                started = time.monotonic()
                lock = f"hk_parking_{name}"
                try:
                    with connection.cursor() as cursor:
                        cursor.execute("SELECT GET_LOCK(%s,0)", [lock])
                        acquired = cursor.fetchone()[0] == 1
                    if acquired:
                        try:
                            action()
                        finally:
                            with connection.cursor() as cursor:
                                cursor.execute("SELECT RELEASE_LOCK(%s)", [lock])
                except Exception as exc:
                    self.stderr.write(f"{name} failed: {type(exc).__name__}")
                finally:
                    connection.close()
                if options["once"]:
                    return
                stop.wait(max(1, period - (time.monotonic() - started)))

        threads = []
        for name, (action, period) in jobs.items():
            if options["no_sync"] and name != "reservations":
                continue
            if options["job"] != "all" and options["job"] != name:
                continue
            thread = threading.Thread(target=worker, args=(name, action, period), daemon=True)
            thread.start()
            threads.append(thread)
        try:
            while any(thread.is_alive() for thread in threads):
                for thread in threads:
                    thread.join(timeout=0.2)
        except KeyboardInterrupt:
            stop.set()
