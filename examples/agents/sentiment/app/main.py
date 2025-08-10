from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class SentReq(BaseModel):
    symbols: list[str]

@app.post("/sentiment")
def sentiment(req: SentReq):
    # deterministic-ish stub scores in [-1, 1]
    return {s: (sum(ord(c) for c in s) % 201) / 100 - 1.0 for s in req.symbols}