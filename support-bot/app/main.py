from fastapi import FastAPI
from pydantic import BaseModel
import os, json, requests

app = FastAPI(title="MyCommunitySales Support Bot")

OPENAI_URL = "https://api.openai.com/v1/responses"
OPENAI_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")

KB = [
    {"id": 1, "title": "OTP Login", "text": "Enter phone number, request OTP, enter OTP within 2 minutes."},
    {"id": 2, "title": "Create Listing", "text": "Go to My Listings, click New Listing, upload images and price."},
]

class ChatIn(BaseModel):
    message: str
    conversation_id: str | None = None

@app.post("/chat")
def chat(payload: ChatIn):
    kb_text = "\n\n".join([f"[KB#{k['id']}] {k['title']}: {k['text']}" for k in KB])

    schema = {
        "name": "support_bot_response",
        "schema": {
            "type": "object",
            "properties": {
                "answer": {"type": "string"},
                "confidence": {"type": "number"},
                "should_create_ticket": {"type": "boolean"},
                "ticket_summary": {"type": "string"},
                "sources_used": {"type": "array"}
            },
            "required": ["answer","confidence","should_create_ticket","ticket_summary","sources_used"]
        }
    }

    body = {
        "model": MODEL,
        "input": [
            {"role": "system", "content": "Answer only using KB. If unsure create ticket."},
            {"role": "user", "content": f"Q: {payload.message}\nKB:\n{kb_text}"}
        ],
        "text": {"format": {"type": "json_schema", "json_schema": schema}}
    }

    r = requests.post(
        OPENAI_URL,
        headers={"Authorization": f"Bearer {OPENAI_KEY}", "Content-Type": "application/json"},
        data=json.dumps(body),
    )
    data = r.json()

    out = ""
    for item in data.get("output", []):
        if item.get("type") == "output_text":
            out += item.get("text", "")

    result = json.loads(out) if out else {
        "answer": "I will create a ticket for this.",
        "confidence": 0.0,
        "should_create_ticket": True,
        "ticket_summary": "No KB match",
        "sources_used": []
    }

    ticket_id = None
    if result["should_create_ticket"]:
        ticket_id = "TCK-" + str(abs(hash(payload.message)) % 100000)

    return {
        "ok": True,
        "answer": result["answer"],
        "confidence": result["confidence"],
        "ticket_id": ticket_id,
    }
