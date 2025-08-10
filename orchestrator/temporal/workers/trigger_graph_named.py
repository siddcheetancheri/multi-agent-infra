import asyncio, os, sys, uuid, yaml, json
from pathlib import Path
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))
from temporalio.client import Client
from workflows.graph_workflow import GraphWorkflow  # noqa: E402

TASK_QUEUE = "mai-tq"
TEMPORAL_ADDR = os.getenv("TEMPORAL_ADDRESS", "localhost:7233")

def resolve_names(graph: dict) -> dict:
    reg_path = Path.home()/".mai"/"registry.json"
    reg = json.loads(reg_path.read_text()) if reg_path.exists() else {}
    out = {"name": graph.get("name"), "nodes": []}
    for node in graph.get("nodes", []):
        node = dict(node)
        if "agent" in node and "url" not in node:
            url = reg.get(node["agent"], {}).get("url")
            if not url:
                raise RuntimeError(f"No registry entry for {node['agent']}")
            node["url"] = url
        out["nodes"].append(node)
    return out

async def main():
    with open("config/graphs/echo-fanout-named.yaml", "r") as f:
        g = yaml.safe_load(f)
    graph = resolve_names(g)
    spec = {"graph": graph, "initial": {"seed": "hi"}}

    client = await Client.connect(TEMPORAL_ADDR)
    wf_id = f"graphnamed-{uuid.uuid4().hex[:8]}"
    handle = await client.start_workflow(
        GraphWorkflow.run, spec, id=wf_id, task_queue=TASK_QUEUE
    )
    print("Started:", wf_id)
    print(await handle.result())

if __name__ == "__main__":
    asyncio.run(main())