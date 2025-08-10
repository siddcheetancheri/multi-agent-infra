import time, httpx
from temporalio import activity

def _normalize_url(url_field):
    if isinstance(url_field, str):
        return url_field
    if isinstance(url_field, dict) and "url" in url_field and isinstance(url_field["url"], str):
        return url_field["url"]
    raise TypeError(f"Invalid url field: expected str or {'{url: ...}'}, got {type(url_field).__name__}")

@activity.defn(name="check_agent")
def check_agent(params: dict) -> None:
    """
    params: {"url": <str or {"url": str}>, "timeout_seconds": int=20, "interval_seconds": float=0.5}
    """
    base = _normalize_url(params.get("url")).rstrip("/")
    url = base + "/health"
    timeout_seconds = int(params.get("timeout_seconds", 20))
    interval_seconds = float(params.get("interval_seconds", 0.5))

    deadline = time.time() + timeout_seconds
    tries = 0
    while time.time() < deadline:
        tries += 1
        try:
            r = httpx.get(url, timeout=2)
            if r.status_code == 200 and r.json().get("ok"):
                return
        except Exception:
            pass
        time.sleep(min(interval_seconds * (1.5 ** (tries - 1)), 2.0))
    raise RuntimeError(f"Agent not healthy at {base}")