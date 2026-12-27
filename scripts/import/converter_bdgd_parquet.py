#!/usr/bin/env python3
"""Converts the ANEEL BDGD geodatabases in data/raw/aneel_bdgd/*.gdb.zip to Parquet, one table
per layer with all distribution companies, losslessly, and verifies every company and layer.

Conversion: DuckDB (spatial extension, GDAL OpenFileGDB driver) reads each layer of each geodatabase
inside its zip, adds the column bdgd_arquivo with the geodatabase name and unions the companies by
column name (the BDGD model is the same for all of them; columns absent in a version come as null).
Geometry layers are written as GeoParquet in EPSG:4674. Tables above about 1.7 GB are split into
<LAYER>_parteNN.parquet, so each file stays under the 2 GiB limit of a GitHub release asset.

Verification, independent of the writer: each layer of each geodatabase is read again by pyogrio,
with the feature ids, and compared with the rows of that geodatabase in the Parquet files by row
count, by a hash over every attribute and the OBJECTID, and by the WKB of the geometry.
Results go to data/raw/MANIFESTO_PARQUET.tsv. Originals are deleted only with --apagar, and only
if every layer passed.

Usage:
  python3 scripts/import/converter_bdgd_parquet.py            # convert and verify
  python3 scripts/import/converter_bdgd_parquet.py --apagar   # delete the verified geodatabases
"""
import argparse
import datetime
import glob
import hashlib
import os
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import duckdb
import pyarrow.parquet as pq
import pyogrio

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "data" / "raw"
D = B / "aneel_bdgd"
MAN = B / "MANIFESTO_PARQUET.tsv"
ORIGEM = "aneel_bdgd/*.gdb.zip"
LIMIT = 2 * 1024 ** 3
CAMPOS = ["arquivo_parquet", "origem", "linhas", "colunas", "bytes_origem", "bytes_parquet",
          "sha256_parquet", "verificacao", "data"]


def gdb_path(zp):
    return f"/vsizip/{os.path.abspath(zp)}/{os.path.basename(zp)[:-4]}"


def tag(zp):
    return os.path.basename(zp)[:-len(".gdb.zip")]


def connect():
    con = duckdb.connect(config={"threads": 4, "memory_limit": "8GB"})
    con.execute("INSTALL spatial; LOAD spatial;")
    return con


def row_hash(cols, geom):
    parts = [f"coalesce(CAST(\"{c}\" AS VARCHAR), '<nulo>')" for c in cols]
    if geom:
        parts.append(f"coalesce(hex(ST_AsWKB(\"{geom}\")), '<nulo>')")
    return f"sum(hash(concat_ws('|', {', '.join(parts)})))"


def convert_layer(layer, zips):
    con = connect()
    tmp = D / f".tmp_{layer}"
    shutil.rmtree(tmp, ignore_errors=True)
    union = " UNION ALL BY NAME ".join(
        f"SELECT *, '{tag(z)}' AS bdgd_arquivo FROM ST_Read('{gdb_path(z)}', layer='{layer}')" for z in zips)
    con.execute(f"COPY ({union}) TO '{tmp}' (FORMAT parquet, COMPRESSION zstd, FILE_SIZE_BYTES '1700MB')")
    parts = sorted(tmp.glob("*.parquet"), key=lambda p: int(p.stem.split("_")[-1]))
    outs = []
    for i, p in enumerate(parts, 1):
        out = D / (f"{layer}.parquet" if len(parts) == 1 else f"{layer}_parte{i:02d}.parquet")
        p.replace(out)
        outs.append(out)
    shutil.rmtree(tmp, ignore_errors=True)
    return outs


def source_stats(args):
    """Row count and hash of one layer of one geodatabase, read by pyogrio."""
    zp, layer, cols, geom = args
    con = connect()
    with pyogrio.open_arrow(gdb_path(zp), layer=layer, use_pyarrow=True, return_fids=True) as (meta, reader):
        con.register("src", reader)
        present = {r[0] for r in con.sql("DESCRIBE SELECT * FROM src").fetchall()}
        sel = ", ".join(f"\"{c}\"" if c in present else f"NULL AS \"{c}\"" for c in cols + ([geom] if geom else []))
        n, h = con.sql(f"SELECT count(*), {row_hash(cols, geom)} FROM (SELECT {sel} FROM src)").fetchone()
    return tag(zp), int(n), h


def verify_layer(layer, outs, zips, workers):
    con = connect()
    files = "[" + ", ".join(f"'{o}'" for o in outs) + "]"
    desc = con.sql(f"DESCRIBE SELECT * FROM read_parquet({files})").fetchall()
    geom = next((c for c, t, *_ in desc if t.startswith("GEOMETRY")), None)
    cols = [c for c, t, *_ in desc if c not in ("bdgd_arquivo", geom)]
    got = {r[0]: (int(r[1]), r[2]) for r in con.sql(
        f"SELECT bdgd_arquivo, count(*), {row_hash(cols, geom)} FROM read_parquet({files}) GROUP BY 1").fetchall()}
    with ProcessPoolExecutor(max_workers=workers) as ex:
        src = list(ex.map(source_stats, [(z, layer, cols, geom) for z in zips]))
    bad = [t for t, n, h in src if (n and got.get(t) != (n, h)) or (not n and t in got)]
    total = sum(n for _, n, _ in src)
    return not bad, total, len(cols) + (1 if geom else 0) + 1, bad


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def done_layers():
    if not MAN.exists():
        return set()
    out = set()
    for l in MAN.read_text(encoding="utf-8").splitlines()[1:]:
        f = l.split("\t")
        if f[1] == ORIGEM and f[7].startswith("ok, "):
            out.add(Path(f[0]).stem.split("_parte")[0])
    return out


def convert(workers):
    zips = sorted(glob.glob(str(D / "*.gdb.zip")))
    layers = [n for n, _ in pyogrio.list_layers(gdb_path(zips[0]))]
    bytes_origem = sum(os.path.getsize(z) for z in zips)
    skip = done_layers()
    print(f"geodatabases: {len(zips)} | camadas: {len(layers)} | ja convertidas: {len(skip)}", flush=True)
    failed = 0
    for layer in layers:
        if layer in skip:
            continue
        t0 = time.monotonic()
        outs = convert_layer(layer, zips)
        ok, rows, ncols, bad = verify_layer(layer, outs, zips, workers)
        big = [o.name for o in outs if o.stat().st_size >= LIMIT]
        ok = ok and not big
        det = (f"{len(zips)} geodatabases, contagem, hash dos atributos e WKB por distribuidora conferidos por pyogrio"
               if ok else f"divergentes: {bad[:5]} acima de 2 GiB: {big}")
        with open(MAN, "a", encoding="utf-8") as f:
            if f.tell() == 0:
                f.write("\t".join(CAMPOS) + "\n")
            for o in outs:
                f.write("\t".join([str(o.relative_to(B)), ORIGEM, str(pq.ParquetFile(o).metadata.num_rows),
                                   str(ncols), str(bytes_origem), str(o.stat().st_size), sha256(o),
                                   ("ok, " if ok else "FALHA, ") + det, datetime.date.today().isoformat()]) + "\n")
        failed += not ok
        print(f"{'ok   ' if ok else 'FALHA'} {layer}: {rows} linhas em {len(outs)} arquivo(s), "
              f"{sum(o.stat().st_size for o in outs) / 1e9:.2f} GB, {time.monotonic() - t0:.0f} s", flush=True)
    print(f"camadas com falha: {failed}", flush=True)
    sys.exit(1 if failed else 0)


def apagar():
    zips = sorted(glob.glob(str(D / "*.gdb.zip")))
    layers = {n for n, _ in pyogrio.list_layers(gdb_path(zips[0]))}
    lines = MAN.read_text(encoding="utf-8").splitlines()[1:]
    status = {}
    for l in lines:
        f = l.split("\t")
        if f[1] == ORIGEM:
            status.setdefault(Path(f[0]).stem.split("_parte")[0], []).append(f[7].startswith("ok, "))
    missing = sorted(layers - set(status))
    failing = sorted(k for k, v in status.items() if not all(v))
    if missing or failing:
        sys.exit(f"originais mantidos. camadas sem conversao: {missing} com falha: {failing}")
    for z in zips:
        os.remove(z)
        print("apagado:", Path(z).relative_to(B))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apagar", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--brutos", default="", help="raw-data folder (default data/raw), for tests")
    a = ap.parse_args()
    if a.brutos:
        B = Path(a.brutos).resolve()
        D, MAN = B / "aneel_bdgd", B / "MANIFESTO_PARQUET.tsv"
    apagar() if a.apagar else convert(a.workers)
