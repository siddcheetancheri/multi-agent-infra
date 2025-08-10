import os
import httpx
from temporalio import activity

AGENT_URL = os.getenv("MARKET_AGENT_URL", "http://localhost:8001")

@activity.defn(name="fetch_prices")
async def fetch_prices(symbols: list[str]) -> dict[str, float]:
    async with httpx.AsyncClient(timeout=10) as client:
        r = await client.post(f"{AGENT_URL}/prices", json={"symbols": symbols})
        r.raise_for_status()
        return r.json()
