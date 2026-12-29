import time
import numpy as np
import pandas as pd
import joblib
from .config import MODEL_PATH

class NIDPSInference:
    def __init__(self, model_path=MODEL_PATH):
        if not model_path.exists():
            raise FileNotFoundError("Model belum tersedia. Jalankan python -m src.train.")
        bundle = joblib.load(model_path)
        self.model = bundle["model"]
        self.encoder = bundle["encoder"]

    def predict(self, flow: dict):
        start = time.perf_counter()
        frame = pd.DataFrame([flow])
        # Pipeline menerima kolom bernama; fitur tak dikenal akan diabaikan
        # oleh pemilihan kolom pada ColumnTransformer.
        probabilities = self.model.predict_proba(frame)[0]
        index = int(np.argmax(probabilities))
        label = str(self.encoder.classes_[index])
        confidence = float(probabilities[index])
        elapsed_ms = (time.perf_counter() - start) * 1000
        malicious = label != "BENIGN"
        threat_score = round(100 * confidence, 2) if malicious else round(
            100 * (1 - probabilities[self._benign_index()]), 2
        )
        return {
            "prediction": label,
            "is_attack": bool(malicious),
            "confidence": round(confidence, 6),
            "threat_score": threat_score,
            "inference_ms": round(elapsed_ms, 3),
            "top_features": self.top_features(frame, 5)
        }

    def _benign_index(self):
        matches = [i for i, c in enumerate(self.encoder.classes_) if c == "BENIGN"]
        return matches[0] if matches else 0

    def top_features(self, frame, n=5):
        rf = self.model.named_steps["classifier"]
        cols = list(self.model.named_steps["preprocess"].transformers_[0][2])
        imp = sorted(zip(cols, rf.feature_importances_),
                     key=lambda x: x[1], reverse=True)[:n]
        return [{"feature": k, "importance": round(float(v), 6)} for k, v in imp]
