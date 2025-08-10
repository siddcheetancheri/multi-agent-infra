import os
import httpx
from temporalio import activity

AGENT_URL = os.getenv("SENTIMENT_AGENT_URL", "http://127.0.0.1:8002")

@activity.defn(name="get_sentiment")
async def get_sentiment(symbols: list[str]) -> dict[str, float]:
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(f"{AGENT_URL}/sentiment", json={"symbols": symbols})
        r.raise_for_status()
        return r.json()