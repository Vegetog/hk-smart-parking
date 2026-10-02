import csv
import hashlib
import io
import json
import urllib.request
from collections import Counter
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from parking.models import RawImport

URL = "https://www.td.gov.hk/datagovhk_td/first-reg-vehicle/resources/en/particulars_of_first_registered_vehicle_mar_2026_eng.csv"


def map_category(row):
    kind, body = row["Vehicle Class"], row["Body Type"].upper()
    if kind == "HGV" and any(token in body for token in ["TRACTOR", "ARTICULATED", "PRIME MOVER"]):
        return "T"
    return {
        "Private Car": "P",
        "Motorcycle": "M",
        "LGV": "L",
        "HGV": "H",
        "Public Bus": "C",
        "Private Bus": "C",
        "Public Light Bus": "B",
        "Private Light Bus": "B",
    }.get(kind)


class Command(BaseCommand):
    help = "Collect government vehicle candidates with conservative explicit class/body mappings."

    def add_arguments(self, parser):
        parser.add_argument("--csv-file")

    def handle(self, *args, **options):
        if options["csv_file"]:
            raw = Path(options["csv_file"]).read_bytes()
        else:
            with urllib.request.urlopen(
                urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=60
            ) as response:
                raw = response.read()
        rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
        if not rows or not {"Vehicle Class", "Vehicle Make", "Vehicle Model", "Body Type"}.issubset(rows[0]):
            raise ValueError("Invalid government vehicle source")
        audit = RawImport.objects.create(
            source_url=URL,
            source_id="first-registration-2026-03",
            kind="VEHICLE_REGISTRATION",
            sha256=hashlib.sha256(raw).hexdigest(),
            payload={"rows": rows},
        )
        counts = Counter()
        rejected = Counter()
        candidates = {}
        for row in rows:
            code = map_category(row)
            if not code:
                rejected[row["Vehicle Class"]] += 1
                continue
            counts[code] += 1
            identity = tuple(
                row[k]
                for k in [
                    "Vehicle Class",
                    "Vehicle Make",
                    "Vehicle Model",
                    "Body Type",
                    "Year Of Manufacture",
                ]
            )
            candidates[identity] = {
                "type_code": code,
                "source_row": row,
                "mapping": "explicit Vehicle Class; HGV tractor body takes precedence as T",
                "raw_import_id": audit.pk,
            }
        output = settings.BASE_DIR / "data/vehicles/government-candidates.json"
        output.write_text(
            json.dumps(
                {
                    "source_url": URL,
                    "source_sha256": audit.sha256,
                    "collected_at": timezone.now().isoformat(),
                    "raw_rows": len(rows),
                    "mapped_counts": dict(counts),
                    "rejected_counts": dict(rejected),
                    "rejection_reason": "Taxi not in the seven classes; MGV is not silently treated as HGV; unknown classes rejected",
                    "candidates": list(candidates.values()),
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        self.stdout.write(
            json.dumps(
                {
                    "rows": len(rows),
                    "unique_candidates": len(candidates),
                    "mapped": dict(counts),
                    "rejected": dict(rejected),
                }
            )
        )
