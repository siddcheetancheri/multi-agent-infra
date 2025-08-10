from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class PriceReq(BaseModel):
    symbols: list[str]

@app.post("/prices")
def prices(req: PriceReq):
    # stubbed prices
    return {s: 100.0 + i for i, s in enumerate(req.symbols)}