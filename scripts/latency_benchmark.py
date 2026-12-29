import argparse, time, json
import pandas as pd
from src.inference import NIDPSInference

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--rows", type=int, default=5000)
    args = ap.parse_args()
    df = pd.read_csv(args.csv, nrows=args.rows, low_memory=False)
    df.columns = [str(c).strip() for c in df.columns]
    engine = NIDPSInference()
    times = []
    for _, row in df.iterrows():
        features = {}
        for k, v in row.items():
            if k == "Label":
                continue
            try:
                features[k] = float(v)
            except (TypeError, ValueError):
                pass
        t0 = time.perf_counter()
        engine.predict(features)
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    def percentile(p):
        return float(times[min(len(times)-1, int((len(times)-1)*p))])
    print(json.dumps({
        "n": len(times),
        "mean_ms": sum(times)/len(times),
        "p50_ms": percentile(.50),
        "p95_ms": percentile(.95),
        "p99_ms": percentile(.99)
    }, indent=2))

if __name__ == "__main__":
    main()
