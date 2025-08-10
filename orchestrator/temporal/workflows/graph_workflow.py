import asyncio
from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

@workflow.defn
class GraphWorkflow:
    @workflow.run
    async def run(self, spec: dict) -> dict:
        graph = spec.get("graph", {})
        initial = spec.get("initial") or {}
        wf_id = workflow.info().workflow_id

        nodes = list(graph.get("nodes", []))
        by_id = {n["id"]: n for n in nodes}
        pending = set(by_id.keys())
        done: dict[str, dict] = {}
        outputs: dict[str, dict] = {}

        async def _log(event: str, node_id: str, data: dict|None=None):
            await workflow.execute_activity(
                "log_node_event",
                {"workflow_id": wf_id, "node_id": node_id, "event": event, "data": data or {}},
                start_to_close_timeout=timedelta(seconds=5),
                retry_policy=RetryPolicy(maximum_attempts=1),
            )

        while pending:
            ready = [nid for nid in list(pending) if all(d in done for d in by_id[nid].get("deps", []))]
            if not ready:
                raise RuntimeError("Deadlock: no ready nodes; check for cycles or bad deps")

            # Optional health checks
            checks = {}
            for nid in ready:
                node = by_id[nid]
                if node.get("check"):
                    checks[nid] = workflow.start_activity(
                        "check_agent",
                        {"url": node["url"], "timeout_seconds": int(node.get("check_timeout", 20))},
                        start_to_close_timeout=timedelta(seconds=int(node.get("check_timeout", 20) + 5)),
                        retry_policy=RetryPolicy(maximum_attempts=int(node.get("check_retries", 3))),
                    )
            if checks:
                await asyncio.gather(*checks.values())

            # Invoke ready nodes in parallel
            handles = {}
            for nid in ready:
                node = by_id[nid]
                payload = {}
                if not node.get("deps"):
                    payload.update(initial)
                else:
                    payload["prev_outputs"] = {d: done[d] for d in node["deps"]}
                if node.get("input"):
                    payload.update(node["input"])
                timeout = int(node.get("timeout", 20))
                retries = int(node.get("retries", 3))

                await _log("start", nid, {"payload": payload})
                handles[nid] = workflow.start_activity(
                    "invoke_agent",
                    {"url": node["url"], "payload": payload},
                    start_to_close_timeout=timedelta(seconds=timeout),
                    retry_policy=RetryPolicy(maximum_attempts=retries),
                )
                pending.remove(nid)

            results = await asyncio.gather(*handles.values())
            for nid, res in zip(handles.keys(), results):
                done[nid] = res
                outputs[nid] = res
                await _log("end", nid, {"output": res})

        last_id = nodes[-1]["id"] if nodes else None
        return {"graph": graph.get("name"), "outputs": outputs, "last": done.get(last_id)}