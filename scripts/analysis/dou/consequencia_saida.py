"""Projects past the deadline without a linked consolidation act and with a required item not provided.

Reads the per-project states (estados_por_projeto.json) and the link sets of recuperacao_desvio.py. For each legal
class past the deadline, counts the projects without a linked act whose water (pre-registered rule and bounded
vacancy), electricity or access is "not provided", and those with at least one of the three, with access read
with and without the map-gap projects. Families come from the SIPRA project table.

Usage: python3 consequencia_saida.py DOU_DIR ESTADOS_JSON SIPRA_CSV VEREDICTOS_CSV
"""
import csv
import json
import sys

import pandas as pd

import recuperacao_desvio as rd


def main(dou, estados, sipra, veredictos):
    est = pd.read_parquet(f"{dou}/estreita/regra_estreita.parquet")
    lig = pd.read_parquet(f"{dou}/estreita/ligacoes.parquet")
    ok = lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(rd.SUSPEITAS)][["linha_parquet", "cd_sipra", "efeito"]]
    v = pd.read_csv(veredictos, dtype={"cd_sipra": str})
    efeito = est.set_index("linha_parquet").efeito
    novos = v[v.veredicto == "Ligar"].assign(efeito=lambda x: efeito.loc[x.linha_parquet].values)[["linha_parquet", "cd_sipra", "efeito"]]
    cons = set(pd.concat([ok, novos]).query("efeito == 'consolidacao'").cd_sipra)
    fam = {r["cd_sipra"]: int(r["familias"] or 0) for r in csv.DictReader(open(sipra, encoding="utf-8"))}
    u = json.load(open(estados, encoding="utf-8"))["unidades"]

    def na(x, item, var):
        return x["itens"][item]["variantes"][var]["estado"] == "nao_atendido"

    res = {}
    totais = {"agua_pre": 0, "agua_k148": 0, "energia": 0, "acesso": 0}
    for x in u:
        totais["agua_pre"] += na(x, "agua", "pre_registrada")
        totais["agua_k148"] += na(x, "agua", "k1.48")
        totais["energia"] += na(x, "energia", "principal")
        totais["acesso"] += na(x, "acesso", "principal")
    res["conferencia_universo"] = totais
    for classe in ("vencido_ate_2017", "vencido_depois_2017"):
        g = [x for x in u if x["classe_legal"] == classe and x["id"] not in cons]
        c = {"projetos_sem_ato": len(g), "familias_sem_ato": sum(fam.get(x["id"], 0) for x in g)}
        c["agua_pre_registrada"] = sum(na(x, "agua", "pre_registrada") for x in g)
        c["agua_k148"] = sum(na(x, "agua", "k1.48") for x in g)
        c["energia"] = sum(na(x, "energia", "principal") for x in g)
        c["acesso_com_lacuna"] = sum(na(x, "acesso", "principal") for x in g)
        c["acesso_sem_lacuna"] = sum(na(x, "acesso", "principal") and not x["itens"]["acesso"].get("lacuna_mapa") for x in g)
        for nome, acesso_lacuna in (("algum_item_min", False), ("algum_item_max", True)):
            sel = [x for x in g if na(x, "agua", "pre_registrada") or na(x, "energia", "principal")
                   or (na(x, "acesso", "principal") and (acesso_lacuna or not x["itens"]["acesso"].get("lacuna_mapa")))]
            c[nome] = len(sel)
            c[nome + "_familias"] = sum(fam.get(x["id"], 0) for x in sel)
        res[classe] = c
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
