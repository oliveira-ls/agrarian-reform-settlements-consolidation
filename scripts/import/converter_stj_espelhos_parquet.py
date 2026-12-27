#!/usr/bin/env python3
"""Convert the STJ 'espelhos de acordaos' of data/raw/stj_espelhos/ into one Parquet per package, without loss.

Each judgment record is kept whole in the column `registro` (the original JSON object, serialized with sorted keys),
next to the source file and five convenience columns (id, numeroRegistro, siglaClasse, nomeOrgaoJulgador,
dataDecisao). Records come from the monthly JSON files and from the JSON files inside the historical ZIP base. The
conversion is checked by counting the records read from the sources against the rows written, and recorded in
data/raw/MANIFESTO_PARQUET.tsv.

Usage: python3 scripts/import/converter_stj_espelhos_parquet.py
"""
import hashlib
import io
import json
import time
import zipfile
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

RAIZ = Path(__file__).resolve().parents[2] / "data" / "raw"
BASE = RAIZ / "stj_espelhos"
CAMPOS = ["id", "numeroRegistro", "siglaClasse", "nomeOrgaoJulgador", "dataDecisao"]


def _lista(b: bytes) -> list:
    d = json.load(io.BytesIO(b))
    if isinstance(d, dict):
        d = next((v for v in d.values() if isinstance(v, list)), [])
    return [r for r in d if isinstance(r, dict)]


def registros(pasta: Path):
    for f in sorted(pasta.iterdir()):
        if f.suffix == ".json":
            for r in _lista(f.read_bytes()):
                yield f.name, r
        elif f.suffix == ".zip":
            with zipfile.ZipFile(f) as z:
                for n in sorted(z.namelist()):
                    if n.endswith(".json"):
                        for r in _lista(z.read(n)):
                            yield f"{f.name}:{n}", r


def main() -> None:
    linhas_manifesto = []
    for pasta in sorted(p for p in BASE.iterdir() if p.is_dir()):
        cols = {k: [] for k in ["arquivo_origem", *CAMPOS, "registro"]}
        for origem, r in registros(pasta):
            cols["arquivo_origem"].append(origem)
            for k in CAMPOS:
                v = r.get(k)
                cols[k].append(None if v is None else str(v))
            cols["registro"].append(json.dumps(r, ensure_ascii=False, sort_keys=True))
        n = len(cols["registro"])
        destino = BASE / f"{pasta.name}.parquet"
        pq.write_table(pa.table(cols), destino, compression="zstd")
        lidas = pq.read_metadata(destino).num_rows
        bytes_origem = sum(f.stat().st_size for f in pasta.iterdir() if f.is_file())
        sha = hashlib.sha256(destino.read_bytes()).hexdigest()
        ok = "ok" if lidas == n else "DIVERGENTE"
        linhas_manifesto.append(f"stj_espelhos/{destino.name}\tstj_espelhos/{pasta.name}/\t{n}\t{len(cols)}\t{bytes_origem}\t{destino.stat().st_size}\t{sha}\t"
                                f"{ok}, {n} registros lidos dos JSON e ZIP de origem, {lidas} linhas no Parquet\t{time.strftime('%Y-%m-%d')}")
        print(pasta.name, n, "registros", ok, flush=True)
    with (RAIZ / "MANIFESTO_PARQUET.tsv").open("a", encoding="utf-8") as f:
        for l in linhas_manifesto:
            f.write(l + "\n")


if __name__ == "__main__":
    main()
