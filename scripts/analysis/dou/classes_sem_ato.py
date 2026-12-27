"""Projects and settled families without a linked consolidation act, by the publication regime in force when the deadline passed.

Classes by deadline (creation date + 15 years): by 1 June 2017 (IN 99/2019 sent decisions to the internal bulletin),
after 1 June 2017 and by 3 November 2021, and after 3 November 2021 (IN 106/2021, consolidation by ordinance published
in the Official Gazette). Reuses the link sets of familias_sem_ato.py. Legal class reference date: 3 Nov 2026.

Usage: python3 classes_sem_ato.py DOU_DIR UNIVERSO_PARQUET SIPRA_CSV VEREDICTOS_CSV
"""
import csv
import datetime as dt
import json
import sys

import pandas as pd
import pyarrow.parquet as pq

import recuperacao_desvio as rd

REF = dt.date(2026, 11, 3)
CORTES = [("ate_2017_06_01", dt.date(2017, 6, 1)), ("ate_2021_11_03", dt.date(2021, 11, 3)), ("ate_ref", REF)]


def main(dou, universo, sipra, veredictos):
    est = pd.read_parquet(f"{dou}/estreita/regra_estreita.parquet")
    lig = pd.read_parquet(f"{dou}/estreita/ligacoes.parquet")
    ok = lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(rd.SUSPEITAS)][["linha_parquet", "cd_sipra", "efeito"]]
    v = pd.read_csv(veredictos, dtype={"cd_sipra": str})
    efeito = est.set_index("linha_parquet").efeito
    novos = v[v.veredicto == "Ligar"].assign(efeito=lambda x: efeito.loc[x.linha_parquet].values)[["linha_parquet", "cd_sipra", "efeito"]]
    u = set(pq.read_table(universo, columns=["cd_sipra"]).column(0).to_pylist())
    s = {r["cd_sipra"]: r for r in csv.DictReader(open(sipra, encoding="utf-8"))}

    def prazo(k):
        c = dt.datetime.strptime(s[k]["data_criacao"], "%d/%m/%Y").date()
        try:
            return c.replace(year=c.year + 15)
        except ValueError:
            return c.replace(year=c.year + 15, day=28)

    def classe(k):
        d = prazo(k)
        ini = dt.date.min
        for nome, fim in CORTES:
            if ini < d <= fim:
                return nome
            ini = fim
        return None

    familias = lambda ks: sum(int(s[k]["familias"] or 0) for k in ks)
    por = {nome: [k for k in u if classe(k) == nome] for nome, _ in CORTES}
    res = {"referencia_classe": REF.isoformat(), "vencidos": sum(len(x) for x in por.values())}
    for regra, links in [("registrado", ok), ("desvio", pd.concat([ok, novos]))]:
        cons = set(links[links.efeito == "consolidacao"].cd_sipra) & u
        res[regra] = {}
        for nome, ks in por.items():
            sem = [k for k in ks if k not in cons]
            res[regra][nome] = {"projetos": len(ks), "familias": familias(ks), "com_ato": len(ks) - len(sem),
                                "sem_ato": len(sem), "familias_sem_ato": familias(sem)}
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
