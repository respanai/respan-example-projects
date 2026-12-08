"""Your own agent as an OpenAI-compatible model.

Respan calls this server the way it calls any OpenAI-compatible provider:
POST /v1/chat/completions with `Authorization: Bearer <AGENT_ENDPOINT_KEY>`.
Replace run_my_agent with a call to your agent.

Run:  uvicorn agent_server:app --port 8000
"""

import os
import time
import uuid

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException

load_dotenv(override=True)

app = FastAPI()
API_KEY = os.environ["AGENT_ENDPOINT_KEY"]  # the API key you give the custom provider


def run_my_agent(messages: list[dict]) -> str:
    """Call your agent here and return its final answer.

    This stand-in repeats the last message, so the example runs with no other
    service. Swap in your agent: a LangGraph graph, an OpenAI Agents SDK
    Runner, an HTTP call to your own service, and so on.
    """
    return f"You said: {messages[-1]['content']}"


@app.post("/v1/chat/completions")
def chat_completions(body: dict, authorization: str = Header("")):
    if authorization != f"Bearer {API_KEY}":
        raise HTTPException(status_code=401)
    answer = run_my_agent(body["messages"])
    return {
        "id": f"chatcmpl-{uuid.uuid4().hex}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": body["model"],
        "choices": [
            {"index": 0, "message": {"role": "assistant", "content": answer}, "finish_reason": "stop"}
        ],
        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
    }
