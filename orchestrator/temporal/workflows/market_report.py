from datetime import timedelta
from temporalio import workflow
from temporalio.common import RetryPolicy

ECHO_URL = "http://127.0.0.1:8010"  # or pass via input/env in a real setup

@workflow.defn
class HelloWorkflow:
    @workflow.run
    async def run(self, name: str) -> dict:
        result = await workflow.execute_activity(
            "invoke_agent",
            {"url": ECHO_URL, "payload": {"name": name, "msg": "hello"}},
            start_to_close_timeout=timedelta(seconds=10),
            retry_policy=RetryPolicy(maximum_attempts=3),
        )
        return {"routed_output": result}