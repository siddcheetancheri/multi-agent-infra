from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Any, Callable, Dict, Optional
import inspect
import traceback

class AgentSpec(BaseModel):
    name: str
    version: str = "0.1.0"
    description: str = ""
    inputs: Dict[str, Any] = {}
    outputs: Dict[str, Any] = {}
    tags: list[str] = []

class RunRequest(BaseModel):
    input: Any

class RunResponse(BaseModel):
    output: Any

def create_app(spec: AgentSpec, runner: Callable[[Any], Any]) -> FastAPI:
    """
    Wrap a simple Python function into a uniform Agent API:
      - GET  /health   -> {"ok": true}
      - GET  /metadata -> AgentSpec as JSON
      - POST /run      -> { "output": ... }  (body: { "input": ... })
    The runner can be sync or async; both are supported.
    """
    app = FastAPI(title=spec.name)

    @app.get("/health")
    def health():
        return {"ok": True}

    @app.get("/metadata")
    def metadata():
        return spec.model_dump()

    @app.post("/run", response_model=RunResponse)
    async def run(req: RunRequest):
        try:
            result = runner(req.input)
            if inspect.isawaitable(result):
                result = await result  # support async runners
            return {"output": result}
        except Exception as e:
            # bubble a clean 500 with minimal leak of internals
            raise HTTPException(status_code=500, detail={
                "error": str(e),
                "trace": traceback.format_exc(limit=3),
            })

    return app