"""Exploratory analysis registered in exploratoria_incerteza_afastamento.md: how much of the legal status of projects past
the deadline the public record reads, when the departure from consolidation needs no publication.

1. published reversals (revocation or annulment of consolidation) by publication period and the projects they link to;
2. register phase of the projects past the deadline without a linked act, by publication regime, with the phase 07 share;
3. the same classes on every federal project of the public list, without the perimeter and household requirements;
4. the classes with the deadline counted from creation + 15 + k years, k = 1 to 3.

Usage: python3 incerteza_afastamento.py DOU_DIR UNIVERSO_PARQUET SIPRA_CSV VEREDICTOS_CSV CENSO_JSONL

CENSO_JSONL is the model reading of the broad extraction, which also covers reversals the narrow rule does not keep.
"""
import csv
import datetime as dt
import json
import sys
from collections import Counter

import pandas as pd
import pyarrow.parquet as pq

import recuperacao_desvio as rd
from mecanismo_visibilidade import wilson

REF = dt.date(2026, 11, 3)
CORTES = [("ate_2017_06_01", dt.date(2017, 6, 1)), ("ate_2021_11_03", dt.date(2021, 11, 3)), ("ate_ref", REF)]
FEDERAIS = {"PA", "PAE", "PDS", "PCA", "PIC", "PAC", "PAQ", "PAD", "PAR", "PAF", "PC", "PDAS"}
PERIODOS = [("2002_2004", dt.date(2002, 1, 1), dt.date(2004, 12, 31)), ("2005_2017_05", dt.date(2005, 1, 1), dt.date(2017, 5, 31)),
            ("2017_06_2021_11", dt.date(2017, 6, 1), dt.date(2021, 11, 3)), ("depois_2021_11", dt.date(2021, 11, 4), REF)]


def main(dou, universo, sipra, veredictos, censo):
    est = pd.read_parquet(f"{dou}/estreita/regra_estreita.parquet")
    lig = pd.read_parquet(f"{dou}/estreita/ligacoes.parquet")
    ok = lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(rd.SUSPEITAS)][["linha_parquet", "cd_sipra", "efeito"]]
    v = pd.read_csv(veredictos, dtype={"cd_sipra": str})
    efeito = est.set_index("linha_parquet").efeito
    novos = v[v.veredicto == "Ligar"].assign(efeito=lambda x: efeito.loc[x.linha_parquet].values)[["linha_parquet", "cd_sipra", "efeito"]]
    links = pd.concat([ok, novos])
    u = set(pq.read_table(universo, columns=["cd_sipra"]).column(0).to_pylist())
    s = {r["cd_sipra"]: r for r in csv.DictReader(open(sipra, encoding="utf-8"))}
    cons = set(links[links.efeito == "consolidacao"].cd_sipra)
    familias = lambda ks: sum(int(s[k]["familias"] or 0) for k in ks)

    def prazo(k, extra=0):
        c = dt.datetime.strptime(s[k]["data_criacao"], "%d/%m/%Y").date()
        try:
            return c.replace(year=c.year + 15 + extra)
        except ValueError:
            return c.replace(year=c.year + 15 + extra, day=28)

    def classes(ks, extra=0):
        por = {n: [] for n, _ in CORTES}
        for k in ks:
            d, ini = prazo(k, extra), dt.date.min
            for n, fim in CORTES:
                if ini < d <= fim:
                    por[n].append(k)
                    break
                ini = fim
        return {n: {"projetos": len(x), "sem_ato": len([k for k in x if k not in cons]),
                    "familias_sem_ato": familias([k for k in x if k not in cons])} for n, x in por.items()}

    res = {"referencia_classe": REF.isoformat()}

    # 1. published reversals by period
    est["data"] = pd.to_datetime(est.pub_date, dayfirst=True).dt.date
    rev = est[est.efeito.isin(["revogacao", "anulacao"])]
    data_ato = est.set_index("linha_parquet").data
    lrev = links[links.efeito.isin(["revogacao", "anulacao"])].assign(data=lambda x: data_ato.loc[x.linha_parquet].values)
    res["reversoes_publicadas"] = {
        p: {"atos": int(((rev.data >= a) & (rev.data <= b)).sum()),
            "projetos_ligados": int(lrev[(lrev.data >= a) & (lrev.data <= b)].cd_sipra.nunique())} for p, a, b in PERIODOS}

    rc = {p: [] for p, _, _ in PERIODOS}
    for linha in open(censo, encoding="utf-8"):
        d = json.loads(linha)
        if d.get("decide_consolidacao") != "Sim" or d.get("efeito") not in ("Revogação", "Anulação"):
            continue
        data = dt.datetime.strptime(d["pub_date"], "%d/%m/%Y").date()
        for p, a, b in PERIODOS:
            if a <= data <= b:
                rc[p].append({"data": d["pub_date"], "efeito": d["efeito"], "projetos": d["projetos"]})
    res["reversoes_leitura_ampla"] = {p: {"atos": len(x), "atos_lista": x if p != "2002_2004" else []} for p, x in rc.items()}

    # 2. register phase of projects past the deadline without an act, by class
    fase = {}
    sem ={n: [] for n, _ in CORTES}
    for k in u:
        if k in cons:
            continue
        d, ini = prazo(k), dt.date.min
        for n, fim in CORTES:
            if ini < d <= fim:
                sem[n].append(k)
                break
            ini = fim
    for n, ks in sem.items():
        c = Counter(s[k]["fase"] for k in ks)
        p, lo, hi = wilson(c.get("7", 0), len(ks))
        fase[n] = {"projetos": len(ks), "por_fase": dict(sorted(c.items(), key=lambda x: int(x[0]))),
                   "fase07": c.get("7", 0), "fracao_fase07": round(p, 4), "ic95": [round(lo, 4), round(hi, 4)]}
    res["fase_sem_ato"] = fase

    # 3. robustness on every federal project of the list
    fed = [k for k, r in s.items() if r["prefixo"] in FEDERAIS and r["forma_obtencao"] != "Reconhecimento"]
    res["lista_federal"] = {"projetos": len(fed), "no_universo": len(set(fed) & u), "classes": classes(fed)}

    # 4. lag between creation and implementation
    res["defasagem"] = {f"mais_{k}_anos": classes(u, k) for k in (1, 2, 3)}
    res["universo"] = classes(u)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
