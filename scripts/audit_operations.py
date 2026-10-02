"""Read-only operational snapshot; no source refresh, user data or secrets are exported."""
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django

django.setup()
from django.conf import settings
from django.utils import timezone
from parking.models import ExtractionResult, ParkingAvailability, SyncRun

now = timezone.now()
finished = list(SyncRun.objects.filter(finished_at__isnull=False).values('kind', 'success'))
runs = {}
for kind in sorted({r['kind'] for r in finished}):
    subset = [r for r in finished if r['kind'] == kind]
    successful = sum(r['success'] for r in subset)
    runs[kind] = {'finished_runs': len(subset), 'command_successes': successful,
                  'command_failures': len(subset) - successful,
                  'command_success_ratio': successful / len(subset)}
latest = {}
for row in ExtractionResult.objects.order_by('-pk').values('source_id', 'status', 'evidence_json'):
    latest.setdefault(row['source_id'], row)
reasons = Counter()
for row in latest.values():
    for rejected in row['evidence_json'].get('rejected', []):
        reasons.update(rejected.get('reasons', []))
source_age = Counter()
received_age = Counter()
for a in ParkingAvailability.objects.filter(park__operational_status='ACTIVE', is_playable=True):
    for field, threshold, counts in [('operator_lastupdate', settings.STALE_AFTER_SECONDS, source_age),
                                     ('received_at', 60, received_age)]:
        at = getattr(a, field)
        age = (now - at).total_seconds() if at else None
        counts['missing' if age is None else 'future' if age < 0 else 'fresh' if age <= threshold else 'stale'] += 1
# Inspect only this local project's current containers and export counts, never raw logs.
proc = subprocess.run(['docker', 'compose', '-f', 'compose.yaml', '-f', 'compose.app.yaml',
                       'logs', '--since', '30m', '--no-color', 'scheduler', 'api'],
                      cwd=ROOT, capture_output=True, text=True)
logs = proc.stdout + proc.stderr
log_counts = {
    'read_succeeded': proc.returncode == 0,
    'requested_window_minutes': 30,
    'reservation_worker_failures': len(re.findall(r'reservations failed:', logs)),
    'vacancy_worker_failures': len(re.findall(r'vacancy failed:', logs)),
    'basic_worker_failures': len(re.findall(r'basic failed:', logs)),
    'api_transaction_failure_messages': len(re.findall(r'Request failed; mutation transaction rolled back', logs)),
    'limitation': 'Current-container logs only. Recreated containers and earlier incidents are outside this window. Zero messages is not a lifetime reliability claim.',
}
result = {
    'captured_at': now.isoformat(), 'sync_runs': runs,
    'sync_semantics': 'Command completion and per-source extraction outcomes are distinct. Historical runs include initial failures and restricted imports.',
    'latest_stored_extraction_status': dict(Counter(r['status'] for r in latest.values())),
    'latest_stored_rejection_reasons': dict(reasons),
    'source_age_buckets': dict(source_age), 'source_stale_after_seconds': settings.STALE_AFTER_SECONDS,
    'received_age_buckets': dict(received_age), 'preflight_refresh_after_seconds': 60,
    'current_container_logs': log_counts,
    'conflict_evidence': 'live-capacity-race.json: concurrent HTTP 201/409 at one remaining effective space; automatic tests cover additional conflicts and rollback.',
    'scope': 'Read-only stored audit and current-container snapshot. No external fetch or Gemini request. No claim of production monitoring coverage.',
}
(ROOT / 'docs/evidence/operational-audit.json').write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n')
print(json.dumps({k: v for k, v in result.items() if k != 'latest_stored_rejection_reasons'}, indent=2))
