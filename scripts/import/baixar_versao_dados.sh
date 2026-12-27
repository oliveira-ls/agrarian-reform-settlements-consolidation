#!/usr/bin/env bash
# Downloads a data version and restores data/raw/<source>/<file>. Versions are incremental: each release
# holds only what it adds (see data/raw/VERSOES.tsv), so a version is downloaded together with all earlier ones.
# Release assets are named <source>__<file>. Every file is checked against the sha256 in
# data/raw/MANIFESTO_PARQUET.tsv (Parquet) or data/raw/MANIFESTO.tsv (files kept in original format).
# GitHub strips accents from asset names, so those files get their manifest name back before the check.
# Usage: bash scripts/import/baixar_versao_dados.sh [tag] [pattern]
#   tag defaults to the latest version in data/raw/VERSOES.tsv; pattern is a glob on asset names,
#   e.g. 'ibge_cnefe2022__32_*'
#   (asset names have no accents). Needs gh logged in with an account of the organization.
set -euo pipefail
shopt -s nullglob

REPO=projeto-ifes-incra-dd/frente-pesquisa-ted-incra
ROOT=$(cd "$(dirname "$0")/../.." && pwd)
B="$ROOT/data/raw"
mapfile -t VERSOES < <(tail -n +2 "$B/VERSOES.tsv" | cut -f1)
TAG=${1:-${VERSOES[-1]}}
PAT=${2:-}
printf '%s\n' "${VERSOES[@]}" | grep -qxF "$TAG" || { echo "versao desconhecida: $TAG"; exit 1; }

for V in "${VERSOES[@]}"; do
  TMP="$B/.release_$V"
  mkdir -p "$TMP"
  echo "baixando $V"
  gh release download "$V" -R "$REPO" -D "$TMP" --skip-existing ${PAT:+--pattern "$PAT"} || true
  for f in "$TMP"/*__*; do
    n=$(basename "$f")
    mkdir -p "$B/${n%%__*}"
    mv -f "$f" "$B/${n%%__*}/${n#*__}"
  done
  rmdir "$TMP"
  [ "$V" = "$TAG" ] && break
done

python3 - "$B" <<'PY'
import csv, hashlib, sys, unicodedata
from pathlib import Path

b = Path(sys.argv[1])
expected = {}
for name, key, col in (("MANIFESTO.tsv", "arquivo", "sha256"), ("MANIFESTO_PARQUET.tsv", "arquivo_parquet", "sha256_parquet")):
    with open(b / name, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            expected[row[key]] = row[col]

# GitHub strips accents from asset names: restore the manifest name of each such file
def fold(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()

by_fold = {}
for k in expected:
    by_fold.setdefault(fold(k), []).append(k)
for p in [p for p in b.rglob("*") if p.is_file()]:
    rel = str(p.relative_to(b))
    if rel not in expected and len(by_fold.get(rel, [])) == 1:
        p.rename(b / by_fold[rel][0])

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

files = sorted(p for p in b.rglob("*") if p.is_file() and p.suffix in {".parquet", ".pbf", ".pdf"})
bad = [str(p.relative_to(b)) for p in files if expected.get(str(p.relative_to(b))) != sha256(p)]
print(f"conferidos: {len(files)} | divergentes ou fora do manifesto: {len(bad)}")
for p in bad:
    print("  ", p)
sys.exit(1 if bad else 0)
PY
