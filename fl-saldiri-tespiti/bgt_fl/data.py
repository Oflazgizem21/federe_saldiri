"""Veri yükleme, istemcilere bölme (IID / Non-IID) ve etiket değiştirme (zehirleme).

Kurallar (föy + README):
  * İstemcilere YALNIZCA train bölünür; val/test yalnızca sunucuda kullanılır.
  * Aynı tohumda temiz / zehirli / savunmalı koşular AYNI bölüştürmeyi kullanır
    -> bölüştürme yalnızca `seed`'e bağlıdır, zehirleme oranına bağlı değildir.
  * Etiket değiştirme yalnızca İstemci 1'in yerel eğitim verisine uygulanır.
"""
from __future__ import annotations

import numpy as np

from .config import CFG, VERI_KLASORU  # noqa: F401  (sys.path ayarı config'te)
from veri_yukle import bolumu_yukle      # ortak_veri/veri_yukle.py


def yukle(bolum: str):
    """bolum: 'train' | 'val' | 'test' -> (X float32 ölçeklenmiş, y float32, DataFrame)."""
    return bolumu_yukle(bolum, CFG)


# ----------------------------------------------------------------------------
# Bölüştürme
# ----------------------------------------------------------------------------
def bolustur(y_train: np.ndarray, dagilim: str, seed: int) -> list[np.ndarray]:
    """Train indekslerini 4 istemciye böler. Dönüş: [idx_istemci1, ..., idx_istemci4].

    dagilim: 'iid'    -> her istemciye 5000 Normal + 5000 Saldırı
             'noniid' -> normal oranları %20/%40/%60/%80 (JSON'daki sayılar)
    """
    rng = np.random.default_rng(seed)
    idx_normal = rng.permutation(np.where(y_train == 0)[0])
    idx_saldiri = rng.permutation(np.where(y_train == 1)[0])

    p = CFG["partitioning"]
    if dagilim == "iid":
        n_n = [p["iid"]["normal_per_client"]] * 4
        n_a = [p["iid"]["attack_per_client"]] * 4
    elif dagilim == "noniid":
        n_n = [p["non_iid"]["normal_counts"][str(i)] for i in range(1, 5)]
        n_a = [p["non_iid"]["attack_counts"][str(i)] for i in range(1, 5)]
    else:
        raise ValueError(f"Bilinmeyen dağılım: {dagilim!r} ('iid' veya 'noniid')")

    parcalar, bn, ba = [], 0, 0
    for i in range(4):
        idx = np.concatenate([idx_normal[bn:bn + n_n[i]], idx_saldiri[ba:ba + n_a[i]]])
        bn += n_n[i]
        ba += n_a[i]
        parcalar.append(rng.permutation(idx))
    # 40.000 kaydın tamamı kullanılmalı, kesişim olmamalı
    assert bn == len(idx_normal) and ba == len(idx_saldiri)
    return parcalar


def bolum_tablosu(y_train: np.ndarray, dagilim: str, seed: int) -> list[dict]:
    """Rapordaki 'istemci başına kayıt/sınıf sayıları' tablosu için."""
    satirlar = []
    for i, idx in enumerate(bolustur(y_train, dagilim, seed), start=1):
        n_n = int((y_train[idx] == 0).sum())
        n_a = int((y_train[idx] == 1).sum())
        satirlar.append({"istemci": i, "toplam": len(idx), "normal": n_n, "saldiri": n_a,
                         "normal_orani": round(n_n / len(idx), 3)})
    return satirlar


# ----------------------------------------------------------------------------
# Zehirleme (label flipping): Saldırı(1) -> Normal(0)
# ----------------------------------------------------------------------------
def etiket_cevir(y_yerel: np.ndarray, oran: float, seed: int) -> tuple[np.ndarray, int]:
    """Yerel etiketlerdeki 'Saldırı' kayıtlarının `oran` kadarını Normal yapar.

    Seçilen kayıtlar `seed` ile belirlenir (JSON: tohum, çevrilecek kayıtların
    seçimini de belirler). Girdi dizisini DEĞİŞTİRMEZ, kopya döndürür.
    Dönüş: (yeni_etiketler, çevrilen_kayıt_sayısı)
    """
    y_yeni = y_yerel.copy()
    if oran <= 0:
        return y_yeni, 0
    saldiri_idx = np.where(y_yerel == 1)[0]
    n_cevir = int(round(oran * len(saldiri_idx)))
    rng = np.random.default_rng(seed + 1000)      # bölüştürme rng'sinden bağımsız
    secilen = rng.choice(saldiri_idx, size=n_cevir, replace=False)
    y_yeni[secilen] = 0
    return y_yeni, n_cevir
