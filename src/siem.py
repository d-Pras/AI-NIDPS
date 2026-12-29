import json
from datetime import datetime, timezone
from .config import ALERT_LOG

MITRE_MAP = {
    "PORTSCAN": {"tactic": "Reconnaissance", "technique": "T1595",
                 "name": "Active Scanning"},
    "DDOS": {"tactic": "Impact", "technique": "T1498",
             "name": "Network Denial of Service"},
    "DOS": {"tactic": "Impact", "technique": "T1498",
            "name": "Network Denial of Service"},
    "FTP-PATATOR": {"tactic": "Credential Access", "technique": "T1110",
                    "name": "Brute Force"},
    "SSH-PATATOR": {"tactic": "Credential Access", "technique": "T1110",
                    "name": "Brute Force"},
    "WEB ATTACK": {"tactic": "Initial Access", "technique": "T1190",
                   "name": "Exploit Public-Facing Application"},
    "INFILTRATION": {"tactic": "Command and Control", "technique": "T1041",
                     "name": "Exfiltration Over C2 Channel"}
}

def map_mitre(label):
    normalized = str(label).upper()
    for key, value in MITRE_MAP.items():
        if key in normalized:
            return value
    return {"tactic": "Unknown", "technique": "T1046",
            "name": "Network Service Discovery (provisional mapping)"}

def emit_alert(prediction, flow=None, source_ip=None, event_time=None):
    alert = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_time": event_time,
        "source": "AI-NIDPS",
        "prediction": prediction["prediction"],
        "is_attack": prediction["is_attack"],
        "confidence": prediction["confidence"],
        "threat_score": prediction["threat_score"],
        "inference_ms": prediction["inference_ms"],
        "source_ip": source_ip,
        "mitre_attack": map_mitre(prediction["prediction"]),
        "top_features": prediction["top_features"],
        "flow": flow or {}
    }
    ALERT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with ALERT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(alert, ensure_ascii=False) + "\n")
    return alert
