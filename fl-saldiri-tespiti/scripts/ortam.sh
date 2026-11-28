#!/usr/bin/env bash
# Diğer betikler tarafından `source` edilir: ortam değişkenleri + Flower bağlantı ayarları.
# Flower ayar klasörü proje içinde (.flwr_home) tutulur; ~/.flwr dosyalarınıza dokunulmaz.
BGT_PROJE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export BGT_PROJE
export FLWR_HOME="$BGT_PROJE/.flwr_home"
mkdir -p "$FLWR_HOME" "$BGT_PROJE/logs/auth" "$BGT_PROJE/logs/pid" "$BGT_PROJE/results"
cat > "$FLWR_HOME/config.toml" <<TOML
[superlink]
default = "lab-tls"

# Şifresiz (YALNIZCA E2 / izole laboratuvar karşılaştırması)
[superlink.lab-insecure]
address = "127.0.0.1:8000"
insecure = true

# TLS (E3-E6). Sunucu sertifikası kök CA ile doğrulanır.
[superlink.lab-tls]
address = "127.0.0.1:8443"
root-certificates = "$BGT_PROJE/certs/ca.crt"
TOML
