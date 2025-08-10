from agent_sdk import AgentSpec, create_app

def echo_runner(payload):
    # trivial logic: echo input + length
    return {"echo": payload, "length": len(str(payload))}

spec = AgentSpec(
    name="echo-agent",
    description="Echoes the input; demo of the standard agent contract",
    inputs={"input": "any"},
    outputs={"output": {"echo": "any", "length": "int"}},
    tags=["demo", "echo"],
    version="0.1.0",
)

app = create_app(spec, echo_runner)
