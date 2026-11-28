#!/usr/bin/env bash
# Laboratuvar TLS sertifikaları (Aşama C). Özel anahtarlar certs/ altında kalır, TESLİM EDİLMEZ.
#
#   certs/ca.crt / ca.key           -> laboratuvar kök CA'sı (güven zinciri)
#   certs/server.crt / server.key   -> SuperLink sunucu sertifikası (SAN: localhost, 127.0.0.1)
#   certs/yanlis/                   -> FARKLI bir CA'nın imzaladığı sahte sunucu sertifikası
#                                      (negatif test: "güvenilmeyen sertifika reddedilir")
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p certs/yanlis
SAN="subjectAltName=DNS:localhost,IP:127.0.0.1"

uret() {  # $1=klasör  $2=CA adı
  local d=$1 cn=$2
  openssl genrsa -out "$d/ca.key" 4096 2>/dev/null
  openssl req -new -x509 -days 30 -key "$d/ca.key" -out "$d/ca.crt" -subj "/CN=$cn" \
    -addext "basicConstraints=critical,CA:TRUE" -addext "keyUsage=critical,keyCertSign,cRLSign"
  openssl genrsa -out "$d/server.key" 2048 2>/dev/null
  openssl req -new -key "$d/server.key" -out "$d/server.csr" -subj "/CN=localhost"
  printf "%s\nbasicConstraints=CA:FALSE\nextendedKeyUsage=serverAuth\nkeyUsage=digitalSignature,keyEncipherment\n" "$SAN" > "$d/ext.cnf"
  openssl x509 -req -in "$d/server.csr" -CA "$d/ca.crt" -CAkey "$d/ca.key" -CAcreateserial \
    -out "$d/server.crt" -days 30 -extfile "$d/ext.cnf" 2>/dev/null
  rm -f "$d/server.csr" "$d/ext.cnf" "$d/ca.srl"
  chmod 600 "$d"/*.key
}

uret certs "BGT Lab Kok CA"
uret certs/yanlis "SAHTE Kok CA"

openssl verify -CAfile certs/ca.crt certs/server.crt
echo "(beklenen) sahte sertifika gerçek CA ile doğrulanmaz:"
openssl verify -CAfile certs/ca.crt certs/yanlis/server.crt || true
