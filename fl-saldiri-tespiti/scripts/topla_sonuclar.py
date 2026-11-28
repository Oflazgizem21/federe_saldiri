"""results/*/sonuc.json -> deney başına ortalama ± std tablosu (rapor için).

Kullanım:  python scripts/topla_sonuclar.py
Çıktı:     konsol + results/ozet.md + results/ozet.csv
"""
import csv
import json
import re
import statistics as st
from collections import defaultdict
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results"
OLCUTLER = ["accuracy", "precision", "attack_recall", "f1", "fpr"]
gruplar = defaultdict(list)
for f in sorted(R.glob("*_seed*/sonuc.json")):
    ad = re.sub(r"_seed\d+$", "", f.parent.name)
    gruplar[ad].append(json.loads(f.read_text(encoding="utf-8"))["test"])

satirlar = []
for ad, testler in sorted(gruplar.items()):
    satir = {"deney": ad, "n_tohum": len(testler)}
    for o in OLCUTLER:
        v = [t[o] for t in testler]
        satir[o] = f"{st.mean(v):.4f} ± {st.stdev(v):.4f}" if len(v) > 1 else f"{v[0]:.4f}"
    satirlar.append(satir)

basliklar = ["deney", "n_tohum"] + OLCUTLER
md = "| " + " | ".join(basliklar) + " |\n|" + "---|" * len(basliklar) + "\n"
md += "\n".join("| " + " | ".join(str(s[b]) for b in basliklar) + " |" for s in satirlar)
print(md)
(R / "ozet.md").write_text(md + "\n", encoding="utf-8")
with open(R / "ozet.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=basliklar); w.writeheader(); w.writerows(satirlar)
print("\n(n_tohum=1 ise std hesaplanamaz; E3-E6 için 3 tohum gerekir.)")
