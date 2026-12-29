import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
from .config import REPORT_DIR

def export_feature_importance(model_path=None, output=None):
    import joblib
    from .config import MODEL_PATH
    bundle = joblib.load(model_path or MODEL_PATH)
    model = bundle["model"]
    cols = list(model.named_steps["preprocess"].transformers_[0][2])
    values = model.named_steps["classifier"].feature_importances_
    df = pd.DataFrame({"feature": cols, "importance": values})
    df = df.sort_values("importance", ascending=False).head(20)
    output = output or REPORT_DIR / "feature_importance_top20.png"
    plt.figure(figsize=(10, 7))
    plt.barh(df["feature"][::-1], df["importance"][::-1])
    plt.xlabel("Random Forest feature importance")
    plt.title("Top 20 Global Feature Importance")
    plt.tight_layout()
    plt.savefig(output, dpi=160)
    plt.close()
    return df
