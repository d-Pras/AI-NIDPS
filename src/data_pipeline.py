import re
import numpy as np
import pandas as pd
from pathlib import Path
from .config import DATA_DIR, CHUNK_SIZE, MAX_ROWS_PER_CLASS_PER_CHUNK, RANDOM_STATE

def normalize_label(value):
    value = str(value).strip()
    return re.sub(r"\s+", " ", value).upper()

def clean_frame(df):
    # CICIDS2017 CSV headers sering memiliki spasi di awal/akhir.
    df.columns = [str(c).strip() for c in df.columns]
    df = df.loc[:, ~pd.Index(df.columns).duplicated()]
    if "Label" not in df.columns:
        raise ValueError("Kolom target 'Label' tidak ditemukan.")
    df["Label"] = df["Label"].map(normalize_label)

    # Semua fitur model dibuat numerik. Nilai +/-inf diganti NaN.
    feature_cols = [c for c in df.columns if c != "Label"]
    for col in feature_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df[feature_cols] = df[feature_cols].replace([np.inf, -np.inf], np.nan)
    df = df.dropna(subset=["Label"])
    df = df.drop_duplicates()
    return df

def load_dataset(data_dir=DATA_DIR, max_per_class=MAX_ROWS_PER_CLASS_PER_CHUNK,
                 chunksize=CHUNK_SIZE):
    paths = sorted(Path(data_dir).glob("*.csv"))
    if not paths:
        raise FileNotFoundError(
            f"Tidak ada CSV di {data_dir}. Salin delapan CSV CICIDS2017 ke folder tersebut."
        )

    # Reservoir sederhana berbasis pembatasan sampel per kelas per chunk.
    # Tujuannya menghindari pemuatan seluruh file besar sekaligus ke RAM.
    samples = []
    for path in paths:
        print(f"[INGEST] Membaca {path.name}")
        try:
            reader = pd.read_csv(path, chunksize=chunksize, low_memory=False,
                                 encoding="utf-8", on_bad_lines="skip")
        except UnicodeDecodeError:
            reader = pd.read_csv(path, chunksize=chunksize, low_memory=False,
                                 encoding="latin1", on_bad_lines="skip")
        for chunk in reader:
            chunk = clean_frame(chunk)
            if chunk.empty:
                continue
            sampled_parts = []
            for _, group in chunk.groupby("Label", sort=False):
                sampled_parts.append(group.sample(
                    n=min(len(group), max_per_class), random_state=RANDOM_STATE
                ))
            sampled = pd.concat(sampled_parts, ignore_index=True)
            sampled["source_file"] = path.name
            samples.append(sampled)

    if not samples:
        raise ValueError("Tidak ada baris valid setelah preprocessing.")
    data = pd.concat(samples, ignore_index=True)
    data = data.drop_duplicates().reset_index(drop=True)

    # CICIDS2017 benign class dapat jauh lebih besar; lakukan pembatasan kelas
    # agar pelatihan tidak didominasi BENIGN. Batas dapat disesuaikan.
    cap = max_per_class * max(1, len(paths))
    balanced_parts = []
    for _, group in data.groupby("Label", sort=False):
        balanced_parts.append(group.sample(
            n=min(len(group), cap), random_state=RANDOM_STATE
        ))
    data = pd.concat(balanced_parts, ignore_index=True)
    return data

def build_features(data):
    ignored = {"Label", "source_file"}
    feature_cols = [c for c in data.columns if c not in ignored]
    X = data[feature_cols].copy()
    X = X.replace([np.inf, -np.inf], np.nan)
    # Median imputasi dihitung oleh pipeline sklearn pada data training.
    return X, data["Label"].astype(str), feature_cols
