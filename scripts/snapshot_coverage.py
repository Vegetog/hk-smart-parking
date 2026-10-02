"""Read-only current government/source audit coverage, excluding player data and credentials."""
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django

django.setup()
from django.utils import timezone
from parking.extraction import input_hash, model_name, SCHEMA_VERSION
from parking.models import ExtractionResult, ParkingAvailability, ParkingLot, SyncRun, VehicleModel
from parking.services import occupancy
from parking.sync import fetch_json, BASIC_URL

rows = fetch_json(os.getenv('BASIC_INFO_URL', BASIC_URL))['car_park']
latest = {}
for result in ExtractionResult.objects.filter(model_version=model_name(), schema_version=SCHEMA_VERSION).order_by('-pk'):
    latest.setdefault((result.source_id, result.remark_hash), result)
statuses = Counter()
errors = []
for row in rows:
    result = latest.get((row['park_id'], input_hash(row)))
    status = result.status if result else 'NOT_ATTEMPTED'
    statuses[status] += 1
    if status == 'ERROR':
        errors.append({'park_id': row['park_id'], 'error': result.error})
now = timezone.now()
category = {}
for code in 'PMLHCTB':
    items = list(ParkingAvailability.objects.filter(type_id=code, is_playable=True, park__operational_status='ACTIVE'))
    states = [occupancy(a, now) for a in items]
    category[code] = {
        'purchasable_vehicle_models': VehicleModel.objects.filter(type_id=code, is_active=True).count(),
        'published_availability': len(items),
        'fresh_exact_positive_capacity': sum(s['fresh'] and s['exact'] and s['effective'] > 0 for s in states),
        'note': 'Capacity evidence only; actual writes also verify opening, vehicle, owner and balance.'
    }
run = SyncRun.objects.filter(kind='BASIC', finished_at__isnull=False, success=True).order_by('-pk').first()
output = {
    'captured_at': now.isoformat(), 'source_url': BASIC_URL,
    'source_park_count': len(rows), 'unique_extraction_inputs': len({input_hash(r) for r in rows}),
    'current_input_extraction_status': dict(statuses),
    'published_active_parks': ParkingLot.objects.filter(operational_status='ACTIVE').count(),
    'categories': category, 'errors': errors,
    'last_successful_basic_run': {'id': run.pk, 'success': run.success, 'finished_at': str(run.finished_at)} if run else None,
    'scope': 'Live source snapshot; counts change with source updates. ERROR is not NO_SUPPORTED_RATE.'
}
path = ROOT / 'docs/evidence/source-coverage.json'
path.write_text(json.dumps(output, ensure_ascii=False, indent=2))
print(json.dumps(output, ensure_ascii=False, indent=2))
