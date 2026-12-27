#!/usr/bin/env python3
"""Downloads the ANEEL Base de Dados Geografica da Distribuidora (BDGD), open data under ODbL,
into data/raw/aneel_bdgd/, one zipped File Geodatabase per distribution company.

Selection rule: the catalogue of the ANEEL open data portal (ArcGIS Hub search API, query BDGD)
lists one geodatabase per company and reference date. For each company code the latest reference
date is kept when it is 2022 or later. Companies whose latest version is older are discontinued
series and are only listed in the log.

Integrity: each file is written as .part, checked against the catalogue size and by a full CRC
pass of the zip, and only then renamed. Size, sha256 and date go to data/raw/MANIFESTO.tsv.
Files already in the manifest are skipped, so the script resumes after an interruption.

Usage:
  python3 scripts/import/baixar_bdgd.py            # download
  python3 scripts/import/baixar_bdgd.py --simular  # list the selection only
"""
import argparse
import datetime
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "data" / "raw"
OUT = B / "aneel_bdgd"
MAN = B / "MANIFESTO.tsv"
SEARCH = ("https://dadosabertos-aneel.opendata.arcgis.com/api/search/v1/collections/all/items"
          "?q=BDGD&limit=100&startindex={}")
DATA = "https://www.arcgis.com/sharing/rest/content/items/{}/data"
TITLE = re.compile(r"^(.+)_(\d+)_(\d{4})-(\d{2})-(\d{2})_")
MIN_YEAR = 2022


def catalogue():
    items = []
    for start in range(1, 5000, 100):
        with urllib.request.urlopen(SEARCH.format(start), timeout=120) as r:
            feats = json.load(r).get("features", [])
        items += [f["properties"] | {"id": f.get("id")} for f in feats]
        if len(feats) < 100:
            return items
    return items


def select(items):
    latest = {}
    for it in items:
        m = TITLE.match(it.get("title", ""))
        if it.get("type") != "File Geodatabase" or not m:
            continue
        code, date = m.group(2), m.group(3) + m.group(4) + m.group(5)
        if code not in latest or date > latest[code][0]:
            latest[code] = (date, it)
    keep = sorted((it for d, it in latest.values() if int(d[:4]) >= MIN_YEAR), key=lambda i: i.get("size") or 0)
    old = sorted(it["title"] for d, it in latest.values() if int(d[:4]) < MIN_YEAR)
    return keep, old


def manifest_paths():
    if not MAN.exists():
        return set()
    return {l.split("\t")[0] for l in MAN.read_text(encoding="utf-8").splitlines()[1:]}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(item, dest):
    part = dest.with_name(".part_" + dest.name)
    for attempt in range(3):
        part.unlink(missing_ok=True)
        proc = subprocess.run(["curl", "-sSL", "--fail", "--connect-timeout", "30", "--max-time", "7200",
                               "-o", str(part), DATA.format(item["id"])], capture_output=True)
        size_ok = part.exists() and part.stat().st_size == item.get("size")
        if proc.returncode == 0 and size_ok:
            try:
                with zipfile.ZipFile(part) as z:
                    if z.testzip() is None:
                        part.rename(dest)
                        return True
            except zipfile.BadZipFile:
                pass
        print(f"  aviso: tentativa {attempt + 1} falhou em {dest.name} "
              f"(curl={proc.returncode}, tamanho_ok={size_ok})", file=sys.stderr, flush=True)
        time.sleep(60 * (attempt + 1))
    part.unlink(missing_ok=True)
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--simular", action="store_true")
    args = ap.parse_args()

    items = catalogue()
    keep, old = select(items)
    total = sum(i.get("size") or 0 for i in keep)
    print(f"catalogo: {len(items)} itens | selecionadas: {len(keep)} distribuidoras, {total / 1e9:.1f} GB "
          f"| series descontinuadas (ultima versao antes de {MIN_YEAR}): {len(old)}", flush=True)
    for t in old:
        print(f"  descontinuada: {t}", flush=True)
    if args.simular:
        for it in keep:
            print(f"  {it['title']} | {(it.get('size') or 0) / 1e6:.1f} MB")
        return

    OUT.mkdir(parents=True, exist_ok=True)
    today = datetime.date.today().isoformat()
    (OUT / f"catalogo_bdgd_{today}.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    done = manifest_paths()
    ok = failed = skipped = 0
    for it in keep:
        dest = OUT / it["name"]
        rel = str(dest.relative_to(B))
        if rel in done:
            skipped += 1
            continue
        t0 = time.monotonic()
        if not fetch(it, dest):
            failed += 1
            print(f"falha: {rel}", flush=True)
            continue
        with open(MAN, "a", encoding="utf-8") as f:
            f.write("\t".join([rel, DATA.format(it["id"]), str(dest.stat().st_size), sha256(dest), today]) + "\n")
        ok += 1
        print(f"ok: {rel} ({dest.stat().st_size / 1e6:.1f} MB, {time.monotonic() - t0:.0f} s)", flush=True)
        time.sleep(2)
    print(f"baixados={ok} existentes={skipped} falhas={failed}", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
