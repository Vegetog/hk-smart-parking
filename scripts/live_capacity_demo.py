"""Explicit live-source capacity check; creates and retires simulated test players.

No external count or clock is modified. All changes use the public HTTP API.
"""
import argparse
import http.cookiejar
import json
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from threading import Barrier

parser = argparse.ArgumentParser()
parser.add_argument('--run', action='store_true')
parser.add_argument('--base', default='http://127.0.0.1:8080/api')
parser.add_argument('--park', default='tdcp10')
args = parser.parse_args()
if not args.run:
    parser.error('Use --run to create temporary simulated players and parking through the HTTP API.')

class Client:
    def __init__(self):
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.csrf = self.get('/bootstrap')['csrfToken']
        self.player_id = None

    def get(self, path):
        with self.opener.open(args.base + path, timeout=140) as response:
            return json.load(response)

    def post(self, path, body):
        headers = {'Content-Type': 'application/json', 'X-CSRFToken': self.csrf, 'Idempotency-Key': str(uuid.uuid4())}
        req = urllib.request.Request(args.base + path, data=json.dumps(body).encode(), headers=headers)
        for attempt in range(2):
            try:
                with self.opener.open(req, timeout=140) as response:
                    return response.status, json.load(response)
            except urllib.error.HTTPError as exc:
                return exc.code, json.load(exc)
            except (urllib.error.URLError, TimeoutError):
                if attempt: raise

clients = []
sessions = []
result = {'started_at': datetime.now(timezone.utc).isoformat(), 'park_id': args.park,
          'method': 'Real source A vacancy; normal HTTP registration/purchase/parking; no source or time edits.',
          'passed': False, 'cleanup_errors': []}
try:
    for i in range(4):
        client = Client()
        status, body = client.post('/players', {'nickname': f'capacity_test_{int(time.time())}_{i}'})
        assert status == 201, (status, body)
        client.player_id = body['player']['id']
        clients.append(client)
    model = next(m for m in clients[0].get('/vehicle-models')['results'] if m['type_code'] == 'P')
    pool = []
    for client in clients:
        vehicles = []
        for _ in range(8):
            status, body = client.post('/vehicles', {'model_id': model['id']})
            assert status == 201, (status, body)
            vehicles.append((client, body['vehicle_id']))
        pool.append(vehicles)
    racers = [pool[0].pop(), pool[1].pop()]
    remaining = [item for group in pool for item in group]
    def snapshot():
        return next(a for a in clients[0].get(f'/parking-lots/{args.park}')['availability'] if a['type_code'] == 'P')
    result['initial'] = snapshot()
    while True:
        state = snapshot()
        assert state['can_operate'], state
        if state['occupancy']['effective'] == 1:
            break
        assert remaining, 'Live capacity exceeds the bounded simulated vehicle pool.'
        client, vehicle = remaining.pop()
        status, body = client.post('/parking-sessions', {'vehicle_id': vehicle, 'availability_id': state['id']})
        assert status == 201, (status, body)
        sessions.append((client, body['session_id']))
    result['before_race'] = state
    result['filled_by_normal_parking'] = len(sessions)
    barrier = Barrier(2)
    def start(item):
        client, vehicle = item
        barrier.wait()
        status, body = client.post('/parking-sessions', {'vehicle_id': vehicle, 'availability_id': state['id']})
        return client, status, body
    with ThreadPoolExecutor(max_workers=2) as executor:
        attempts = list(executor.map(start, racers))
    result['race_responses'] = [{'status': status, 'body': body} for _, status, body in attempts]
    for client, status, body in attempts:
        if status == 201: sessions.append((client, body['session_id']))
    result['after_race'] = snapshot()
    assert sorted(status for _, status, _ in attempts) == [201, 409], 'Source changed or race invariant failed; inspect snapshots.'
    result['passed'] = True
finally:
    for client, sid in sessions:
        status, body = client.post(f'/parking-sessions/{sid}/end', {})
        if status != 200: result['cleanup_errors'].append({'session_id': sid, 'status': status, 'body': body})
    for client in clients:
        status, body = client.post('/end-game', {'confirm': True})
        if status != 200: result['cleanup_errors'].append({'player_id': client.player_id, 'status': status, 'body': body})
    result['retired_player_ids'] = [c.player_id for c in clients]
    result['finished_at'] = datetime.now(timezone.utc).isoformat()
    result['passed'] = result['passed'] and not result['cleanup_errors']
    Path('docs/evidence/live-capacity-race.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps({k:result[k] for k in ['passed','cleanup_errors','finished_at']}, ensure_ascii=False))
