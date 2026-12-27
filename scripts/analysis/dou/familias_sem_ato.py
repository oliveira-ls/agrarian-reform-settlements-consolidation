"""Settled families in projects past the legal deadline without a linked consolidation act.

Reuses the link sets of recuperacao_desvio.py (registered rule and the 27 Nov 2026 deviation),
the project universe and the SIPRA project table (families as of 2026-03-06).
Legal class reference date: 3 Nov 2026, the protocol registration date.

Usage: python3 familias_sem_ato.py DOU_DIR UNIVERSO_PARQUET SIPRA_CSV VEREDICTOS_CSV
"""
import csv
import datetime as dt
import json
import sys

import pandas as pd
import pyarrow.parquet as pq

import recuperacao_desvio as rd

REF = dt.date(2026, 11, 3)
CORTE_2017 = dt.date(2002, 6, 1)


def main(dou, universo, sipra, veredictos):
    est = pd.read_parquet(f"{dou}/estreita/regra_estreita.parquet")
    lig = pd.read_parquet(f"{dou}/estreita/ligacoes.parquet")
    ok = lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(rd.SUSPEITAS)][["linha_parquet", "cd_sipra", "efeito"]]
    v = pd.read_csv(veredictos, dtype={"cd_sipra": str})
    efeito = est.set_index("linha_parquet").efeito
    novos = v[v.veredicto == "Ligar"].assign(efeito=lambda x: efeito.loc[x.linha_parquet].values)[["linha_parquet", "cd_sipra", "efeito"]]
    u = set(pq.read_table(universo, columns=["cd_sipra"]).column(0).to_pylist())
    s = {r["cd_sipra"]: r for r in csv.DictReader(open(sipra, encoding="utf-8"))}
    limite = REF.replace(year=REF.year - 15)
    vencidos = [k for k in u if dt.datetime.strptime(s[k]["data_criacao"], "%d/%m/%Y").date() <= limite]
    familias = lambda ks: sum(int(s[k]["familias"] or 0) for k in ks)
    res = {"referencia_classe": REF.isoformat(), "universo": len(u), "familias_universo": familias(u),
           "vencidos": len(vencidos), "familias_vencidos": familias(vencidos)}
    for nome, links in [("registrado", ok), ("desvio", pd.concat([ok, novos]))]:
        cons = set(links[links.efeito == "consolidacao"].cd_sipra) & u
        sem = [k for k in vencidos if k not in cons]
        res[nome] = {"com_ato": len(cons), "vencidos_sem_ato": len(sem), "familias_sem_ato": familias(sem)}
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
