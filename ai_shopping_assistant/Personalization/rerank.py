# personalization/rerank.py
from .history_store import load_history

def rerank(results_df):
    hist = load_history()
    if not hist:
        return results_df

    def boost(row):
        sc = row["score"]
        cat = str(row.get("category",""))
        if cat in hist:
            sc *= (1 + 0.05 * hist[cat])
        return sc

    results_df["score"] = results_df.apply(boost, axis=1)
    return results_df.sort_values("score", ascending=False)
