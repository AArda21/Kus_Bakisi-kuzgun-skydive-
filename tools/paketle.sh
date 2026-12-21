#!/bin/bash
# Kullanıcıya verilecek zip. Kullanım: tools/paketle.sh /yol/Kus-Bakisi-PC-vN.zip  (dosya önceden var olmamalı)
set -e
cd "$(dirname "$0")/.."
out=$(realpath -m "$1")
if [ -e "$out" ]; then echo "zaten var: $out"; exit 1; fi
t=$(mktemp -d); d="$t/Kus-Bakisi-PC"; mkdir "$d"
git archive HEAD src tests docs tools README.md pyproject.toml .env.example | tar -x -C "$d"
cp "$d"/tools/paket/* "$d"/
(cd "$t" && zip -qr "$out" Kus-Bakisi-PC -x "*/tools/paket/*" "*/profile.txt" "*/.env")
unzip -l "$out" | tail -1
