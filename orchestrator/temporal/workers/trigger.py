import asyncio
import os
import sys
import uuid

# Make "workflows" importable when running from repo root
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from temporalio.client import Client
from workflows.market_report import HelloWorkflow  # noqa: E402

TASK_QUEUE = "mai-tq"
TEMPORAL_ADDR = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")

async def main():
    client = await Client.connect(TEMPORAL_ADDR)
    wf_id = f"hello-{uuid.uuid4().hex[:8]}"
    handle = await client.start_workflow(
        HelloWorkflow.run,
        "Sidd",
        id=wf_id,
        task_queue=TASK_QUEUE,
    )
    print(f"Started workflow id={wf_id}")
    result = await handle.result()
    print(result)

if __name__ == "__main__":
    asyncio.run(main())
