"""Repeatable synthetic query experiment in a session-local temporary table only."""

import json
import platform
import random
import statistics
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import connection


class Command(BaseCommand):
    help = "Measure wallet-history query with/without compound index; no permanent data changed."

    def add_arguments(self, parser):
        parser.add_argument("--rows", type=int, default=50000)
        parser.add_argument("--output", default="docs/evidence/query-benchmark.json")

    def handle(self, *args, **options):
        rng = random.Random(5003)
        base = datetime(2026, 1, 1)
        query = (
            "SELECT id,amount,created_at FROM bench_coin WHERE player_id=%s ORDER BY created_at DESC LIMIT 50"
        )
        result = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "rows": options["rows"],
            "seed": 5003,
            "players": 1000,
            "query": query,
            "parameter": 42,
            "repetitions": 30,
            "cache": "warm buffer pool; one warmup before each measured series",
            "machine": platform.platform(),
            "python": platform.python_version(),
            "scope": "synthetic temporary table; not an end-to-end application latency measurement",
        }
        with connection.cursor() as cursor:
            cursor.execute("SELECT VERSION(),@@transaction_isolation")
            result["mysql"], result["isolation"] = cursor.fetchone()
            cursor.execute(
                "CREATE TEMPORARY TABLE bench_coin(id BIGINT PRIMARY KEY,player_id BIGINT NOT NULL,amount BIGINT NOT NULL,created_at DATETIME NOT NULL) ENGINE=InnoDB"
            )
            try:
                for start in range(0, options["rows"], 2000):
                    rows = [
                        (
                            i + 1,
                            rng.randrange(1000),
                            rng.randrange(-20000, 20000),
                            base + timedelta(seconds=i * 11),
                        )
                        for i in range(start, min(start + 2000, options["rows"]))
                    ]
                    cursor.executemany("INSERT INTO bench_coin VALUES(%s,%s,%s,%s)", rows)
                for phase in ["before", "after"]:
                    if phase == "after":
                        cursor.execute(
                            "CREATE INDEX bench_player_time ON bench_coin(player_id,created_at DESC)"
                        )
                    cursor.execute("EXPLAIN FORMAT=JSON " + query, [42])
                    plan = json.loads(cursor.fetchone()[0])
                    cursor.execute(query, [42])
                    expected = cursor.fetchall()
                    durations = []
                    for _ in range(30):
                        start = time.perf_counter_ns()
                        cursor.execute(query, [42])
                        actual = cursor.fetchall()
                        durations.append((time.perf_counter_ns() - start) / 1e6)
                        assert actual == expected
                    result[phase] = {
                        "plan": plan,
                        "median_ms": statistics.median(durations),
                        "p95_ms": sorted(durations)[28],
                        "samples_ms": durations,
                        "result_rows": len(expected),
                        "result_ids": [row[0] for row in expected],
                    }
                assert result["before"]["result_ids"] == result["after"]["result_ids"]
                result["same_results"] = True
            finally:
                cursor.execute("DROP TEMPORARY TABLE bench_coin")
        path = Path(options["output"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2))
        self.stdout.write(json.dumps({k: result[k]["median_ms"] for k in ["before", "after"]}))
