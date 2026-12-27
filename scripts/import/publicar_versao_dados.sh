#!/usr/bin/env bash
# Publishes the data files of data/raw/ as assets of a data version (GitHub release), as a draft.
# Asset names are <source>__<file>, built by hard links inside data/raw/ (no extra disk space).
# Resumable: assets already uploaded are skipped. The draft is made public only after the PR
# with the manifests and documentation is merged:
#   gh release edit <tag> -R projeto-ifes-incra-dd/frente-pesquisa-ted-incra --target main --draft=false
# Versions are incremental: pass the source folders this version adds or replaces, as listed in
# data/raw/VERSOES.tsv. Without folders, every data file under data/raw/ is published. Files already
# published in an earlier version of VERSOES.tsv are left out, so a folder shared by two versions is not
# uploaded twice.
# Usage: bash scripts/import/publicar_versao_dados.sh vX.Y-dados [folder ...]   (needs gh with write access)
set -euo pipefail
shopt -s nullglob

TAG=${1:?usage: publicar_versao_dados.sh vX.Y-dados [folder ...]}
shift
DIRS=("$@")
REPO=projeto-ifes-incra-dd/frente-pesquisa-ted-incra
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
B="$ROOT/data/raw"
A="$B/.anexos_$TAG"
mkdir -p "$A"

# GitHub strips accents from asset names, so names are compared without accents
fold() {
  if [[ $1 == *[![:ascii:]]* ]]; then
    python3 -c 'import sys, unicodedata; print(unicodedata.normalize("NFKD", sys.argv[1]).encode("ascii", "ignore").decode())' "$1"
  else
    printf '%s\n' "$1"
  fi
}

# assets of the versions listed before this one in VERSOES.tsv
earlier=$(awk -F'\t' -v t="$TAG" 'NR > 1 && $1 == t {exit} NR > 1 {print $1}' "$B/VERSOES.tsv" |
  while read -r v; do gh release view "$v" -R "$REPO" --json assets --jq '.assets[].name' </dev/null; done)

# flat asset names, GitHub releases have no folders
(cd "$B" && find "${DIRS[@]:-.}" -mindepth 1 -type f \( -name '*.parquet' -o -name '*.pbf' -o -name '*.pdf' \) -not -path './.*' -print0) |
  while IFS= read -r -d '' f; do
    f=${f#./}
    n="${f%%/*}__${f#*/}"
    grep -qxF "$(fold "$n")" <<<"$earlier" && continue
    ln -f "$B/$f" "$A/$n"
  done

big=$(find "$A" -type f -size +2047M)
if [ -n "$big" ]; then echo "acima do limite de 2 GiB por anexo:"; echo "$big"; exit 1; fi

if ! gh release view "$TAG" -R "$REPO" >/dev/null 2>&1; then
  gh release create "$TAG" -R "$REPO" --draft --title "Base pública $TAG" \
    --notes "Arquivos de dados da versão $TAG. Publicação e consumo em data/README.md, catálogo em data/raw/README.md."
fi

existing=$(gh release view "$TAG" -R "$REPO" --json assets --jq '.assets[] | select(.state=="uploaded") | .name')

for f in "$A"/*; do
  n=$(basename "$f")
  grep -qxF "$(fold "$n")" <<<"$existing" && continue
  if timeout 3600 gh release upload "$TAG" "$f" -R "$REPO" --clobber </dev/null >/dev/null 2>&1; then
    echo "ok $n"
  else
    echo "FALHA $n"
  fi
done

local_n=$(find "$A" -type f | wc -l)
remote_n=$(gh release view "$TAG" -R "$REPO" --json assets --jq '[.assets[] | select(.state=="uploaded")] | length')
echo "anexos locais: $local_n | anexos na versão: $remote_n"
if [ "$local_n" -eq "$remote_n" ]; then rm -r "$A"; else echo "rode de novo para retomar"; exit 1; fi
