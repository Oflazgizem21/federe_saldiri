#!/usr/bin/env bash
# E3-E6 deneylerini 3 tohumla (42,43,44) sırayla çalıştırır = 24 federe koşu (~5 dk/koşu).
# Yarıda kalırsa tekrar çalıştırın: sonucu olan koşular ATLANIR.
# Önce:  scripts/lab_baslat.sh tls
# Savunma yöntemi: SAVUNMA=fedmedian (varsayılan) | fedtrimmedavg
set -uo pipefail
source "$(dirname "$0")/ortam.sh"; cd "$BGT_PROJE"
SAVUNMA=${SAVUNMA:-fedmedian}
SEEDS=${SEEDS:-"42 43 44"}

kos() {  # exp seed dagilim agg flip
  if [ -f "results/${1}_seed${2}/sonuc.json" ]; then echo "atla: $1 seed=$2"; return; fi
  echo ">>> $1 seed=$2 ($3, $4, flip=$5)  $(date +%H:%M:%S)"
  bash scripts/deney_calistir.sh lab-tls "$1" "$2" "$3" "$4" "$5" | tail -n 1
}

for s in $SEEDS; do
  kos E3 $s iid fedavg 0.0
  kos E4 $s noniid fedavg 0.0
  for oran in 0.3 0.6 1.0; do
    p=$(python3 -c "print(int(round($oran*100)))")
    kos E5_p$p $s iid fedavg $oran
    kos E6_p$p $s iid $SAVUNMA $oran
  done
done
python3 scripts/topla_sonuclar.py
