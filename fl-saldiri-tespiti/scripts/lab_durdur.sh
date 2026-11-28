#!/usr/bin/env bash
# lab_baslat.sh ile başlatılan tüm süreçleri kapatır.
source "$(dirname "$0")/ortam.sh"; cd "$BGT_PROJE"
for f in logs/pid/*; do
  [ -f "$f" ] || continue
  kill "$(cat "$f")" 2>/dev/null && echo "durduruldu: $(basename "$f")"
  rm -f "$f"
done
