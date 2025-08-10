import os
import redis
from temporalio import activity

REDIS_URL = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
r = redis.from_url(REDIS_URL, decode_responses=True)

@activity.defn(name="push_sentiment")
def push_sentiment(item: dict) -> None:
    # item = {"symbol": "TSLA", "score": 0.42}
    symbol = item["symbol"]
    score = float(item["score"])
    key = f"sent:{symbol}"
    r.lpush(key, score)
    r.ltrim(key, 0, 2)  # keep last 3

@activity.defn(name="get_recent_sentiments")
def get_recent_sentiments(symbols: list[str]) -> dict[str, list[float]]:
    out: dict[str, list[float]] = {}
    for s in symbols:
        vals = r.lrange(f"sent:{s}", 0, 2)
        out[s] = [float(v) for v in vals]
    return out
