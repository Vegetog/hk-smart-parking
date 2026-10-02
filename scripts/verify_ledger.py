"""Read-only integrity evidence, safe to run against the local simulation database."""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.db import connection
queries = {
    'wallet_mismatches': '''SELECT p.id,p.coin_balance,COALESCE(SUM(t.amount),0) FROM parking_player p LEFT JOIN parking_cointransaction t ON t.player_id=p.id GROUP BY p.id,p.coin_balance HAVING p.coin_balance <> COALESCE(SUM(t.amount),0)''',
    'duplicate_active_vehicle': "SELECT vehicle_id,COUNT(*) FROM parking_parkingsession WHERE status='ACTIVE' GROUP BY vehicle_id HAVING COUNT(*)>1",
    'duplicate_active_claim': 'SELECT park_id,COUNT(*) FROM parking_parkingclaim WHERE released_at IS NULL GROUP BY park_id HAVING COUNT(*)>1',
    'completed_without_charge': "SELECT s.id FROM parking_parkingsession s LEFT JOIN parking_parkingcharge c ON c.session_id=s.id WHERE s.status='COMPLETED' AND c.id IS NULL",
}
result={'checked_at':datetime.now(timezone.utc).isoformat(),'checks':{}}
with connection.cursor() as cursor:
    for name,sql in queries.items():
        cursor.execute(sql)
        result['checks'][name]=cursor.fetchall()
result['passed']=all(not rows for rows in result['checks'].values())
Path('docs/evidence/ledger-integrity.json').write_text(json.dumps(result,indent=2,default=str))
print(json.dumps(result))
raise SystemExit(0 if result['passed'] else 1)
