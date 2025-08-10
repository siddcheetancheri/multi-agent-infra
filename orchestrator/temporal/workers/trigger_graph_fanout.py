import asyncio, os, sys, uuid, yaml
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from temporalio.client import Client
from workflows.graph_workflow import GraphWorkflow  # noqa: E402

TASK_QUEUE = "mai-tq"
TEMPORAL_ADDR = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")

async def main():
    with open("config/graphs/echo-fanout.yaml", "r") as f:
        graph = yaml.safe_load(f)
    spec = {"graph": graph, "initial": {"seed": "hi"}}

    client = await Client.connect(TEMPORAL_ADDR)
    wf_id = f"graphfan-{uuid.uuid4().hex[:8]}"
    handle = await client.start_workflow(
        GraphWorkflow.run, spec, id=wf_id, task_queue=TASK_QUEUE
    )
    print("Started:", wf_id)
    print(await handle.result())

if __name__ == "__main__":
    asyncio.run(main())