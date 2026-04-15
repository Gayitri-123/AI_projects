# personalization/history_store.py
import json, os
from collections import Counter

HISTORY_FILE = "personalization/history.json"

def load_history():
    if not os.path.exists(HISTORY_FILE):
        return Counter()
    with open(HISTORY_FILE, "r") as f:
        return Counter(json.load(f))

def save_history(hist):
    os.makedirs("personalization", exist_ok=True)
    with open(HISTORY_FILE, "w") as f:
        json.dump(hist, f)

def record_click(key):
    hist = load_history()
    hist[key] += 1
    save_history(hist)
