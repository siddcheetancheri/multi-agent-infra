import asyncio, os, sys, uuid, yaml
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from temporalio.client import Client
from workflows.graph_workflow import GraphWorkflow  # noqa: E402

TASK_QUEUE = "mai-tq"
TEMPORAL_ADDR = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")

async def main():
    with open("config/graphs/echo-linear.yaml", "r") as f:
        graph = yaml.safe_load(f)

    client = await Client.connect(TEMPORAL_ADDR)
    spec = {"graph": graph, "initial": {"seed": "hi"}}
    wf_id = f"graph-{uuid.uuid4().hex[:8]}"
    handle = await client.start_workflow(
        GraphWorkflow.run,
        spec,  # single arg
        id=wf_id,
        task_queue=TASK_QUEUE,
    )
    print("Started:", wf_id)
    result = await handle.result()
    print(result)

if __name__ == "__main__":
    asyncio.run(main())