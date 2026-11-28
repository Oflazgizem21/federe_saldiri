#!/usr/bin/env bash
# Aşama C2: 4 pozitif + 3 negatif kimlik doğrulama testi. Önce:  scripts/lab_baslat.sh tls
# Günlükler logs/auth/ altına yazılır (teslim edilecek kanıtlar; anahtar içermez).
set -uo pipefail
source "$(dirname "$0")/ortam.sh"; cd "$BGT_PROJE"
A=logs/auth; mkdir -p $A

echo "== POZİTİF: 4 yetkili istemci (TLS + özel anahtar) ==" | tee $A/pozitif.log
flwr supernode list lab-tls 2>&1 | tee -a $A/pozitif.log
for i in 1 2 3 4; do echo "-- istemci$i" >> $A/pozitif.log; tail -n 3 logs/supernode${i}_tls.log >> $A/pozitif.log; done

deneme() {  # $1=etiket  $2..=ek bayraklar
  local et=$1; shift
  echo "== NEGATİF $et ==" | tee $A/$et.log
  timeout 20 flower-supernode --superlink 127.0.0.1:8443 --root-certificates certs/ca.crt \
    --node-config "partition-id=0" --port 9290 --max-retries 2 "$@" >> $A/$et.log 2>&1
  echo "çıkış kodu: $? (0 değilse bağlantı reddedildi)" | tee -a $A/$et.log
}

# (i) kayıtsız beşinci istemci
deneme negatif_i_kayitsiz --auth-supernode-private-key keys/istemci5.key

# (ii) yanlış özel anahtar: istemci1'in açık anahtarını sunmaya çalışıp farklı özel anahtar kullanmak.
# NOT (Flower 1.44): açık anahtar özel anahtardan türetilir; sahte anahtar SuperLink'e kayıtsız bir anahtar olarak görünür.
deneme negatif_ii_yanlis_anahtar --auth-supernode-public-key keys/istemci1.pub --auth-supernode-private-key keys/sahte.key

# (iii) yetkisi kaldırılmış istemci: istemci4'ün kaydı silinir, sonra bağlanmayı dener
ID4=$(grep '^istemci4' $A/node_idleri.txt | awk '{print $2}')
echo "== istemci4 (node $ID4) yetkisi kaldırılıyor ==" | tee $A/negatif_iii_yetki_kaldirilmis.log
flwr supernode unregister "$ID4" lab-tls 2>&1 | tee -a $A/negatif_iii_yetki_kaldirilmis.log
[ -f logs/pid/supernode4 ] && kill "$(cat logs/pid/supernode4)" 2>/dev/null; sleep 2
deneme negatif_iii_yetki_kaldirilmis_baglanti --auth-supernode-private-key keys/istemci4.key

echo; echo "SuperLink tarafı (reddedilen girişimler):"
grep -E "ApiError|412|401|403" logs/superlink_tls.log | cut -c1-160 | tail -8 | tee $A/superlink_reddedilenler.log
echo; echo "Not: (iii) sonrası istemci4 yetkisizdir; yeniden denemek için scripts/lab_baslat.sh tls"
