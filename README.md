# AI-NIDPS — CICIDS2017 End-to-End AI Security Prototype

Implementasi prototipe tugas PJ065 Cyber Security: ingestion, preprocessing,
AI inference, XAI, SIEM alert JSON, MITRE ATT&CK mapping, dan SOAR graduated
response dengan Human-in-the-Loop.

## 1. Persiapan data
Salin delapan CSV CICIDS2017 ke `data/CICIDS2017/`. Nama file bebas selama
berekstensi `.csv`. Header harus memuat kolom `Label`.

## 2. Instalasi lokal
```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

## 3. Training dan evaluasi
Dari direktori root proyek:
```bash
python -m src.train
```
Artefak model tersimpan di `artifacts/`; laporan metrik, confusion matrix,
dan feature importance tersimpan di `reports/`.

Parameter sampling dapat diubah pada `src/config.py`. Pipeline membaca CSV
secara chunk agar tidak memuat seluruh dataset besar ke RAM. Sampling per
kelas digunakan untuk membatasi ukuran pelatihan. Catat parameter sampling
yang dipakai pada paper agar eksperimen dapat direproduksi.

## 4. Jalankan API
Model harus sudah dilatih.
```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000
```
Dokumentasi API: http://127.0.0.1:8000/docs

Contoh payload (ganti nama dan nilai fitur dengan fitur aktual):
```json
{
  "features": {
    "Destination Port": 80,
    "Flow Duration": 1200,
    "Total Fwd Packets": 10,
    "Total Backward Packets": 8
  },
  "source_ip": null,
  "human_approved": false
}
```
Untuk inferensi yang benar, kirim fitur numerik yang sama dengan fitur saat
training. Fitur yang tidak dikirim akan diimputasi median oleh pipeline.

## 5. Docker
Training dilakukan di host agar data besar tidak perlu dibundel ke image.
Setelah `artifacts/nidps_random_forest.joblib` terbentuk:
```bash
docker compose build
docker compose up -d
docker compose logs -f
```
API hanya dipublikasikan ke loopback host (`127.0.0.1`) dan jaringan Compose
bersifat internal.

## 6. Pengujian dua kelas serangan
Gunakan file Friday PortScan dan Friday DDoS sebagai skenario red-team
berbasis dataset offline. Label aktual harus diverifikasi dari distribusi
kelas pada file. Jangan mengklaim simulasi serangan jaringan langsung telah
dilakukan hanya dari evaluasi CSV. Untuk uji live, gunakan lab VM terisolasi,
Zeek/Suricata, dan generator trafik yang diotorisasi.

## 7. SIEM dan SOAR
Setiap prediksi ditulis sebagai JSON Lines ke `logs/alerts.jsonl`; audit SOAR
ke `logs/soar_audit.jsonl`. File ini dapat dipantau/di-ingest Wazuh melalui
konfigurasi localfile JSON pada agent/host yang sesuai. Skema alert memuat
prediction, threat_score, confidence, top_features, source_ip dan MITRE.

SOAR default hanya melakukan logging/escalation. `ENABLE_IPTABLES=False` dan
`REQUIRE_HUMAN_APPROVAL=True`. Jangan mengaktifkan pemblokiran firewall tanpa
adapter yang tervalidasi, whitelist, persetujuan analis, audit, dan prosedur
rollback. Dataset CICIDS2017 ini tidak menyediakan source IP dalam fitur
flow standar; source_ip hanya boleh diisi dari sensor live yang tepercaya.

## 8. Metrik
Training menghasilkan Precision, Recall, F1, Accuracy, confusion matrix, dan
macro one-vs-rest FPR. MTTD/MTTR harus diukur dari timestamp event, detection,
dan response pada eksperimen operasional. Jangan mengarang angka MTTD/MTTR
dari dataset statis. `src/evaluation.py` menyediakan fungsi perhitungannya.

## 9. Keterbatasan dan validitas eksperimen
- Random stratified split dapat menimbulkan kemiripan flow antar train/test;
  untuk klaim generalisasi, lakukan evaluasi tambahan hold-out berdasarkan
  hari/file (group/time split) dan laporkan protokolnya.
- Feature importance adalah penjelasan global, bukan alasan kausal per alert.
- Mapping MITRE bersifat rule-based dan perlu validasi analis; label yang
  tidak dikenal dipetakan ke Unknown/provisional.
- Model multiclass mendeteksi label kelas pada dataset, bukan otomatis
  mendeteksi serangan baru/zero-day.
- CICIDS2017 adalah dataset offline, bukan pengganti telemetry streaming.
- Pastikan anonimisasi/pseudonimisasi dan minimisasi data sesuai UU PDP
  No. 27 Tahun 2022.

## 10. Bukti untuk paper/video
Simpan versi konfigurasi, distribusi label, classification report,
confusion matrix, feature importance, contoh alert JSON, audit SOAR, hasil
uji API, serta screenshot Wazuh. Catat perangkat keras, versi library,
waktu inferensi, skenario uji, dan keterbatasan.


## 11. Offline replay, evasion proxy, dan latency
Jalankan API pada terminal pertama. Pada terminal lain:
```bash
python scripts/replay_dataset.py --csv data/CICIDS2017/Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv --limit 1000 --rate 10
python scripts/replay_dataset.py --csv data/CICIDS2017/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv --limit 1000 --rate 10
python scripts/evasion_test.py --csv data/CICIDS2017/Friday-WorkingHours-Afternoon-PortScan.pcap_ISCX.csv --rows 2000 --epsilon 0.01
python scripts/latency_benchmark.py --csv data/CICIDS2017/Friday-WorkingHours-Afternoon-DDos.pcap_ISCX.csv --rows 2000
```
Replay mengirim flow record ke API, bukan paket jaringan. `evasion_test.py`
merupakan uji sensitivitas terhadap perturbasi numerik terbatas, bukan
pengganti pengujian adversarial formal atau slow-rate live. Untuk memenuhi
red-teaming live dan slow-rate pada rubrik, lakukan hanya di lab terisolasi
dengan target milik sendiri dan sensor Zeek/Suricata; dokumentasikan konfigurasi,
timestamp, serta bukti log. Jangan menjalankan terhadap jaringan publik.
