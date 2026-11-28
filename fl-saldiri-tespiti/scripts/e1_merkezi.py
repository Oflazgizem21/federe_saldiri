"""E1 — Aşama A: Merkezi MLP eğitimi (Adam, lr 1e-3, batch 128, 10 epoch).

Kaydedilenler (results/E1_seed<seed>/):
  model.pt            -> model ağırlıkları
  sonuc.json          -> epoch başına eğitim/val kaybı, toplam süre, test ölçütleri, karışıklık matrisi
  karisiklik.png      -> karışıklık matrisi grafiği
  egitim_egrisi.png   -> epoch başına eğitim ve doğrulama kaybı

Kullanım:  python scripts/e1_merkezi.py --seed 42
"""
import argparse
import json
import platform
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib                                   # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                     # noqa: E402
import numpy as np                                  # noqa: E402
import torch                                        # noqa: E402

from bgt_fl.config import CENTRAL_EPOCHS, SONUC_KLASORU   # noqa: E402
from bgt_fl.data import yukle                              # noqa: E402
from bgt_fl.model import degerlendir, egit, model_olustur, tohum_ayarla, zamanla   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=42)
a = ap.parse_args()

tohum_ayarla(a.seed)
X_tr, y_tr, _ = yukle("train")
X_va, y_va, _ = yukle("val")
X_te, y_te, _ = yukle("test")

model = model_olustur(a.seed)
val_kayip = []


def izle(ep, ort_kayip):
    """Her epoch sonunda doğrulama kümesiyle izleme (TEST'e bakılmaz)."""
    v = degerlendir(model, X_va, y_va)
    model.train()
    val_kayip.append(v["loss"])
    print(f"epoch {ep:2d}/{CENTRAL_EPOCHS}  train_loss={ort_kayip:.4f}  val_loss={v['loss']:.4f}  val_acc={v['accuracy']:.4f}")


egitim_kayip, sure = zamanla(egit, model, X_tr, y_tr, CENTRAL_EPOCHS, a.seed, epoch_sonrasi=izle)
test = degerlendir(model, X_te, y_te)      # test yalnızca BİR kez, en sonda
print("\nTEST:", {k: round(v, 4) if isinstance(v, float) else v for k, v in test.items()})

out = SONUC_KLASORU / f"E1_seed{a.seed}"
out.mkdir(parents=True, exist_ok=True)
torch.save(model.state_dict(), out / "model.pt")
(out / "sonuc.json").write_text(json.dumps({
    "deney": "E1", "seed": a.seed, "egitim_suresi_sn": sure,
    "egitim_kaybi_epoch": egitim_kayip, "val_kaybi_epoch": val_kayip, "test": test,
    "ortam": {"python": platform.python_version(), "torch": torch.__version__,
              "numpy": np.__version__, "platform": platform.platform(),
              "cihaz": "cpu"},
}, indent=2, ensure_ascii=False), encoding="utf-8")

# Karışıklık matrisi
cm = np.array([[test["tn"], test["fp"]], [test["fn"], test["tp"]]])
fig, ax = plt.subplots(figsize=(4, 3.6))
ax.imshow(cm, cmap="Blues")
for i in range(2):
    for j in range(2):
        ax.text(j, i, cm[i, j], ha="center", va="center", color="black")
ax.set_xticks([0, 1], ["Normal", "Saldırı"]); ax.set_yticks([0, 1], ["Normal", "Saldırı"])
ax.set_xlabel("Tahmin"); ax.set_ylabel("Gerçek"); ax.set_title("E1 karışıklık matrisi (test)")
fig.tight_layout(); fig.savefig(out / "karisiklik.png", dpi=150); plt.close(fig)

# Öğrenme eğrisi
fig, ax = plt.subplots(figsize=(5, 3.4))
ax.plot(range(1, len(egitim_kayip) + 1), egitim_kayip, marker="o", label="eğitim")
ax.plot(range(1, len(val_kayip) + 1), val_kayip, marker="s", label="doğrulama")
ax.set_xlabel("epoch"); ax.set_ylabel("BCE kaybı"); ax.legend(); ax.set_title("E1 öğrenme eğrisi")
fig.tight_layout(); fig.savefig(out / "egitim_egrisi.png", dpi=150); plt.close(fig)
print(f"\nSüre: {sure:.1f} sn  ->  {out}")
