import json
from datetime import datetime, timezone
from .config import (SOAR_AUDIT_LOG, WHITELIST_IPS, THREAT_THRESHOLD,
                     HIGH_THREAT_THRESHOLD, REQUIRE_HUMAN_APPROVAL,
                     ENABLE_IPTABLES)

def respond(alert, approved=False):
    ip = alert.get("source_ip")
    score = float(alert.get("threat_score", 0))
    result = {"timestamp": datetime.now(timezone.utc).isoformat(),
              "source_ip": ip, "threat_score": score}

    if not alert.get("is_attack") or score < THREAT_THRESHOLD:
        result["action"] = "LOG_ONLY"
        result["reason"] = "Benign atau skor di bawah threshold."
    elif ip and ip in WHITELIST_IPS:
        result["action"] = "BLOCK_DENIED_WHITELIST"
        result["reason"] = "Alamat IP masuk whitelist."
    elif REQUIRE_HUMAN_APPROVAL and not approved:
        result["action"] = "ESCALATE_FOR_HUMAN_APPROVAL"
        result["reason"] = "Persetujuan analis diperlukan."
    elif score < HIGH_THREAT_THRESHOLD:
        result["action"] = "ALERT_ANALYST"
        result["reason"] = "Ancaman menengah-tinggi; eskalasi analis."
    elif not ip:
        result["action"] = "CONTAINMENT_NOT_POSSIBLE"
        result["reason"] = "Data flow CICIDS tidak menyediakan source_ip."
    elif not ENABLE_IPTABLES:
        result["action"] = "BLOCK_SIMULATED_ONLY"
        result["reason"] = "Firewall enforcement dinonaktifkan secara default."
    else:
        # Sengaja tidak menjalankan shell command secara implisit.
        # Implementasi firewall produksi harus memakai adapter terpisah,
        # allowlist interface, autentikasi, audit, dan rollback.
        result["action"] = "BLOCK_REQUEST_REQUIRES_FIREWALL_ADAPTER"
        result["reason"] = "Integrasikan adapter firewall terkontrol."

    SOAR_AUDIT_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SOAR_AUDIT_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(result, ensure_ascii=False) + "\n")
    return result
