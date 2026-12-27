#!/usr/bin/env bash
# Download the open XML collection of Section 1 of the Federal Official Gazette (DOU) from 2002 to 2026, published by
# Imprensa Nacional, into data/raw/imprensa_nacional_dou/, as listed in data/raw/MANIFESTO_DOU.tsv (298 files, about
# 25.4 GB). Each file is checked against the size and SHA-256 of the manifest. Files already present with the right
# checksum are skipped, so the script can be run again after an interruption. The collection feeds the broad
# extraction of Article 3 (scripts/analysis/artigo_03/dou/extrai_dou_amplo.py).
#
# Usage: bash scripts/import/baixar_dou.sh [RAW_DIR]
set -euo pipefail
R=${1:-data/raw}
M=data/raw/MANIFESTO_DOU.tsv
falhas=0
while IFS=$'\t' read -r arquivo url bytes sha _; do
  [ "$arquivo" = "arquivo" ] && continue
  destino="$R/$arquivo"
  if [ -f "$destino" ] && [ "$(sha256sum "$destino" | cut -d' ' -f1)" = "$sha" ]; then
    continue
  fi
  mkdir -p "$(dirname "$destino")"
  if ! curl -sSL --fail --http1.1 --connect-timeout 30 --max-time 1800 --retry 3 -o "$destino.part" "$url" </dev/null; then
    echo "falha no download: $arquivo" >&2; rm -f "$destino.part"; falhas=$((falhas + 1)); continue
  fi
  if [ "$(stat -c %s "$destino.part")" != "$bytes" ] || [ "$(sha256sum "$destino.part" | cut -d' ' -f1)" != "$sha" ]; then
    echo "tamanho ou sha256 diferente do manifesto: $arquivo" >&2; rm -f "$destino.part"; falhas=$((falhas + 1)); continue
  fi
  mv "$destino.part" "$destino"
  echo "ok: $arquivo"
done < "$M"
[ "$falhas" -eq 0 ] || { echo "$falhas arquivos com falha, rode de novo" >&2; exit 1; }
echo "coleção do DOU completa em $R/imprensa_nacional_dou"
