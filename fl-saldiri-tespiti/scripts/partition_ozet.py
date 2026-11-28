"""IID / Non-IID istemci tablosu ve zehirleme sayıları (rapora koymak için).

Kullanım:  python scripts/partition_ozet.py --seed 42
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bgt_fl.config import FLIP_RATES                       # noqa: E402
from bgt_fl.data import bolum_tablosu, bolustur, etiket_cevir, yukle   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--seed", type=int, default=42)
a = ap.parse_args()

_, y_tr, _ = yukle("train")
for dagilim in ("iid", "noniid"):
    print(f"\n== {dagilim.upper()} (seed={a.seed}) ==")
    print(f"{'İstemci':>8} {'Toplam':>8} {'Normal':>8} {'Saldırı':>8} {'Normal oranı':>13}")
    for s in bolum_tablosu(y_tr, dagilim, a.seed):
        print(f"{s['istemci']:>8} {s['toplam']:>8} {s['normal']:>8} {s['saldiri']:>8} {s['normal_orani']:>13}")

print("\n== Zehirleme: İstemci 1 (IID) ==")
y1 = y_tr[bolustur(y_tr, "iid", a.seed)[0]]
for oran in FLIP_RATES:
    y_yeni, n = etiket_cevir(y1, oran, a.seed)
    print(f"oran=%{int(oran*100):<3} çevrilen={n:>5}  sonra: Normal={(y_yeni==0).sum()} Saldırı={(y_yeni==1).sum()}")
