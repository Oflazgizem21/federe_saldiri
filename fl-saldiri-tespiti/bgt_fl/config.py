"""Ortak yapılandırma ve yol tanımları.

ortak_veri/ klasöründeki dosyalar DEĞİŞTİRİLMEZ (SHA256SUMS ile doğrulanır).
Ölçekleme parametreleri ortak_yapilandirma.json'dan okunur, yeniden hesaplanmaz.
"""
import json
import os
import sys
from pathlib import Path

# Proje kökü. Flower, uygulamayı kendi klasörüne kurduğu için (FAB) süreçleri
# başlatmadan önce `export BGT_PROJE=$(pwd)` yapın; böylece veri ve sonuç yolları
# her zaman gerçek proje klasörünü gösterir.
KOK = Path(os.environ.get("BGT_PROJE") or Path(__file__).resolve().parents[1])
VERI_KLASORU = KOK / "ortak_veri"
SONUC_KLASORU = KOK / "results"

# ortak_veri/veri_yukle.py'yi (hocanın yardımcısı) import edebilmek için
if str(VERI_KLASORU) not in sys.path:
    sys.path.insert(0, str(VERI_KLASORU))


def yapilandirma() -> dict:
    with open(VERI_KLASORU / "ortak_yapilandirma.json", encoding="utf-8") as f:
        return json.load(f)


# --- Sık kullanılan sabitler (hepsi JSON'dan türetilir) ---
CFG = yapilandirma()
INPUT_DIM = CFG["preprocessing"]["input_dim"]            # 39
LR = CFG["central_training"]["learning_rate"]            # 0.001
BATCH_SIZE = CFG["central_training"]["batch_size"]       # 128
CENTRAL_EPOCHS = CFG["central_training"]["epochs"]       # 10
NUM_ROUNDS = CFG["federated"]["num_rounds"]              # 10
LOCAL_EPOCHS = CFG["federated"]["local_epochs"]          # 1
NUM_CLIENTS = CFG["federated"]["num_clients"]            # 4
MALICIOUS_CLIENT_ID = CFG["poisoning"]["malicious_client_id"]   # 1 (1-tabanlı)
FLIP_RATES = CFG["poisoning"]["flip_rates"]              # [0.3, 0.6, 1.0]
SEEDS = CFG["seeds"]["repeats_E3_E6"]                    # [42, 43, 44]
