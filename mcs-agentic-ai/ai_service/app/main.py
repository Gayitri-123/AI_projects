from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class SuggestRequest(BaseModel):
    seller_id: int | None = None
    item_name: str
    condition: str = "used"
    currency: str = "INR"

class SuggestResponse(BaseModel):
    suggested_price: float
    suggested_title: str
    description: str
    tags: list[str]
    confidence: float

@app.post("/v1/suggest", response_model=SuggestResponse)
async def suggest(req: SuggestRequest):
    base_price = 1000 + len(req.item_name) * 5
    if req.condition == "used":
        base_price *= 0.7

    return SuggestResponse(
        suggested_price=round(base_price, 2),
        suggested_title=f"{req.item_name} ({req.condition})",
        description=f"High quality {req.item_name} available for sale.",
        tags=[req.condition, "sale", "marketplace"],
        confidence=0.75,
    )
