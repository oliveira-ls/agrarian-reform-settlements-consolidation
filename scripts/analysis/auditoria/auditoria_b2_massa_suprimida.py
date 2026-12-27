"""Data audit of Article 3, part B2: suppressed mass of the 2022 Census tract variables in the tracts that touch the
settlements. For each touched tract with a published total of households (V00001), the suppressed mass of a theme is
the share of the households of the tract that the published values of the theme do not account for, because the
cells below the disclosure threshold are suppressed. Reports the median, the 90th percentile, the mean weighted by the
households inside the perimeters and the number of tracts above 10%. Values are summarized only as these shares.

Usage: python3 auditoria_b2_massa_suprimida.py DADOS_BRUTOS OUT_DIR [SUFIXO, _malha for the tracts of the final mesh]
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

# first-level variables of each theme, the same ranges as auditoria_b2_sigilo.py
FAIXA = lambda a, b: [f"V{i:05d}" for i in range(a, b + 1)]  # noqa: E731
TEMAS = {"agua": FAIXA(111, 118), "esgoto": FAIXA(309, 315), "lixo": FAIXA(397, 402)}


def numero(s):
    return pd.to_numeric(s.astype(str).str.strip().replace({"X": None, "x": None}), errors="coerce")


def main(brutos, saida, sufixo=""):
    censo, saida = Path(brutos) / "ibge_censo2022_setores", Path(saida)
    ps = pd.read_parquet(saida / f"b_por_setor{sufixo}.parquet")
    ps = ps[ps.dom_dentro > 0].assign(setor=lambda d: d.setor.str[:15])  # CNEFE codes carry a trailing letter
    dentro = ps.groupby("setor").dom_dentro.sum()
    d1 = pd.read_parquet(censo / "Agregados_por_setores_caracteristicas_domicilio1_BR.parquet",
                         columns=["CD_setor", "V00001"]).rename(columns={"CD_setor": "setor"})
    arq2 = censo / "Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.parquet"
    cols2 = set(pq.read_schema(arq2).names)
    d2 = pd.read_parquet(arq2, columns=["setor"] + [v for vs in TEMAS.values() for v in vs if v in cols2])
    for d in (d1, d2):
        d["setor"] = d.setor.astype(str)
    t = d1[d1.setor.isin(dentro.index)].merge(d2[d2.setor.isin(dentro.index)], on="setor", how="outer")
    t["total"] = numero(t.V00001)
    t = t[t.total > 0]
    peso = t.setor.map(dentro)
    out = {}
    for tema, vs in TEMAS.items():
        vs = [v for v in vs if v in t]
        massa = 1 - sum(numero(t[v]).fillna(0) for v in vs) / t.total
        out[tema] = {"setores": int(len(t)), "massa_suprimida_mediana": round(float(massa.median()), 4),
                     "p90": round(float(massa.quantile(0.9)), 4),
                     "massa_ponderada_por_dom_dentro": round(float(np.average(massa, weights=peso)), 4),
                     "setores_massa_acima_10pct": int((massa > 0.10).sum())}
    json.dump(out, open(saida / f"b2_massa_suprimida{sufixo}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
