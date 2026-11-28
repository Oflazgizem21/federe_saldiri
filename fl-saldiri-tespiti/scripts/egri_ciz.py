"""Tur bazlı öğrenme eğrileri (sunucu tarafı DOĞRULAMA kümesi) ve test karışıklık matrisi.

Kullanım:  python scripts/egri_ciz.py E3 E5_p30 E6_p30 --seed 42
Çıktı:     results/egri_<deneyler>_seed<seed>.png  ve  results/karisiklik_<deney>_seed<seed>.png
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

R = Path(__file__).resolve().parents[1] / "results"
ap = argparse.ArgumentParser()
ap.add_argument("deneyler", nargs="+")
ap.add_argument("--seed", type=int, default=42)
a = ap.parse_args()

veri = {d: json.loads((R / f"{d}_seed{a.seed}" / "sonuc.json").read_text(encoding="utf-8")) for d in a.deneyler}

fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
for d, r in veri.items():
    t = [x["tur"] for x in r["turlar"]]
    for k, (anahtar, baslik) in enumerate([("loss", "Doğrulama kaybı"), ("accuracy", "Doğrulama doğruluğu"),
                                           ("attack_recall", "Doğrulama Attack Recall")]):
        ax[k].plot(t, [x["val"][anahtar] for x in r["turlar"]], marker="o", ms=3, label=d)
        ax[k].set_title(baslik); ax[k].set_xlabel("tur")
ax[0].legend()
fig.tight_layout()
fig.savefig(R / f"egri_{'_'.join(a.deneyler)}_seed{a.seed}.png", dpi=150); plt.close(fig)

for d, r in veri.items():
    t = r["test"]; cm = np.array([[t["tn"], t["fp"]], [t["fn"], t["tp"]]])
    f2, ax2 = plt.subplots(figsize=(3.8, 3.4)); ax2.imshow(cm, cmap="Blues")
    for i in range(2):
        for j in range(2):
            ax2.text(j, i, cm[i, j], ha="center", va="center")
    ax2.set_xticks([0, 1], ["Normal", "Saldırı"]); ax2.set_yticks([0, 1], ["Normal", "Saldırı"])
    ax2.set_xlabel("Tahmin"); ax2.set_ylabel("Gerçek"); ax2.set_title(f"{d} (test, seed {a.seed})")
    f2.tight_layout(); f2.savefig(R / f"karisiklik_{d}_seed{a.seed}.png", dpi=150); plt.close(f2)
print("grafikler results/ altına yazıldı")
