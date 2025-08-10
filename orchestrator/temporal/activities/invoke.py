import httpx
from temporalio import activity

def _normalize_url(url_field):
    if isinstance(url_field, str):
        return url_field
    if isinstance(url_field, dict) and "url" in url_field and isinstance(url_field["url"], str):
        return url_field["url"]
    raise TypeError(f"Invalid url field: expected str or {'{url: ...}'}, got {type(url_field).__name__}")

@activity.defn(name="invoke_agent")
async def invoke_agent(params: dict) -> dict:
    """
    params = {"url": <str or {"url": str}>, "payload": {...}}
    Calls POST {url}/run with {"input": payload} and returns {"output": ...}
    """
    url = _normalize_url(params.get("url")).rstrip("/")
    payload = params.get("payload", {})
    async with httpx.AsyncClient(timeout=20) as client:
        r = await client.post(f"{url}/run", json={"input": payload})
        r.raise_for_status()
        data = r.json()
        return data.get("output", data)