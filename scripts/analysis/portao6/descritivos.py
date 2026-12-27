"""Article 3, protocol 2.1, sections 6 and 8: descriptive results of the item states on all 7,135 projects.

Main rule: water with the bounded vacancy at k = 1.48 (the registered rule without the bound reported next to it),
electricity and access with the margin of 0.10. For each item and legal class: quartiles of the interval width and,
among the undetermined projects, quartiles of the position of the cutoff in the interval, (c - L) / (U + M - L), M the margin, whose
complement is the probability of majority deprivation under the uniform prior. By group (legal class and regional
office): the Alkire-Foster adjusted headcount ratio with k = 1 and equal weights (M0), with its bounds (undetermined
counted as met and as not met), at the cutoffs 0.3, 0.5 and 0.7. A group is said to have less deprivation than another
only if its upper bound is below the other's lower bound at every cutoff of the grid.

Usage: python3 descritivos.py TABELA_K.parquet DIVISAO.csv SIPRA.csv OUT_DIR
"""
import json
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import nucleo21 as nu

ITENS = {"agua": ("agua_lo_k1.48", "agua_hi_k1.48", 0.0), "agua_registrada": ("agua_lo", "agua_hi", 0.0),
         "energia": ("energia_lo", "energia_hi", 0.10), "acesso": ("acesso_lo", "acesso_hi", 0.10)}
CORTES, M0_ITENS = (0.3, 0.5, 0.7), ("agua", "energia", "acesso")


def classe_legal(datas):
    v = pd.to_datetime(datas, dayfirst=True) + pd.DateOffset(years=15)
    return np.where(v <= pd.Timestamp(2017, 6, 1), "vencido_ate_2017", np.where(v <= pd.Timestamp(2026, 11, 3), "vencido_depois_2017", "antes_do_prazo"))


def quartis(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    return [round(float(q), 3) for q in np.percentile(x, [25, 50, 75])] if len(x) else None


def m0_grupo(t, chave):
    linhas = []
    for c in CORTES:
        e = np.column_stack([nu.estados(t[ITENS[i][0]], t[ITENS[i][1]], corte=c, margem=ITENS[i][2]) for i in M0_ITENS])
        for g, idx in t.groupby(chave).indices.items():
            lo, hi = nu.m0(e[idx])
            linhas.append({"dimensao": chave, "grupo": g, "corte": c, "projetos": len(idx), "m0_inferior": round(lo, 4), "m0_superior": round(hi, 4)})
    return pd.DataFrame(linhas)


def dominancia(m):
    out = []
    for (a, ga), (b, gb) in combinations(m.groupby("grupo"), 2):
        ga, gb = ga.set_index("corte"), gb.set_index("corte")
        if (ga.m0_superior < gb.m0_inferior).all():
            out.append({"menos_carencia": a, "mais_carencia": b})
        elif (gb.m0_superior < ga.m0_inferior).all():
            out.append({"menos_carencia": b, "mais_carencia": a})
    return out


def main(tabela, divisao, sipra, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t = pd.read_parquet(tabela).merge(pd.read_csv(divisao)[["cd_sipra", "sr"]], on="cd_sipra")
    t = t.merge(pd.read_csv(sipra, usecols=["cd_sipra", "data_criacao"]), on="cd_sipra")
    t["classe"] = classe_legal(t.data_criacao)
    res = {"projetos": len(t), "itens": {}}
    for item, (lo, hi, marg) in ITENS.items():
        e = nu.estados(t[lo], t[hi], margem=marg)
        w = t[hi] - t[lo]
        pos = (0.5 - t[lo]) / (t[hi] + marg - t[lo]).where(lambda s: s > 0)
        res.setdefault("agua_intervalo_unitario_nd", {})[item] = int(((e == 1) & (t[lo] < 1e-9) & (t[hi] > 1 - 1e-9)).sum())
        res["itens"][item] = {"estados": [int((e == k).sum()) for k in (0, 1, 2)], "largura_quartis": quartis(w),
                              "posicao_corte_quartis_nd": quartis(pos[e == 1]),
                              "por_classe": {c: {"estados": [int(((e == k) & (t.classe == c)).sum()) for k in (0, 1, 2)],
                                                 "largura_quartis": quartis(w[t.classe == c]),
                                                 "posicao_corte_quartis_nd": quartis(pos[(e == 1) & (t.classe == c)])} for c in sorted(t.classe.unique())}}
    mc, ms = m0_grupo(t, "classe"), m0_grupo(t, "sr")
    pd.concat([mc, ms]).to_csv(out / "m0_por_grupo.csv", index=False)
    res["m0_classe"] = mc.drop(columns="dimensao").to_dict(orient="records")
    res["dominancia_classe"] = dominancia(mc)
    dom_sr = dominancia(ms)
    res["dominancia_superintendencia"] = {"pares_comparados": len(list(combinations(ms.grupo.unique(), 2))), "pares_com_dominancia": len(dom_sr)}
    pd.DataFrame(dom_sr).to_csv(out / "dominancia_superintendencia.csv", index=False)
    (out / "descritivos.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
