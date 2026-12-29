import json
import numpy as np
import pandas as pd
from sklearn.metrics import (precision_score, recall_score, f1_score,
                             confusion_matrix)
from .config import REPORT_DIR

def binary_metrics(y_true, y_pred, positive_label):
    # Attack = positif; seluruh label selain BENIGN dianggap attack.
    yt = np.array([str(x) != "BENIGN" for x in y_true], dtype=int)
    yp = np.array([str(x) != "BENIGN" for x in y_pred], dtype=int)
    tn, fp, fn, tp = confusion_matrix(yt, yp, labels=[0, 1]).ravel()
    return {
        "precision_attack": float(precision_score(yt, yp, zero_division=0)),
        "recall_attack": float(recall_score(yt, yp, zero_division=0)),
        "f1_attack": float(f1_score(yt, yp, zero_division=0)),
        "false_positive_rate": float(fp / (fp + tn)) if fp + tn else 0.0,
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)
    }

def operational_metrics(event_times, detection_times, response_times):
    # Seluruh timestamp harus dalam detik epoch. Laporkan hasil sebagai
    # simulasi jika event_time tidak berasal dari sensor operasional.
    mttd = np.mean(np.array(detection_times) - np.array(event_times)) if event_times else None
    mttr = np.mean(np.array(response_times) - np.array(detection_times)) if response_times else None
    return {"MTTD_seconds": float(mttd) if mttd is not None else None,
            "MTTR_seconds": float(mttr) if mttr is not None else None}
