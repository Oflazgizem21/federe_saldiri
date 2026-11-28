"""MLP modeli (39-64-32-1), eğitim ve değerlendirme yardımcıları.

Merkezi (E1) ve federe (E2-E6) deneyler AYNI fonksiyonları kullanır.
"""
from __future__ import annotations

import random
import time

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from .config import BATCH_SIZE, INPUT_DIM, LR


def tohum_ayarla(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def model_olustur(seed: int | None = None) -> nn.Module:
    """39 -> 64 -> 32 -> 1 (ReLU, çıkışta tek logit). seed verilirse başlangıç ağırlıkları sabitlenir."""
    if seed is not None:
        torch.manual_seed(seed)
    return nn.Sequential(
        nn.Linear(INPUT_DIM, 64), nn.ReLU(),
        nn.Linear(64, 32), nn.ReLU(),
        nn.Linear(32, 1),
    )


def _loader(X: np.ndarray, y: np.ndarray, batch_size: int, shuffle: bool, seed: int) -> DataLoader:
    ds = TensorDataset(torch.from_numpy(X), torch.from_numpy(y).unsqueeze(1))
    g = torch.Generator().manual_seed(seed)
    return DataLoader(ds, batch_size=batch_size, shuffle=shuffle, generator=g)


def egit(model: nn.Module, X: np.ndarray, y: np.ndarray, epochs: int, seed: int,
         lr: float = LR, batch_size: int = BATCH_SIZE,
         epoch_sonrasi=None) -> list[float]:
    """Adam + BCEWithLogitsLoss ile `epochs` epoch eğitir. Dönüş: epoch başına ortalama eğitim kaybı.

    epoch_sonrasi(epoch_no, ort_kayip): isteğe bağlı geri çağrı (ör. her epoch val izleme için).
    NOT: Adam durumu her çağrıda sıfırlanır (federe turlarda istemci her tur yeni optimizer kurar).
    """
    model.train()
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    kayip_fn = nn.BCEWithLogitsLoss()
    loader = _loader(X, y, batch_size, shuffle=True, seed=seed)
    kayiplar = []
    for ep in range(1, epochs + 1):
        toplam, n = 0.0, 0
        for xb, yb in loader:
            opt.zero_grad()
            kayip = kayip_fn(model(xb), yb)
            kayip.backward()
            opt.step()
            toplam += kayip.item() * len(xb)
            n += len(xb)
        kayiplar.append(toplam / n)
        if epoch_sonrasi:
            epoch_sonrasi(ep, kayiplar[-1])
    return kayiplar


@torch.no_grad()
def degerlendir(model: nn.Module, X: np.ndarray, y: np.ndarray) -> dict:
    """Pozitif sınıf = Saldırı(1). Karar kuralı: sigmoid(logit) >= 0.5."""
    model.eval()
    logit = model(torch.from_numpy(X))
    yt = torch.from_numpy(y).unsqueeze(1)
    kayip = nn.BCEWithLogitsLoss()(logit, yt).item()
    tahmin = (torch.sigmoid(logit) >= 0.5).squeeze(1).numpy().astype(int)
    return metrikler(y.astype(int), tahmin) | {"loss": kayip}


def metrikler(y_gercek: np.ndarray, y_tahmin: np.ndarray) -> dict:
    tp = int(((y_gercek == 1) & (y_tahmin == 1)).sum())
    tn = int(((y_gercek == 0) & (y_tahmin == 0)).sum())
    fp = int(((y_gercek == 0) & (y_tahmin == 1)).sum())
    fn = int(((y_gercek == 1) & (y_tahmin == 0)).sum())
    bol = lambda a, b: a / b if b else 0.0      # noqa: E731
    precision = bol(tp, tp + fp)
    recall = bol(tp, tp + fn)                   # Attack Recall
    return {
        "accuracy": bol(tp + tn, tp + tn + fp + fn),
        "precision": precision,
        "attack_recall": recall,
        "f1": bol(2 * precision * recall, precision + recall),
        "fpr": bol(fp, fp + tn),                # gerçek Normal'lerin yanlışlıkla Saldırı sayılma oranı
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,  # karışıklık matrisi: [[tn, fp], [fn, tp]]
    }


def zamanla(fn, *a, **k):
    """Fonksiyonu çalıştırıp (sonuç, saniye) döndürür (toplam eğitim süresi için)."""
    t0 = time.perf_counter()
    sonuc = fn(*a, **k)
    return sonuc, time.perf_counter() - t0
