# Your own agent on a Respan benchmark

Put your own agent on a [benchmark](https://www.respan.ai/docs/ai-gateway/models/overview#your-own-agent) next to the models you compare it with. Respan calls your agent the way it calls any model: you wrap it in a small server that answers the OpenAI Chat Completions format, register that server as a custom provider, and run the benchmark with its model name.

```
benchmark run ──> Respan gateway ──> POST https://<your-host>/v1/chat/completions ──> your agent
```

## Files

| File | What it does |
|------|--------------|
| `agent_server.py` | FastAPI app exposing your agent as `POST /v1/chat/completions`. Replace `run_my_agent` with a call to your agent. |
| `register.py` | Registers the server as a custom provider with one model, and prints the name to call. |
| `run_benchmark.py` | Runs your agent and a comparison model on a benchmark, then prints the leaderboard. |
| `pyproject.toml` | Lets Vercel deploy the server (see [Quick deploy](#quick-deploy)). |
| `deploy_azure.sh` | Deploys the server to Azure App Service's free plan. |

## Setup

```bash
cd python/gateway/byo-agent-benchmark
cp .env.example .env          # then fill it in (see below)
pip install -r requirements.txt
```

## Environment variables

| Variable | Description | Required |
|----------|-------------|----------|
| `RESPAN_API_KEY` | Your Respan API key | Yes |
| `RESPAN_BASE_URL` | Respan API URL (default: `https://api.respan.ai`) | No |
| `AGENT_ENDPOINT_KEY` | Any secret string. Respan sends it as `Authorization: Bearer <key>`; the server refuses other callers. | Yes |
| `AGENT_BASE_URL` | Public HTTPS URL of the deployed server, ending in `/v1`, such as `https://my-agent.example.com/v1` | Yes, for `register.py` |
| `PROVIDER_NAME` | Custom provider name (default: `My Agent`, provider ID `my-agent`) | No |
| `AGENT_MODEL` | Model name for your agent (default: `my-agent`) | No |
| `BENCHMARK_ID` | ID of a benchmark you own | Yes, for `run_benchmark.py` |
| `COMPARE_MODEL` | Model to rank your agent against (default: `gpt-4o-mini`) | No |

## 1. Run the agent server

```bash
uvicorn agent_server:app --port 8000
```

Check it answers:

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Authorization: Bearer $AGENT_ENDPOINT_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model": "my-agent", "messages": [{"role": "user", "content": "What is 2 + 3?"}]}'
```

```json
{"id":"chatcmpl-...","object":"chat.completion","created":1796695106,"model":"my-agent","choices":[{"index":0,"message":{"role":"assistant","content":"You said: What is 2 + 3?"},"finish_reason":"stop"}],"usage":{"prompt_tokens":0,"completion_tokens":0,"total_tokens":0}}
```

A wrong key gets `401`. The stand-in agent repeats the question; put your agent in `run_my_agent`.

Respan only reaches public URLs, so deploy the server and set `AGENT_BASE_URL` to `https://<your-host>/v1`.

### Quick deploy

**Vercel (one click).** The button copies this folder to your GitHub and deploys it; enter any secret string for `AGENT_ENDPOINT_KEY` when asked. `pyproject.toml` tells Vercel to serve the app in `agent_server.py`.

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2Frespanai%2Frespan-example-projects%2Ftree%2Fmain%2Fpython%2Fgateway%2Fbyo-agent-benchmark&project-name=my-agent-server&env=AGENT_ENDPOINT_KEY&envDescription=Any%20secret%20string.%20Respan%20sends%20it%20as%20the%20Bearer%20token.)

From a terminal instead: `npx vercel deploy --prod --env AGENT_ENDPOINT_KEY=<your-key>` in this folder. Your `AGENT_BASE_URL` is `https://<project>.vercel.app/v1`.

**Azure App Service (free plan).** With the `az` CLI logged in and `AGENT_ENDPOINT_KEY` in `.env`:

```bash
./deploy_azure.sh my-agent-server     # app name must be globally unique
# prints AGENT_BASE_URL=https://my-agent-server.azurewebsites.net/v1
```

The free plan sleeps when idle, so the first call after a pause takes a few seconds. Remove it with `az group delete -n my-agent-server-rg`.

Any other host that runs Python over HTTPS works too (Render, Fly.io, Cloud Run, a VM): run `uvicorn agent_server:app --host 0.0.0.0 --port $PORT`.

## 2. Register it as a custom model

```bash
python register.py
```

```
Created custom provider my-agent
Model ready. Name to call: my-agent/my-agent
```

This does the same as **API keys** › **BYOK** › **New custom provider** in the dashboard, with **Endpoints** set to `AGENT_BASE_URL`, **API key** set to `AGENT_ENDPOINT_KEY`, and one model, `AGENT_MODEL`. You can now send `my-agent/my-agent` as `model` anywhere you pick a model.

## 3. Run a benchmark against it

You need a benchmark you own. To make one, save an experiment as a benchmark (`POST /api/v2/experiments/{experiment_id}/benchmark/`); it is runnable once its `snapshot_status` is `ready`. List yours with `GET /api/benchmarks/list/` and set `BENCHMARK_ID`.

```bash
python run_benchmark.py
```

Illustrative output (your scores, costs and latencies will differ):

```
Queued my-agent/my-agent: run ...
Queued gpt-4o-mini: run ...
Waiting for the leaderboard (Ctrl-C to stop; runs keep going)...

rank  model                                      score  cost/task  latency/task
1     gpt-4o-mini                                0.850   $0.00012         1.10s
2     my-agent/my-agent                          0.100    unknown         0.05s
```

The benchmark runs each model on its frozen rows, workflow and evaluators, and ranks them on its leaderboard.

## Cost shows as unknown

A custom model with no price has an unknown cost, so the leaderboard shows its cost per task as unknown, not $0. To compare cost:

1. Price the model: add `input_cost` and `output_cost` (USD per 1M tokens) to the `POST /api/models/` body in `register.py`, and re-run it.
2. Return real token counts in `usage` from `agent_server.py`.
