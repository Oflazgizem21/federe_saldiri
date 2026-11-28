"""Flower ServerApp (koordinatör sunucu).

* Toplulaştırma: run-config `aggregator` = fedavg | fedmedian | fedtrimmedavg
* Sunucu tarafı (merkezi) değerlendirme: val.csv her turda, test.csv YALNIZCA son turda bir kez.
  (val/test istemcilere dağıtılmaz — tehdit modelinde belirtilecek varsayım.)
* Çıktı: results/<exp-name>_seed<seed>/sonuc.json + model.pt

Çalıştırma öncesi:  export BGT_PROJE=$(pwd)
"""
from __future__ import annotations

import json
import time

import torch
from flwr.app import ArrayRecord, ConfigRecord, Context, MetricRecord
from flwr.serverapp import Grid, ServerApp
from flwr.serverapp.strategy import FedAvg, FedMedian, FedTrimmedAvg

from .config import NUM_CLIENTS, SONUC_KLASORU
from .data import yukle
from .model import degerlendir, model_olustur

app = ServerApp()


def _strateji(ad: str):
    ortak = dict(fraction_train=1.0, fraction_evaluate=0.0,      # istemci tarafı değerlendirme YOK
                 min_train_nodes=NUM_CLIENTS, min_available_nodes=NUM_CLIENTS)
    if ad == "fedavg":
        return FedAvg(**ortak)                    # num-examples ile ağırlıklı ortalama
    if ad == "fedmedian":
        return FedMedian(**ortak)                 # koordinat bazlı medyan
    if ad == "fedtrimmedavg":
        return FedTrimmedAvg(beta=0.25, **ortak)  # 4 istemcide her uçtan 1 istemci atılır
    # TODO(E6): güncelleme normu sınırlama gibi kendi savunmanız için buraya ekleyin
    raise ValueError(f"Bilinmeyen aggregator: {ad!r}")


@app.main()
def main(grid: Grid, context: Context) -> None:
    rc = context.run_config
    seed = int(rc["seed"])
    aggregator = str(rc["aggregator"])
    num_rounds = int(rc["num-rounds"])
    exp_adi = str(rc["exp-name"])

    X_va, y_va, _ = yukle("val")
    X_te, y_te, _ = yukle("test")

    baslangic = model_olustur(seed)                       # başlangıç ağırlıkları: seed ile sabit
    baslangic_arrays = ArrayRecord(baslangic.state_dict())
    print(f"[sunucu] exp={exp_adi} seed={seed} aggregator={aggregator} tur={num_rounds} "
          f"model_boyutu={baslangic_arrays.count_bytes()} bayt", flush=True)

    tur_log: list[dict] = []

    def merkezi_degerlendirme(server_round: int, arrays: ArrayRecord) -> MetricRecord:
        m = model_olustur()
        m.load_state_dict(arrays.to_torch_state_dict())
        v = degerlendir(m, X_va, y_va)                    # TUR BAZLI İZLEME: yalnızca val
        tur_log.append({"tur": server_round, "val": v})
        print(f"[sunucu] tur {server_round:2d}  val_loss={v['loss']:.4f} acc={v['accuracy']:.4f} "
              f"recall={v['attack_recall']:.4f} fpr={v['fpr']:.4f}", flush=True)
        return MetricRecord({k: float(x) for k, x in v.items()})

    t0 = time.perf_counter()
    sonuc = _strateji(aggregator).start(
        grid=grid,
        initial_arrays=baslangic_arrays,
        num_rounds=num_rounds,
        train_config=ConfigRecord({}),
        evaluate_fn=merkezi_degerlendirme,
    )
    sure = time.perf_counter() - t0

    # Nihai TEST değerlendirmesi — yalnızca bir kez, en sonda
    son_model = model_olustur()
    son_model.load_state_dict(sonuc.arrays.to_torch_state_dict())
    test = degerlendir(son_model, X_te, y_te)
    print(f"[sunucu] TEST: {json.dumps({k: round(v, 4) for k, v in test.items()})}", flush=True)

    out = SONUC_KLASORU / f"{exp_adi}_seed{seed}"
    out.mkdir(parents=True, exist_ok=True)
    torch.save(son_model.state_dict(), out / "model.pt")
    (out / "sonuc.json").write_text(json.dumps({
        "deney": exp_adi, "seed": seed, "aggregator": aggregator, "run_config": dict(rc),
        "sure_sn": sure, "turlar": tur_log, "test": test,
        "model_bayt": baslangic_arrays.count_bytes(),
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[sunucu] kaydedildi -> {out}", flush=True)
