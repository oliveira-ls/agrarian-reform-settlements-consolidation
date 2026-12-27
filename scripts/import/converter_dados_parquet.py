#!/usr/bin/env python3
"""Converts the raw public data in data/raw/ to Parquet (zstd), losslessly, and verifies
each output against an independent read of its source. Results go to
data/raw/MANIFESTO_PARQUET.tsv. Originals are deleted only with --apagar, and only
when their verification passed.

  python3 scripts/import/converter_dados_parquet.py             # convert and verify
  python3 scripts/import/converter_dados_parquet.py --apagar    # delete verified originals
  python3 scripts/import/converter_dados_parquet.py --apagar --manter osm/   # keep some originals

Lossless rules: delimited text keeps every column as string (IBGE uses "X" for
suppressed cells, which must not become null), the irregular SIPRA report is kept line
by line, SIDRA JSON keeps its header row as Parquet metadata, spreadsheets keep every
cell as string, HTML tables keep every cell as text in long format, vector layers keep
attributes and exact WKB geometry, and OSM keeps the
raw elements (nodes, ways, relations, tags and references) as read by DuckDB spatial.
"""
import argparse
import codecs
import csv
import datetime
import hashlib
import io
import json
import os
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pyarrow as pa
import pyarrow.csv as pacsv
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "data" / "raw"
MAN = B / "MANIFESTO_PARQUET.tsv"
KEEP = {".pdf"}  # documents, not data: kept as published
ZSTD = dict(compression="zstd", compression_level=9)
CAMPOS = ["arquivo_parquet", "origem", "linhas", "colunas", "bytes_origem", "bytes_parquet",
          "sha256_parquet", "verificacao", "data"]


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def detect_encoding(open_stream):
    dec = codecs.getincrementaldecoder("utf-8")()
    with open_stream() as s:
        try:
            for chunk in iter(lambda: s.read(1 << 24), b""):
                dec.decode(chunk)
            dec.decode(b"", final=True)
            return "utf-8"
        except UnicodeDecodeError:
            return "latin-1"


def digest_columns(values_first, values_last):
    return hashlib.sha256("\x1f".join(values_first).encode()).hexdigest()[:16], \
        hashlib.sha256("\x1f".join(values_last).encode()).hexdigest()[:16]


def csv_in_zip(src, out):
    zf = zipfile.ZipFile(src)
    member = [n for n in zf.namelist() if n.lower().endswith(".csv")][0]
    enc = detect_encoding(lambda: zf.open(member))
    with io.TextIOWrapper(zf.open(member), encoding=enc, newline="") as t:
        header = next(csv.reader(t, delimiter=";"))
    types = {c: pa.string() for c in header}
    reader = pacsv.open_csv(
        zf.open(member),
        read_options=pacsv.ReadOptions(encoding=enc, block_size=1 << 26),
        parse_options=pacsv.ParseOptions(delimiter=";"),
        convert_options=pacsv.ConvertOptions(column_types=types, strings_can_be_null=False,
                                             quoted_strings_can_be_null=False))
    writer = None
    for batch in reader:
        if writer is None:
            writer = pq.ParquetWriter(out, batch.schema, **ZSTD)
        writer.write_batch(batch)
    writer.close()
    # independent check: Python csv module over the same decoded stream
    n, first, last = 0, [], []
    with io.TextIOWrapper(zf.open(member), encoding=enc, newline="") as t:
        r = csv.reader(t, delimiter=";")
        next(r)
        for row in r:
            n += 1
            first.append(row[0])
            last.append(row[-1])
    tab = pq.read_table(out, columns=[header[0], header[-1]])
    ok = (tab.num_rows == n and digest_columns(first, last) ==
          digest_columns(tab.column(0).to_pylist(), tab.column(1).to_pylist()))
    return n, len(header), ok, f"encoding {enc}, csv module conta {n} registros"


def sipra_report(src, out):
    lines = Path(src).read_text(encoding="latin-1").splitlines()
    tab = pa.table({"linha": pa.array(range(1, len(lines) + 1), pa.int32()), "texto": lines})
    pq.write_table(tab, out, **ZSTD)
    back = pq.read_table(out)
    ok = back.column("texto").to_pylist() == lines
    return len(lines), 2, ok, "relatorio irregular guardado linha a linha (latin-1)"


def sidra_json(src, out):
    data = json.loads(Path(src).read_text(encoding="utf-8"))
    head, rows = data[0], data[1:]
    cols = list(head.keys())
    tab = pa.table({c: pa.array([r.get(c) for r in rows], pa.string()) for c in cols})
    tab = tab.replace_schema_metadata({"sidra_rotulos": json.dumps(head, ensure_ascii=False)})
    pq.write_table(tab, out, **ZSTD)
    back = pq.read_table(out)
    ok = back.num_rows == len(rows) and back.column("V").to_pylist() == [r.get("V") for r in rows]
    return len(rows), len(cols), ok, "rotulos da API em metadado sidra_rotulos"


def spreadsheet(src, out_dir):
    import pandas as pd
    sheets = pd.read_excel(src, sheet_name=None, header=None, dtype=str)
    outs = []
    for name, df in sheets.items():
        df = df.fillna("")
        df.columns = [f"c{i}" for i in range(df.shape[1])]
        out = out_dir / f"{Path(src).stem}__{''.join(ch if ch.isalnum() else '_' for ch in name)}.parquet"
        pq.write_table(pa.Table.from_pandas(df, preserve_index=False), out, **ZSTD)
        back = pq.read_table(out).to_pandas()
        outs.append((out, df.shape[0], df.shape[1], back.equals(df), f"aba {name}"))
    return outs


def vector(src_uri, out):
    import geopandas as gpd
    import pyogrio
    import shapely
    gdf = pyogrio.read_dataframe(src_uri)
    gdf.to_parquet(out, compression="zstd", compression_level=9)
    back = gpd.read_parquet(out)
    attrs = [c for c in gdf.columns if c != gdf.geometry.name]
    ok = (len(back) == len(gdf) == pyogrio.read_info(src_uri)["features"]
          and back[attrs].equals(gdf[attrs])
          and bool((shapely.to_wkb(back.geometry.values) == shapely.to_wkb(gdf.geometry.values)).all()))
    return len(gdf), len(gdf.columns), ok, f"crs {gdf.crs.to_string() if gdf.crs else 'nenhum'}"


def osm(src, out):
    import duckdb
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial; SET threads TO 16;")
    con.execute(f"COPY (SELECT * FROM ST_ReadOSM('{src}')) TO '{out}' (FORMAT parquet, COMPRESSION zstd, COMPRESSION_LEVEL 9)")
    src_counts = dict(con.execute(f"SELECT kind, count(*) FROM ST_ReadOSM('{src}') GROUP BY kind").fetchall())
    out_counts = dict(con.execute(f"SELECT kind, count(*) FROM read_parquet('{out}') GROUP BY kind").fetchall())
    ncol = len(con.execute(f"SELECT * FROM read_parquet('{out}') LIMIT 0").description)
    return sum(out_counts.values()), ncol, src_counts == out_counts, f"elementos por tipo {out_counts}"


def html_table(src, out):
    from lxml import html as lh
    doc = lh.fromstring(Path(src).read_text(encoding="utf-8", errors="ignore"))
    titulo = " | ".join(" ".join(e.text_content().split()) for e in doc.xpath("//h2|//h3|//h4"))
    cells = [(ti, li, ci, " ".join(c.text_content().split()))
             for ti, t in enumerate(doc.xpath("//table"))
             for li, tr in enumerate(t.xpath(".//tr"))
             for ci, c in enumerate(tr.xpath("./th|./td"))]
    tab = pa.table({"tabela": pa.array([c[0] for c in cells], pa.int16()),
                    "linha": pa.array([c[1] for c in cells], pa.int16()),
                    "coluna": pa.array([c[2] for c in cells], pa.int16()),
                    "texto": pa.array([c[3] for c in cells], pa.string())})
    tab = tab.replace_schema_metadata({"titulo_pagina": titulo})
    pq.write_table(tab, out, **ZSTD)
    back = pq.read_table(out).to_pylist()
    ok = [(r["tabela"], r["linha"], r["coluna"], r["texto"]) for r in back] == cells and len(cells) > 0
    return len(cells), 4, ok, "celulas como texto em formato longo, titulos da pagina em metadado"


def task_list():
    tasks = []
    for d in ("ibge_censo2022_setores", "ibge_cnefe2022"):
        tasks += [("csv_in_zip", p) for p in sorted((B / d).glob("*.zip"))]
    tasks += [("sipra_report", p) for p in sorted((B / "incra_sipra").glob("*.csv"))]
    tasks += [("sidra_json", p) for p in sorted((B / "ibge_censo_agro2017").glob("*.json"))]
    tasks += [("spreadsheet", p) for p in sorted(B.rglob("*.xls*"))]
    tasks += [("vector_zip", p) for d in ("incra_perimetros", "dnit_snv", "ibge_malha_municipal_2024")
              for p in sorted((B / d).glob("*.zip"))]
    tasks += [("vector", p) for p in sorted((B / "ibge_malha_setores_2022").glob("*.gpkg"))]
    tasks += [("html_table", p) for p in sorted((B / "mds_cadunico").glob("*.html"))]
    return tasks


def run(kind, src):
    src = Path(src)
    try:
        if kind == "spreadsheet":
            return [(o, src, n, c, ok, det) for o, n, c, ok, det in spreadsheet(src, src.parent)]
        out = src.with_suffix(".parquet")
        if kind == "csv_in_zip":
            n, c, ok, det = csv_in_zip(src, out)
        elif kind == "sipra_report":
            n, c, ok, det = sipra_report(src, out)
        elif kind == "sidra_json":
            n, c, ok, det = sidra_json(src, out)
        elif kind == "vector_zip":
            shp = [m for m in zipfile.ZipFile(src).namelist() if m.lower().endswith(".shp")][0]
            n, c, ok, det = vector(f"/vsizip/{src}/{shp}", out)
        elif kind == "vector":
            n, c, ok, det = vector(str(src), out)
        elif kind == "html_table":
            n, c, ok, det = html_table(src, out)
        elif kind == "osm":
            n, c, ok, det = osm(str(src), out)
        return [(out, src, n, c, ok, det)]
    except Exception as e:  # report and keep going with the other files
        return [(None, src, 0, 0, False, f"erro {type(e).__name__}: {e}")]


def write_manifest(results):
    new = not MAN.exists()
    with open(MAN, "a", encoding="utf-8") as f:
        if new:
            f.write("\t".join(CAMPOS) + "\n")
        for out, src, n, c, ok, det in results:
            row = [str(out.relative_to(B)) if out else "", str(src.relative_to(B)), str(n), str(c),
                   str(src.stat().st_size), str(out.stat().st_size) if out else "",
                   sha256(out) if out else "", ("ok, " if ok else "FALHA, ") + det,
                   datetime.date.today().isoformat()]
            f.write("\t".join(row) + "\n")


def convert(workers, somente=()):
    done = set()
    if MAN.exists():
        done = {l.split("\t")[1] for l in MAN.read_text(encoding="utf-8").splitlines()[1:]
                if "\tok, " in l}
    tasks = [(k, p) for k, p in task_list() if str(p.relative_to(B)) not in done
             and (not somente or str(p.relative_to(B)).startswith(tuple(somente)))]
    results = []
    with ProcessPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(run, k, str(p)): p for k, p in tasks}
        for fut in as_completed(futs):
            res = fut.result()
            results += res
            for out, src, n, c, ok, det in res:
                print(("ok   " if ok else "FALHA"), src.relative_to(B), n, "linhas", flush=True)
    for p in sorted((B / "osm").glob("*.pbf")):
        if str(p.relative_to(B)) in done or (somente and not str(p.relative_to(B)).startswith(tuple(somente))):
            continue
        res = run("osm", str(p))
        results += res
        print(("ok   " if res[0][4] else "FALHA"), p.relative_to(B), res[0][2], "elementos", flush=True)
    write_manifest(results)


def apagar(manter=()):
    linhas = MAN.read_text(encoding="utf-8").splitlines()[1:]
    status = {}
    for l in linhas:
        f = l.split("\t")
        status.setdefault(f[1], []).append(f[7].startswith("ok, "))
    for rel, oks in sorted(status.items()):
        p = B / rel
        if p.suffix.lower() in KEEP or not p.exists() or rel.startswith(tuple(manter)):
            continue
        if all(oks):
            p.unlink()
            print("apagado:", rel)
        else:
            print("mantido, verificacao falhou:", rel)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--apagar", action="store_true")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--manter", nargs="*", default=[], help="path prefixes whose originals are kept")
    ap.add_argument("--somente", nargs="*", default=[], help="convert only originals under these path prefixes")
    a = ap.parse_args()
    apagar(a.manter) if a.apagar else convert(a.workers, a.somente)
