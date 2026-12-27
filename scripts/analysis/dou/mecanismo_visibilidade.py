"""Exploratory check registered in exploratoria_mecanismo_visibilidade.md: phase 07 share with and without a linked act.

Usage: python3 mecanismo_visibilidade.py DOU_DIR UNIVERSO_PARQUET SIPRA_CSV VEREDICTOS_CSV
"""
import csv
import datetime as dt
import json
import math
import sys

import pandas as pd
import pyarrow.parquet as pq

import recuperacao_desvio as rd

Z = 1.959964


def wilson(k, n):
    p = k / n
    c = (p + Z * Z / (2 * n)) / (1 + Z * Z / n)
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / (1 + Z * Z / n)
    return p, c - h, c + h


def newcombe(k1, n1, k2, n2):
    p1, l1, u1 = wilson(k1, n1)
    p2, l2, u2 = wilson(k2, n2)
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def main(dou, universo, sipra, veredictos):
    est = pd.read_parquet(f"{dou}/estreita/regra_estreita.parquet")
    lig = pd.read_parquet(f"{dou}/estreita/ligacoes.parquet")
    ok = lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(rd.SUSPEITAS)][["linha_parquet", "cd_sipra", "efeito"]]
    v = pd.read_csv(veredictos, dtype={"cd_sipra": str})
    efeito = est.set_index("linha_parquet").efeito
    novos = v[v.veredicto == "Ligar"].assign(efeito=lambda x: efeito.loc[x.linha_parquet].values)[["linha_parquet", "cd_sipra", "efeito"]]
    u = set(pq.read_table(universo, columns=["cd_sipra"]).column(0).to_pylist())
    s = {r["cd_sipra"]: r for r in csv.DictReader(open(sipra, encoding="utf-8"))}
    classe_a = [k for k in u if dt.datetime.strptime(s[k]["data_criacao"], "%d/%m/%Y").date() <= dt.date(2002, 6, 1)]
    f07 = lambda ks: sum(1 for k in ks if str(s[k]["fase"]).strip() in ("7", "07"))
    res = {"classe": "vencido ate 01/06/2017", "projetos_classe": len(classe_a)}
    for nome, links in [("registrado", ok), ("desvio", pd.concat([ok, novos]))]:
        cons = set(links[links.efeito == "consolidacao"].cd_sipra) & set(classe_a)
        sem = [k for k in classe_a if k not in cons]
        k1, n1, k2, n2 = f07(cons), len(cons), f07(sem), len(sem)
        res[nome] = {"com_ato": {"n": n1, "fase07": k1, "parcela_wilson": wilson(k1, n1)},
                     "sem_ato": {"n": n2, "fase07": k2, "parcela_wilson": wilson(k2, n2)},
                     "diferenca_newcombe": newcombe(k1, n1, k2, n2)}
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
