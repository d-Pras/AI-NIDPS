"""Offline robustness check: bounded feature perturbation.
Does not generate network traffic or exploit a target."""
import argparse, json
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import accuracy_score, f1_score
from src.config import MODEL_PATH

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", required=True)
    ap.add_argument("--rows", type=int, default=2000)
    ap.add_argument("--epsilon", type=float, default=0.01,
                    help="Relative perturbation magnitude, e.g. 0.01 = 1 percent")
    args = ap.parse_args()
    bundle = joblib.load(MODEL_PATH)
    model, encoder = bundle["model"], bundle["encoder"]
    df = pd.read_csv(args.csv, nrows=args.rows, low_memory=False)
    df.columns = [str(c).strip() for c in df.columns]
    y = df["Label"].astype(str).str.strip().str.upper()
    X = df.drop(columns=["Label"], errors="ignore")
    for col in X:
        X[col] = pd.to_numeric(X[col], errors="coerce")
    X = X.replace([np.inf, -np.inf], np.nan)
    valid = y.isin(encoder.classes_)
    X, y = X.loc[valid], y.loc[valid]
    y_enc = encoder.transform(y)
    baseline = model.predict(X)
    Xp = X.copy()
    rng = np.random.default_rng(42)
    for col in Xp.columns:
        if pd.api.types.is_numeric_dtype(Xp[col]):
            scale = Xp[col].abs().median()
            if pd.isna(scale) or scale == 0:
                scale = 1.0
            Xp[col] = Xp[col] + rng.normal(0, args.epsilon * scale, len(Xp))
    perturbed = model.predict(Xp)
    output = {
        "rows": int(len(X)),
        "epsilon_relative": args.epsilon,
        "baseline_accuracy": float(accuracy_score(y_enc, baseline)),
        "perturbed_accuracy": float(accuracy_score(y_enc, perturbed)),
        "baseline_macro_f1": float(f1_score(y_enc, baseline, average="macro")),
        "perturbed_macro_f1": float(f1_score(y_enc, perturbed, average="macro")),
        "note": "Offline bounded perturbation proxy; not a full adversarial attack evaluation."
    }
    print(json.dumps(output, indent=2))

if __name__ == "__main__":
    main()
