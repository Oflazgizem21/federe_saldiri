#!/usr/bin/env bash
# Aşama C: güvenilmeyen/yanlış sunucu sertifikasıyla bağlantının REDDEDİLDİĞİNİ gösterir.
# Sertifika doğrulaması KAPATILMAZ. İki senaryo:
#   A) Sunucu, SAHTE CA'nın imzaladığı sertifikayı sunar; istemci gerçek CA'ya güvenir -> ret
#   B) Gerçek sunucu; istemci yanlış kök CA'yı verir                                    -> ret
set -uo pipefail
source "$(dirname "$0")/ortam.sh"; cd "$BGT_PROJE"
A=logs/auth; mkdir -p $A
L=$A/yanlis_sertifika.log; : > $L

echo "== A) Sahte sertifikalı sunucu (port 8444) ==" | tee -a $L
setsid nohup flower-superlink --port 8444 --ssl-certfile certs/yanlis/server.crt \
  --ssl-keyfile certs/yanlis/server.key --ssl-ca-certfile certs/yanlis/ca.crt \
  --disable-runtime-dependency-installation --database "$BGT_PROJE/logs/state_yanlis.db" \
  > logs/superlink_yanlis.log 2>&1 < /dev/null &
PID=$!; sleep 6
echo "openssl doğrulaması (gerçek CA ile):" | tee -a $L
echo | openssl s_client -connect 127.0.0.1:8444 -CAfile certs/ca.crt -servername localhost 2>&1 \
  | grep -E "Verify return code|verify error" | tee -a $L
timeout 20 flower-supernode --superlink 127.0.0.1:8444 --root-certificates certs/ca.crt \
  --node-config "partition-id=0" --port 9291 --max-retries 2 >> $L 2>&1
echo "SuperNode çıkış kodu: $? (0 değilse reddedildi)" | tee -a $L
kill $PID 2>/dev/null; kill -- -$PID 2>/dev/null

echo "== B) Gerçek sunucu (8443), istemci yanlış kök CA ile ==" | tee -a $L
echo | openssl s_client -connect 127.0.0.1:8443 -CAfile certs/yanlis/ca.crt -servername localhost 2>&1 \
  | grep -E "Verify return code|verify error" | tee -a $L
timeout 20 flower-supernode --superlink 127.0.0.1:8443 --root-certificates certs/yanlis/ca.crt \
  --node-config "partition-id=0" --port 9292 --max-retries 2 >> $L 2>&1
echo "SuperNode çıkış kodu: $? (0 değilse reddedildi)" | tee -a $L
