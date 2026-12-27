#!/usr/bin/env bash
# Download layers of the GeoOne/incra-brasil mirror (Hugging Face) at a pinned commit, verify sha256 against
# the layer index and write MANIFESTO.tsv. The mirror redistributes the INCRA SIGEF/SNCI/settlement shapefiles
# as 1x1 degree FlatGeobuf tiles (EPSG:4674). Records without geometry (sem_geometria/) are listed in the index
# but not published in the mirror, so they are not downloaded.
#
# Usage: bash scripts/baixar_sigef_geoone.sh DESTINO REVISAO CAMADA [CAMADA ...]
# Example: bash scripts/import/baixar_sigef_geoone.sh data/raw/sigef_geoone 29b840210b124e0d5294c8d7024bedcd956a83b2 \
#            sigef_publico sigef_privado parcela_geo_sem_titulacao assentamentos
# The SIGEF, SNCI and untitled parcel layers carry names of people: keep them under data/raw/ (outside git) and read
# them only through the analysis scripts, which drop name and professional columns.
set -euo pipefail

DEST=$1; REV=$2; shift 2
BASE="https://huggingface.co/datasets/GeoOne/incra-brasil/resolve/$REV"
mkdir -p "$DEST/metadados/indices"
chmod 700 "$DEST"

get() {  # get RELATIVE_PATH OUTPUT
  mkdir -p "$(dirname "$2")"
  timeout 300 curl -s -L --fail --retry 3 --connect-timeout 15 --max-time 280 -o "$2" "$BASE/$1"
}
export -f get; export BASE

get README.md "$DEST/metadados/README.md"
get catalogo.json "$DEST/metadados/catalogo.json"
get verificacao.json "$DEST/metadados/verificacao.json"
for c in sigef_privado sigef_publico snci_privado snci_publico assentamentos quilombolas parcela_geo_sem_titulacao faixa_dominio_dnit; do
  get "indices/$c.json" "$DEST/metadados/indices/$c.json"
done

LISTA=$(mktemp)
for c in "$@"; do
  python3 - "$DEST/metadados/indices/$c.json" "$c" >> "$LISTA" <<'EOF'
import json, sys
i = json.load(open(sys.argv[1]))
for a in i["arquivos"]:
    print(a["arquivo"], a["sha256"], sys.argv[2])
EOF
done

awk '{print $3 "/" $1 "\t" $1}' "$LISTA" | xargs -P 8 -L 1 bash -c 'get "$1" "'"$DEST"'/$0" || echo "FALHOU $1" >&2'

cd "$DEST"
awk '{print $2 "  " $3 "/" $1}' "$LISTA" | sha256sum -c --quiet
{
  printf 'arquivo\torigem\tbytes\tsha256\n'
  while read -r arq sha cam; do
    printf '%s\t%s\t%s\t%s\n' "$cam/$arq" "$BASE/$arq" "$(stat -c %s "$cam/$arq")" "$sha"
  done < "$LISTA"
} > MANIFESTO.tsv
rm -f "$LISTA"
echo "ok: $(($(wc -l < MANIFESTO.tsv) - 1)) arquivos, revisao $REV"
