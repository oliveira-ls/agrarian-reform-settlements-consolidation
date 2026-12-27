#!/usr/bin/env python3
"""Joins the municipal TabCad tables, one Parquet per municipality and query in
data/raw/mds_cadunico/tabcad_<UF>_<IBGE>_<query>.parquet, into one Parquet per query in
data/raw/mds_cadunico_municipio/<query>.parquet, losslessly.

Each output row is one cell of one source table, with the columns uf, cod_municipio and
titulo_pagina (the page titles kept as metadata in the source file) added to the source columns
tabela, linha, coluna and texto. Rows are sorted by municipality code and cell position.

Verification, independent of the writer: the output is read back from disk and, for every
municipality, its rows and page title are compared with a fresh read of the source file. Results go
to data/raw/MANIFESTO_PARQUET.tsv. Source files are never deleted.

  python3 scripts/import/consolidar_cadunico_municipio.py
"""
import datetime
import hashlib
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "data" / "raw"
SRC = B / "mds_cadunico"
OUT = B / "mds_cadunico_municipio"
MAN = B / "MANIFESTO_PARQUET.tsv"
PAT = re.compile(r"^tabcad_([A-Z]{2})_(\d{7})_(.+)$")
CELLS = ["tabela", "linha", "coluna", "texto"]
ZSTD = dict(compression="zstd", compression_level=9)


def read_source(path):
    tab = pq.read_table(path)
    titulo = (tab.schema.metadata or {}).get(b"titulo_pagina", b"").decode()
    return tab.select(CELLS).replace_schema_metadata(None), titulo


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def consolidate(query, files):
    """files: sorted list of (uf, cod_municipio, path)."""
    with ThreadPoolExecutor(max_workers=8) as ex:
        parts = list(ex.map(lambda f: read_source(f[2]), files))
    tables = []
    for (uf, cod, _), (tab, titulo) in zip(files, parts):
        n = tab.num_rows
        tables.append(pa.table({"uf": pa.array([uf] * n, pa.string()),
                                "cod_municipio": pa.array([cod] * n, pa.string()),
                                "titulo_pagina": pa.array([titulo] * n, pa.string()),
                                **{c: tab.column(c) for c in CELLS}}))
    out = OUT / f"{query}.parquet"
    pq.write_table(pa.concat_tables(tables), out, **ZSTD)
    return out


def verify(out, files):
    back = pq.read_table(out)
    by_mun = defaultdict(list)
    for r in back.to_pylist():
        by_mun[r["cod_municipio"]].append(r)
    bad = []
    for uf, cod, path in files:
        tab, titulo = read_source(path)
        rows = by_mun.pop(cod, [])
        same = ([(r["tabela"], r["linha"], r["coluna"], r["texto"]) for r in rows]
                == [(r["tabela"], r["linha"], r["coluna"], r["texto"]) for r in tab.to_pylist()]
                and all(r["uf"] == uf and r["titulo_pagina"] == titulo for r in rows) and tab.num_rows > 0)
        if not same:
            bad.append(cod)
    bad += sorted(by_mun)  # municipalities in the output without a source file
    return back.num_rows, back.num_columns, bad


def done():
    if not MAN.exists():
        return set()
    return {l.split("\t")[0] for l in MAN.read_text(encoding="utf-8").splitlines()[1:]
            if l.split("\t")[0].startswith("mds_cadunico_municipio/") and l.split("\t")[7].startswith("ok, ")}


def main():
    groups = defaultdict(list)
    for p in sorted(SRC.glob("tabcad_*.parquet")):
        m = PAT.match(p.stem)
        if m:
            groups[m.group(3)].append((m.group(1), m.group(2), p))
    if not groups:
        sys.exit("nenhuma tabela municipal em data/raw/mds_cadunico")
    OUT.mkdir(exist_ok=True)
    skip = done()
    failed = 0
    for query, files in sorted(groups.items()):
        files.sort(key=lambda f: f[1])
        rel = f"mds_cadunico_municipio/{query}.parquet"
        if rel in skip:
            print(f"ja consolidado: {rel}")
            continue
        out = consolidate(query, files)
        rows, cols, bad = verify(out, files)
        ok = not bad
        det = (f"{len(files)} municipios conferidos um a um contra os arquivos de origem, celulas e titulo da pagina"
               if ok else f"divergentes: {bad[:5]}")
        with open(MAN, "a", encoding="utf-8") as f:
            f.write("\t".join([rel, f"mds_cadunico/tabcad_<UF>_<IBGE>_{query}.parquet", str(rows), str(cols),
                               str(sum(p.stat().st_size for _, _, p in files)), str(out.stat().st_size),
                               sha256(out), ("ok, " if ok else "FALHA, ") + det,
                               datetime.date.today().isoformat()]) + "\n")
        failed += not ok
        print(f"{'ok   ' if ok else 'FALHA'} {rel}: {len(files)} municipios, {rows} linhas, "
              f"{out.stat().st_size / 1e6:.2f} MB", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
