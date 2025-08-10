import asyncio, os, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from temporalio.client import Client
from temporalio.worker import Worker

# Workflows (drop HelloWorkflow if you don’t use it)
from workflows.graph_workflow import GraphWorkflow
from workflows.market_report import HelloWorkflow

# Activities
from activities.invoke import invoke_agent
from activities.health import check_agent         # sync
from activities.logging import log_node_event     # sync

TASK_QUEUE = os.getenv("TASK_QUEUE", "mai-tq")
TEMPORAL_ADDR = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")

# Thread pool for sync activities
ACTIVITY_EXECUTOR = ThreadPoolExecutor(
    max_workers=int(os.getenv("ACTIVITY_WORKERS", "8"))
)

async def main():
    client = await Client.connect(TEMPORAL_ADDR)
    worker = Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=[GraphWorkflow, HelloWorkflow],
        activities=[invoke_agent, check_agent, log_node_event],
        activity_executor=ACTIVITY_EXECUTOR,
    )
    print(f"Temporal worker started (task_queue={TASK_QUEUE}, server={TEMPORAL_ADDR})")
    await worker.run()

if __name__ == "__main__":
    asyncio.run(main())