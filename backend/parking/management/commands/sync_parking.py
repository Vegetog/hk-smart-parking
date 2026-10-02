import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import close_old_connections, connection
from django.utils import timezone

from parking.models import ParkingLot, SyncRun
from parking.services import cleanup_park
from parking.sync import BASIC_URL, ensure_types, fetch_json, import_park, sync_vacancy


class Command(BaseCommand):
    help = "Import real source data, validate Gemini output, and synchronize vacancy."

    def add_arguments(self, parser):
        parser.add_argument("--basic-file")
        parser.add_argument("--vacancy-file")
        parser.add_argument("--limit", type=int)
        parser.add_argument("--park-id", action="append")
        parser.add_argument("--vacancy-only", action="store_true")
        parser.add_argument("--skip-vacancy", action="store_true")
        parser.add_argument("--workers", type=int, default=1)

    def handle(self, *args, **options):
        ensure_types()
        run = SyncRun.objects.create(kind="VACANCY" if options["vacancy_only"] else "BASIC")
        try:
            stats = []
            if not options["vacancy_only"]:
                payload = (
                    json.loads(Path(options["basic_file"]).read_text(encoding="utf-8-sig"))
                    if options["basic_file"]
                    else fetch_json(os.getenv("BASIC_INFO_URL", BASIC_URL))
                )
                rows = payload.get("car_park")
                if not isinstance(rows, list) or not rows:
                    raise ValueError("Incomplete basic-info response")
                all_ids = {str(r["park_id"]) for r in rows}
                if options["park_id"]:
                    rows = [r for r in rows if r["park_id"] in options["park_id"]]
                if options["limit"]:
                    rows = rows[: options["limit"]]
                ParkingLot.objects.filter(pk__in=all_ids).update(
                    missing_sync_count=0, last_seen_at=timezone.now()
                )

                def process(row):
                    close_old_connections()
                    try:
                        return import_park(row)
                    finally:
                        connection.close()

                executor = ThreadPoolExecutor(max_workers=max(1, min(4, options["workers"])))
                try:
                    for result in executor.map(process, rows):
                        stats.append(result)
                        self.stdout.write(json.dumps(result, ensure_ascii=False))
                        self.stdout.flush()
                finally:
                    executor.shutdown(wait=True, cancel_futures=True)
                # Only an unrestricted complete download can advance disappearance counters.
                if not options["limit"] and not options["park_id"]:
                    for park in ParkingLot.objects.exclude(pk__in=all_ids):
                        park.missing_sync_count += 1
                        park.save(update_fields=["missing_sync_count"])
                        if park.missing_sync_count >= 2:
                            cleanup_park(park.pk, "SOURCE_REMOVED")
            vacancy = (
                json.loads(Path(options["vacancy_file"]).read_text(encoding="utf-8-sig"))
                if options["vacancy_file"]
                else None
            )
            result = {"skipped": True} if options["skip_vacancy"] else sync_vacancy(vacancy)
            run.success, run.stats = True, {"basic": stats, "vacancy": result}
            self.stdout.write(json.dumps(result))
        except Exception as exc:
            run.error = type(exc).__name__
            raise
        finally:
            run.finished_at = timezone.now()
            run.save()
