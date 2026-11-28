#!/usr/bin/env bash
# Laboratuvar yığınını başlatır: 1 SuperLink + 4 SuperNode (AYRI süreçler).
#
#   scripts/lab_baslat.sh insecure   -> şifresiz (YALNIZCA izole lab, E2 için; port 8000)
#   scripts/lab_baslat.sh tls        -> TLS + SuperNode kimlik doğrulama (E3-E6; port 8443)
#
# Sonra:  scripts/deney_calistir.sh lab-tls E3 42 iid fedavg 0.0
set -euo pipefail
source "$(dirname "$0")/ortam.sh"; cd "$BGT_PROJE"
MOD=${1:?kullanım: lab_baslat.sh insecure|tls}

bekle() {   # $1=url  $2..=curl argümanları
  local url=$1; shift
  for _ in $(seq 1 60); do curl -s -o /dev/null "$@" "$url" && return 0; sleep 0.5; done
  echo "HATA: $url açılmadı (logs/ klasörüne bakın)" >&2; return 1
}
baslat() {  # $1=ad  $2=log  geri kalan=komut
  local ad=$1 log=$2; shift 2
  setsid nohup "$@" > "$log" 2>&1 < /dev/null &
  echo $! > "logs/pid/$ad"
}

if [ "$MOD" = "insecure" ]; then
  rm -f logs/state_insecure.db
  baslat superlink_insecure logs/superlink_insecure.log flower-superlink --insecure \
      --disable-runtime-dependency-installation --database "$BGT_PROJE/logs/state_insecure.db"
  bekle http://127.0.0.1:8000/
  for i in 1 2 3 4; do
    baslat supernode_insecure$i logs/supernode${i}_insecure.log flower-supernode --insecure \
        --superlink 127.0.0.1:8000 --node-config "partition-id=$((i-1))" --port $((9094+i))
  done
  sleep 6
  echo "Şifresiz yığın hazır (bağlantı adı: lab-insecure — SADECE izole lab / E2)."

elif [ "$MOD" = "tls" ]; then
  [ -f certs/ca.crt ] || bash scripts/sertifika_uret.sh
  [ -f keys/istemci1.key ] || python3 scripts/anahtar_uret.py
  rm -f logs/state_tls.db logs/auth/node_idleri.txt
  baslat superlink_tls logs/superlink_tls.log flower-superlink --port 8443 \
      --ssl-certfile certs/server.crt --ssl-keyfile certs/server.key --ssl-ca-certfile certs/ca.crt \
      --enable-supernode-auth --disable-runtime-dependency-installation \
      --database "$BGT_PROJE/logs/state_tls.db"
  bekle https://127.0.0.1:8443/ --cacert certs/ca.crt
  for i in 1 2 3 4; do      # yalnızca bu 4 açık anahtar yetkilidir
    cikti=$(flwr supernode register "keys/istemci$i.pub" lab-tls --name "istemci$i" 2>&1)
    echo "$cikti" | tail -1
    echo "$cikti" | grep -oE "SuperNode [0-9]+" | awk -v n="istemci$i" '{print n, $2}' >> logs/auth/node_idleri.txt
  done
  for i in 1 2 3 4; do
    baslat supernode$i logs/supernode${i}_tls.log flower-supernode --superlink 127.0.0.1:8443 \
        --root-certificates certs/ca.crt --auth-supernode-private-key "keys/istemci$i.key" \
        --node-config "partition-id=$((i-1))" --port $((9194+i))
  done
  sleep 8
  flwr supernode list lab-tls 2>&1 | tee logs/auth/dugum_listesi_pozitif.log | grep -cE "online" \
    | xargs echo "online SuperNode sayısı (beklenen 4):"
else
  echo "mod: insecure | tls" >&2; exit 1
fi
