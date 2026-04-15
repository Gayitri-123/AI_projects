# app.py
from fastapi import FastAPI, File, UploadFile
from PIL import Image
import io
import pandas as pd

from search import hybrid_search
from providers.demo_provider import DemoProvider
from personalization.rerank import rerank
from personalization.history_store import record_click
from ai_models.color_detector import detect_color
from ai_models.category_vit import CategoryClassifier

app = FastAPI()
df = pd.read_csv("data/products.csv")
provider = DemoProvider()
cat_model = CategoryClassifier()

@app.post("/search-by-image")
async def search_by_image(
    file: UploadFile = File(...),
    text: str = None,
    top_k: int = 5
):
    content = await file.read()
    img = Image.open(io.BytesIO(content)).convert("RGB")

    guessed_category = cat_model.predict(img)
    guessed_color = detect_color(img)

    ids, scores = hybrid_search(img, text=text, top_k=top_k)

    results = df.iloc[ids].copy()
    results["score"] = scores

    # filter by guessed category if available
    if guessed_category != "unknown":
        filtered = results[results["category"].str.contains(guessed_category, case=False, na=False)]
        if len(filtered) >= 2:
            results = filtered

    results = rerank(results)

    enriched = []
    for _, row in results.iterrows():
        prices = provider.get_prices(row)
        best = min(prices, key=lambda p: p["price"])

        enriched.append({
            **row.to_dict(),
            "prices": prices,
            "best_deal": best,
            "guessed_category": guessed_category,
            "guessed_color": guessed_color,
            "explain": f"Matched by visual similarity{(' + text intent' if text else '')}"
        })

    return enriched

@app.post("/click")
async def click(product_id: int):
    row = df[df["id"] == product_id].iloc[0]
    record_click(row.get("category","unknown"))
    return {"status": "ok"}
