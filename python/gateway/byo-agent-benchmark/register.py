"""Register your agent server in Respan as a custom provider with one model.

Same result as API keys > BYOK > New custom provider in the dashboard:
  1. POST /api/providers/ creates the provider, pointing at AGENT_BASE_URL.
  2. POST /api/integrations/ saves AGENT_ENDPOINT_KEY as its API key.
  3. POST /api/models/ adds AGENT_MODEL to it.

Prints the name to call, <provider_id>/<model>. Safe to re-run.
"""

import os
import re

import requests
from dotenv import load_dotenv

load_dotenv(override=True)

BASE_URL = os.getenv("RESPAN_BASE_URL", "https://api.respan.ai").rstrip("/")
HEADERS = {"Authorization": f"Bearer {os.environ['RESPAN_API_KEY']}"}
PROVIDER_NAME = os.getenv("PROVIDER_NAME", "My Agent")
PROVIDER_ID = re.sub(r"[^a-z0-9]+", "-", PROVIDER_NAME.lower()).strip("-")
AGENT_MODEL = os.getenv("AGENT_MODEL", "my-agent")


def post(path: str, body: dict) -> dict:
    resp = requests.post(f"{BASE_URL}{path}", headers=HEADERS, json=body, timeout=30)
    if not resp.ok:
        raise SystemExit(f"POST {path} -> {resp.status_code}: {resp.text}")
    return resp.json()


existing = requests.get(f"{BASE_URL}/api/providers/{PROVIDER_ID}/", headers=HEADERS, timeout=30)
if existing.status_code == 404:
    post(
        "/api/providers/",
        {
            "provider_id": PROVIDER_ID,
            "provider_name": PROVIDER_NAME,
            "default_formats": {"openai-chat": os.environ["AGENT_BASE_URL"]},
        },
    )
    post(
        "/api/integrations/",
        {
            "provider": PROVIDER_ID,
            "title": f"{PROVIDER_NAME} key",
            "credentials": {"api_key": os.environ["AGENT_ENDPOINT_KEY"]},
        },
    )
    print(f"Created custom provider {PROVIDER_ID}")
else:
    existing.raise_for_status()
    print(f"Custom provider {PROVIDER_ID} already exists")

# Creates the model, or updates it if it exists. With no price, its cost on a
# benchmark shows as unknown. Add input_cost / output_cost (USD per 1M tokens)
# and return real token counts from the server to compare cost.
post(
    "/api/models/",
    {"model_name": AGENT_MODEL, "provider_id": PROVIDER_ID, "output_modalities": ["text"]},
)
print(f"Model ready. Name to call: {PROVIDER_ID}/{AGENT_MODEL}")
