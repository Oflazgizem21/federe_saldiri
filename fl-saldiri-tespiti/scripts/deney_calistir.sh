#!/usr/bin/env bash
# Tek bir federe deneyi başlatır; results/<exp>_seed<seed>/sonuc.json oluşana kadar bekler.
# (`flwr list` durumu geç güncellendiği için bitişi sonuç dosyasından anlıyoruz.)
#
# Kullanım: scripts/deney_calistir.sh <baglanti> <exp-name> <seed> <dagilim> <aggregator> <flip-rate>
#   scripts/deney_calistir.sh lab-tls E3 42 iid fedavg 0.0
#   scripts/deney_calistir.sh lab-tls E4 42 noniid fedavg 0.0
#   scripts/deney_calistir.sh lab-tls E5_p30 42 iid fedavg 0.3
#   scripts/deney_calistir.sh lab-tls E6_p30 42 iid fedmedian 0.3
#   scripts/deney_calistir.sh lab-insecure E2 42 iid fedavg 0.0     (yalnızca izole lab)
set -euo pipefail
source "$(dirname "$0")/ortam.sh"; cd "$BGT_PROJE"
BAGLANTI=${1:?baglanti}; EXP=${2:?exp-name}; SEED=${3:?seed}
DAGILIM=${4:?dagilim}; AGG=${5:?aggregator}; FLIP=${6:?flip-rate}
SONUC="results/${EXP}_seed${SEED}/sonuc.json"
rm -f "$SONUC"
flwr run . "$BAGLANTI" -c "exp-name=\"$EXP\" seed=$SEED dagilim=\"$DAGILIM\" aggregator=\"$AGG\" flip-rate=$FLIP"
for _ in $(seq 1 180); do
  [ -f "$SONUC" ] && { echo "TAMAM: $SONUC"; exit 0; }
  sleep 5
done
echo "ZAMAN AŞIMI: $SONUC oluşmadı. 'flwr log <run-id>' ile bakın." >&2; exit 1
