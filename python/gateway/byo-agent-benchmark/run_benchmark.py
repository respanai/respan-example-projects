"""Run your agent and a comparison model on a benchmark, then print the leaderboard.

POST /api/benchmarks/{id}/runs/ queues one run per model on the benchmark's
frozen rows, workflow and evaluators. GET /api/benchmarks/{id}/leaderboard/
ranks every model that has run on it.
"""

import os
import re
import sys
import time

import requests
from dotenv import load_dotenv

load_dotenv(override=True)

BASE_URL = os.getenv("RESPAN_BASE_URL", "https://api.respan.ai").rstrip("/")
HEADERS = {"Authorization": f"Bearer {os.environ['RESPAN_API_KEY']}"}
BENCHMARK_ID = os.environ["BENCHMARK_ID"]
PROVIDER_ID = re.sub(r"[^a-z0-9]+", "-", os.getenv("PROVIDER_NAME", "My Agent").lower()).strip("-")
AGENT = f"{PROVIDER_ID}/{os.getenv('AGENT_MODEL', 'my-agent')}"
MODELS = [AGENT, os.getenv("COMPARE_MODEL", "gpt-4o-mini")]

resp = requests.post(
    f"{BASE_URL}/api/benchmarks/{BENCHMARK_ID}/runs/",
    headers=HEADERS,
    json={"model_names": MODELS},
    timeout=60,
)
if not resp.ok:
    sys.exit(f"Run request -> {resp.status_code}: {resp.text}")
for run in resp.json()["runs"]:
    print(f"Queued {run['model']}: run {run['run_id']}")

print("Waiting for the leaderboard (Ctrl-C to stop; runs keep going)...")
while True:
    board = requests.get(
        f"{BASE_URL}/api/benchmarks/{BENCHMARK_ID}/leaderboard/", headers=HEADERS, timeout=30
    ).json()
    rows = {row["model"]: row for row in board["models"]}
    if all(model in rows for model in MODELS):
        break
    time.sleep(15)

print(f"\n{'rank':<5} {'model':<40} {'score':>7} {'cost/task':>10} {'latency/task':>13}")
for row in board["models"]:
    cost = "unknown" if row["cost_per_task"] is None else f"${row['cost_per_task']:.5f}"
    latency = "-" if row["latency_per_task"] is None else f"{row['latency_per_task']:.2f}s"
    score = "-" if row["score"] is None else f"{row['score']:.3f}"
    print(f"{row['rank'] or '-':<5} {row['model']:<40} {score:>7} {cost:>10} {latency:>13}")
