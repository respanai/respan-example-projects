#!/usr/bin/env bash
# Deploy agent_server.py to Azure App Service (free F1 plan) and print AGENT_BASE_URL.
# Needs: az CLI, logged in (az login). Reads AGENT_ENDPOINT_KEY from .env.
# Usage: ./deploy_azure.sh <globally-unique-app-name> [resource-group] [region]
set -euo pipefail
cd "$(dirname "$0")"
if [ -f .env ]; then set -a; source .env; set +a; fi
: "${AGENT_ENDPOINT_KEY:?set AGENT_ENDPOINT_KEY in .env}"

APP="${1:?usage: ./deploy_azure.sh <app-name> [resource-group] [region]}"
RG="${2:-$APP-rg}"
REGION="${3:-eastus2}"

SRC="$(mktemp -d)"
cp agent_server.py requirements.txt "$SRC/"  # upload only the server, never .env
az group create -n "$RG" -l "$REGION" -o none
(cd "$SRC" && az webapp up -n "$APP" -g "$RG" -l "$REGION" --runtime "PYTHON:3.12" --sku F1 -o none)
az webapp config appsettings set -g "$RG" -n "$APP" --settings AGENT_ENDPOINT_KEY="$AGENT_ENDPOINT_KEY" -o none
az webapp config set -g "$RG" -n "$APP" \
  --startup-file "python -m uvicorn agent_server:app --host 0.0.0.0 --port 8000" -o none
az webapp update -g "$RG" -n "$APP" --https-only true -o none
echo "AGENT_BASE_URL=https://$(az webapp show -g "$RG" -n "$APP" --query defaultHostName -o tsv)/v1"
echo "Delete it later with: az group delete -n $RG"
