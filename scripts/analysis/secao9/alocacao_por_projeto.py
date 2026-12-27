"""Article 3, section 9: the national allocation of the field survey kept per project, for regional aggregation.

Reruns the exact multiple-choice knapsack of curvas_custo.py with no fixed cost per visit, for each ceiling, and writes
for every project with the water state undetermined the lots drawn and the expected probability that its state becomes
decided. The file is internal: the panel aggregates it by region and state before writing anything, and never shows a
project-level allocation, which would be a priority list. The national totals must reproduce curvas_custo.json.

Usage: python3 alocacao_por_projeto.py TABELA.parquet DIVISAO.csv SIPRA.csv CURVAS_CUSTO.json OUT.parquet
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import curvas_custo as cc  # noqa: E402

nu = cc.nu


def main(tabela, divisao, sipra, curvas, out):
    t = pd.read_parquet(tabela).merge(pd.read_csv(divisao)[["cd_sipra"]], on="cd_sipra")
    t = t.merge(pd.read_csv(sipra, usecols=["cd_sipra", "capacidade"]), on="cd_sipra")
    nd = t[t.estado_agua == 1].reset_index(drop=True)
    val, dec = np.zeros((len(nd), len(cc.OPCOES))), np.zeros((len(nd), len(cc.OPCOES)))
    for i, r in enumerate(nd.itertuples()):
        for j, n in enumerate(cc.OPCOES):
            e, v = nu.medidas(r.agua_lo, r.agua_hi, n, r.capacidade)
            val[i, j] = e + v
            dec[i, j] = cc.decidido(r.agua_lo, r.agua_hi, n, r.capacidade)
    lotes = np.minimum(np.array(cc.OPCOES)[None, :], nd.capacidade.to_numpy()[:, None])
    custos = np.where(lotes > 0, lotes, 0)
    k = np.arange(len(nd))
    ref = {c["teto"]: c for c in json.loads(Path(curvas).read_text())["curvas"] if c["custo_fixo"] == 0}
    partes = []
    for teto in cc.TETOS:
        _, sel = nu.mochila(val, custos, teto)
        p = pd.DataFrame({"cd_sipra": nd.cd_sipra, "teto": teto, "lotes": custos[k, sel], "decidido": dec[k, sel]})
        r = ref[teto]
        if abs(p.decidido.sum() - r["decididos_esperados"]) > 1e-6 or int(p.lotes.sum()) != r["formularios"] \
                or int((p.lotes > 0).sum()) != r["projetos_visitados"]:
            raise ValueError(f"teto {teto}: a alocação não reproduz curvas_custo.json")
        partes.append(p)
    pd.concat(partes, ignore_index=True).to_parquet(out, index=False)
    print(f"{len(nd)} projetos não determinados, {len(cc.TETOS)} tetos, totais conferidos contra {curvas}")


if __name__ == "__main__":
    main(*sys.argv[1:6])
