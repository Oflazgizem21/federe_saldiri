"""Flower ClientApp (istemci). Her istemci AYRI bir süreç (flower-supernode) olarak çalışır.

Kimlik:  flower-supernode ... --node-config "partition-id=0"   (0..3  ->  İstemci 1..4)
Ayarlar: run-config (pyproject.toml / flwr run -c ...): seed, dagilim, flip-rate, local-epochs

Gizlilik: istemci yalnızca KENDİ bölümünü kullanır ve sunucuya yalnızca model ağırlıkları
(+ kayıp ve örnek sayısı) gönderir. Ham kayıt gönderilmez.
(Not: laboratuvarda tüm istemciler aynı train.csv dosyasına erişebilir; bölüştürme tohumla
deterministik olduğu için her istemci kendi indekslerini hesaplar.)
"""
from __future__ import annotations

from flwr.app import ArrayRecord, Context, Message, MetricRecord, RecordDict
from flwr.clientapp import ClientApp

from .config import LOCAL_EPOCHS, MALICIOUS_CLIENT_ID
from .data import bolustur, etiket_cevir, yukle
from .model import egit, model_olustur

app = ClientApp()
_ONBELLEK: dict = {}


def _yerel_veri(context: Context):
    """(X, y, partition_id, cevrilen_sayi) — süreç başına bir kez hesaplanır."""
    rc = context.run_config
    partition_id = int(context.node_config["partition-id"])       # 0-tabanlı
    seed = int(rc["seed"])
    dagilim = str(rc["dagilim"])
    flip_rate = float(rc["flip-rate"])
    anahtar = (partition_id, seed, dagilim, flip_rate)
    if anahtar not in _ONBELLEK:
        X_tr, y_tr, _ = yukle("train")
        idx = bolustur(y_tr, dagilim, seed)[partition_id]
        X, y = X_tr[idx], y_tr[idx]
        cevrilen = 0
        if partition_id + 1 == MALICIOUS_CLIENT_ID and flip_rate > 0:
            y, cevrilen = etiket_cevir(y, flip_rate, seed)       # YALNIZCA İstemci 1
        _ONBELLEK.clear()
        _ONBELLEK[anahtar] = (X, y, partition_id, cevrilen)
    return _ONBELLEK[anahtar]


@app.train()
def train(msg: Message, context: Context) -> Message:
    X, y, partition_id, cevrilen = _yerel_veri(context)
    seed = int(context.run_config["seed"])
    epochs = int(context.run_config.get("local-epochs", LOCAL_EPOCHS))
    tur = int(msg.content["config"].get("server-round", 0)) if "config" in msg.content else 0

    model = model_olustur()
    model.load_state_dict(msg.content["arrays"].to_torch_state_dict())
    # Her turda / istemcide farklı ama tekrarlanabilir karıştırma
    kayiplar = egit(model, X, y, epochs=epochs, seed=seed * 1000 + tur * 10 + partition_id)

    yanit = RecordDict({
        "arrays": ArrayRecord(model.state_dict()),
        "metrics": MetricRecord({"train_loss": float(kayiplar[-1]), "num-examples": len(X)}),
    })
    print(f"[istemci {partition_id + 1}] tur={tur} n={len(X)} loss={kayiplar[-1]:.4f}"
          + (f" (zehirli: {cevrilen} etiket çevrildi)" if cevrilen else ""), flush=True)
    return Message(content=yanit, reply_to=msg)
