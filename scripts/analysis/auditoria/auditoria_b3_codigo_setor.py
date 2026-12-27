"""Data audit of Article 3, part B3: tract codes carried by the CNEFE that do not exist in the final 2022 tract mesh
or in the Census tract aggregates. Reads the per-tract counts of the passage by the CNEFE code (auditoria_b_passagem.py
without B_MALHA) and counts the touched tracts, those with households inside the perimeters, whose code is missing
from the aggregates, from the mesh and from either, with the share of the households inside the perimeters that they
hold. This is the reason the passage assigns each address to the tract polygon of the mesh.

Usage: python3 auditoria_b3_codigo_setor.py DADOS_BRUTOS PASSAGEM_DIR OUT.json
"""
import json
import sys
from pathlib import Path

import pandas as pd


def main(brutos, passagem, out):
    brutos = Path(brutos)
    ps = pd.read_parquet(Path(passagem) / "b_por_setor.parquet")
    dentro = ps[ps.dom_dentro > 0].assign(setor=lambda d: d.setor.str[:15]).groupby("setor").dom_dentro.sum()
    censo = brutos / "ibge_censo2022_setores"
    agregados = set(pd.read_parquet(censo / "Agregados_por_setores_caracteristicas_domicilio1_BR.parquet",
                                    columns=["CD_setor"]).CD_setor.astype(str))
    agregados |= set(pd.read_parquet(censo / "Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.parquet",
                                     columns=["setor"]).setor.astype(str))
    malha = set(pd.read_parquet(brutos / "ibge_malha_setores_2022/BR_setores_CD2022.parquet",
                                columns=["CD_SETOR"]).CD_SETOR.astype(str))
    fora_ag, fora_ma = ~dentro.index.isin(agregados), ~dentro.index.isin(malha)
    total = float(dentro.sum())
    res = {"setores_tocados": int(len(dentro)), "domicilios_dentro": int(total)}
    for nome, m in [("fora_dos_agregados", fora_ag), ("fora_da_malha", fora_ma), ("fora_da_malha_ou_dos_agregados", fora_ag | fora_ma)]:
        res[nome] = {"setores": int(m.sum()), "share_domicilios_dentro": round(float(dentro[m].sum()) / total, 4)}
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
