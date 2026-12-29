from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "CICIDS2017"
ARTIFACT_DIR = ROOT / "artifacts"
REPORT_DIR = ROOT / "reports"
LOG_DIR = ROOT / "logs"

MODEL_PATH = ARTIFACT_DIR / "nidps_random_forest.joblib"
FEATURES_PATH = ARTIFACT_DIR / "feature_columns.json"
METADATA_PATH = ARTIFACT_DIR / "model_metadata.json"
ALERT_LOG = LOG_DIR / "alerts.jsonl"
SOAR_AUDIT_LOG = LOG_DIR / "soar_audit.jsonl"

# Batas sampel per label per proses pembacaan untuk mengendalikan penggunaan RAM.
MAX_ROWS_PER_CLASS_PER_CHUNK = 12000
CHUNK_SIZE = 100000
RANDOM_STATE = 42

# SOAR aman secara default: tidak menjalankan perintah firewall.
ENABLE_IPTABLES = False
REQUIRE_HUMAN_APPROVAL = True
WHITELIST_IPS = {"127.0.0.1", "::1"}
THREAT_THRESHOLD = 70
HIGH_THREAT_THRESHOLD = 90

for folder in (ARTIFACT_DIR, REPORT_DIR, LOG_DIR):
    folder.mkdir(parents=True, exist_ok=True)
