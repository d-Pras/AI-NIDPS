import json
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (classification_report, confusion_matrix,
                             accuracy_score, precision_recall_fscore_support)
from sklearn.preprocessing import LabelEncoder
from .data_pipeline import load_dataset, build_features
from .config import MODEL_PATH, FEATURES_PATH, METADATA_PATH, REPORT_DIR, RANDOM_STATE

def main():
    df = load_dataset()
    print("\n[DATASET] Rows:", len(df))
    print("[DATASET] Label distribution:\n", df["Label"].value_counts())

    X, y_text, feature_cols = build_features(df)
    encoder = LabelEncoder()
    y = encoder.fit_transform(y_text)

    # Split stratified agar setiap kelas terwakili pada train dan test.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=RANDOM_STATE, stratify=y
    )

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median"))
    ])
    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipeline, feature_cols)
    ], remainder="drop")

    classifier = RandomForestClassifier(
        n_estimators=300,
        max_depth=None,
        min_samples_split=4,
        min_samples_leaf=2,
        max_features="sqrt",
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=RANDOM_STATE
    )

    model = Pipeline([
        ("preprocess", preprocessor),
        ("classifier", classifier)
    ])

    print("[TRAIN] Melatih Random Forest...")
    model.fit(X_train, y_train)
    pred = model.predict(X_test)

    report = classification_report(
        y_test, pred, labels=np.arange(len(encoder.classes_)),
        target_names=encoder.classes_, output_dict=True, zero_division=0
    )
    cm = confusion_matrix(y_test, pred)
    accuracy = accuracy_score(y_test, pred)

    # FPR dihitung one-vs-rest per kelas, lalu dirata-ratakan.
    fprs = []
    for i in range(len(encoder.classes_)):
        tp = cm[i, i]
        fn = cm[i, :].sum() - tp
        fp = cm[:, i].sum() - tp
        tn = cm.sum() - tp - fn - fp
        fprs.append(fp / (fp + tn) if (fp + tn) else 0.0)
    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(
        y_test, pred, average="macro", zero_division=0
    )

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "encoder": encoder}, MODEL_PATH)
    FEATURES_PATH.write_text(json.dumps(feature_cols, indent=2))
    metadata = {
        "algorithm": "RandomForestClassifier",
        "classes": encoder.classes_.tolist(),
        "feature_count": len(feature_cols),
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "accuracy": float(accuracy),
        "macro_precision": float(macro_p),
        "macro_recall": float(macro_r),
        "macro_f1": float(macro_f1),
        "macro_fpr_ovr": float(np.mean(fprs)),
        "split": "stratified random 75/25",
        "random_state": RANDOM_STATE
    }
    from .config import METADATA_PATH
    METADATA_PATH.write_text(json.dumps(metadata, indent=2))
    (REPORT_DIR / "classification_report.json").write_text(json.dumps(report, indent=2))
    (REPORT_DIR / "confusion_matrix.csv").write_text(
        pd.DataFrame(cm, index=encoder.classes_, columns=encoder.classes_).to_csv()
    )

    # Feature importance untuk XAI (global explanation).
    rf = model.named_steps["classifier"]
    importance = pd.DataFrame({
        "feature": feature_cols,
        "importance": rf.feature_importances_
    }).sort_values("importance", ascending=False)
    importance.to_csv(REPORT_DIR / "feature_importance.csv", index=False)

    print("\n=== HASIL EVALUASI HOLD-OUT ===")
    print(json.dumps(metadata, indent=2))
    print("\n", classification_report(y_test, pred,
          target_names=encoder.classes_, zero_division=0))
    print("[SAVED]", MODEL_PATH)

if __name__ == "__main__":
    main()
