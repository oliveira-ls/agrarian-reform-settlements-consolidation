#!/usr/bin/env python3
"""Reference date of the SIGEF layers in the GeoOne/incra-brasil mirror, measured from the records themselves.

Reads only date and status columns (no name, holder or professional fields) and reports, per layer, the record
count and the latest submission and approval dates, with the count of records in the last 60 days before the
latest date. Output carries only counts and dates.

Usage: python datas_espelho_sigef.py MIRROR_DIR OUT.json
"""
import json
import sys
from pathlib import Path

import pandas as pd
import pyogrio

CAMPOS = {"sigef_privado": ["data_submi", "data_aprov", "status"],
          "sigef_publico": ["data_submi", "data_aprov", "status"],
          "parcela_geo_sem_titulacao": ["data_submissao", "status"]}


def main(raiz, saida):
    res = {}
    for camada, campos in CAMPOS.items():
        arquivos = sorted((Path(raiz) / camada).rglob("*.fgb"))
        if not arquivos:
            continue
        d = pd.concat([pyogrio.read_dataframe(p, columns=campos, read_geometry=False) for p in arquivos], ignore_index=True)
        r = {"registros": len(d), "status": d["status"].value_counts(dropna=False).to_dict()}
        for c in campos:
            if c.startswith("data"):
                t = pd.to_datetime(d[c], errors="coerce")
                mx = t.max()
                r[c] = {"preenchidas": int(t.notna().sum()), "minima": str(t.min().date()), "maxima": str(mx.date()),
                        "nos_60_dias_ate_a_maxima": int((t > mx - pd.Timedelta(days=60)).sum())}
        res[camada] = r
    Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:3])
