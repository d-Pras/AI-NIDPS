"""Replay flow rows from a CICIDS CSV to the local inference API.
This is offline dataset replay, not live packet generation."""
import argparse, time, requests, pandas as pd
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True, help="Path to one CICIDS2017 CSV")
    ap.add_argument("--limit", type=int, default=1000)
    ap.add_argument("--rate", type=float, default=20, help="Rows per second")
    ap.add_argument("--url", default="http://127.0.0.1:8000/predict")
    args = ap.parse_args()
    delay = 1.0 / max(args.rate, 0.1)
    sent = 0
    for chunk in pd.read_csv(args.csv, chunksize=500, low_memory=False):
        chunk.columns = [str(c).strip() for c in chunk.columns]
        for _, row in chunk.iterrows():
            if sent >= args.limit:
                return
            label = str(row.get("Label", "UNKNOWN")).strip()
            features = {}
            for col, value in row.items():
                if col == "Label":
                    continue
                try:
                    number = float(value)
                    if pd.notna(number) and abs(number) != float("inf"):
                        features[col] = number
                except (TypeError, ValueError):
                    continue
            started = time.perf_counter()
            response = requests.post(args.url, json={
                "features": features,
                "source_ip": None,
                "human_approved": False
            }, timeout=10)
            response.raise_for_status()
            result = response.json()
            print({"row": sent, "ground_truth": label,
                   "prediction": result["inference"]["prediction"],
                   "score": result["inference"]["threat_score"]})
            sent += 1
            elapsed = time.perf_counter() - started
            time.sleep(max(0, delay - elapsed))

if __name__ == "__main__":
    main()
