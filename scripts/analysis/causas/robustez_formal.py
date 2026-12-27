#!/usr/bin/env python3
"""Formal sensitivity bounds (Cinelli and Hazlett 2020, eq. 21-22 and Supplement B eq. 78-84) for the 22 main estimates
of the complete causal search, as fixed before running (articles/artigo_03_tipologia_indice_modelagem/analise/causas_busca_completa.md,
section 3.4).

For each estimate, on form 3 (year and UF or superintendency fixed effects, conventional OLS variance), and for three
benchmarks (log size, the year fixed effects group, the UF or superintendency fixed effects group) with kD = kY in
{1, 2, 3}: bound on the confounder partial R2 with treatment and outcome, adjusted estimate and adjusted 95% interval.
Group partial R2 comes from nested residual sums of squares, identical to F p / (F p + df) under OLS.
The bound is an upper bound, so any weaker confounder is admissible: an adjusted interval that crosses to the other sign
means some admissible confounder brings the estimate to zero, and the estimate survives only if the interval stays on
the side of the original sign.

Usage: python robustez_formal.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv BUSCA_COMPLETA.json OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
from busca_completa import base, casos, design, exclui_zero  # noqa: E402

PLANO = "9266eca218a649b9af29ce4674fe61135d4279b009d7298072e6cbc0117daf78"
KS = (1, 2, 3)


def amostra(d, t, y, mask, adj, fe):
    s = d[mask.fillna(False).values][[t, y, "ano_criacao", "log_tamanho", "regiao", "uf", "sr"]].dropna().reset_index(drop=True)
    return s[s.groupby(fe)[fe].transform("size") >= 2].reset_index(drop=True)


def fit(y, X):
    return sm.OLS(y, sm.add_constant(X, has_constant="add")).fit()


def r2_parcial(y, X, grupo):
    full, rest = fit(y, X), fit(y, X.drop(columns=grupo))
    return float((rest.ssr - full.ssr) / rest.ssr)


def limite(r2dxj, r2yxj, k):
    r2dz = k * r2dxj / (1 - r2dxj)
    if r2dz >= 1:
        return None
    fkd = np.sqrt(k * r2dxj) / np.sqrt(1 - k * r2dxj)
    fdxj = np.sqrt(r2dxj / (1 - r2dxj))
    prod = fkd * fdxj
    if prod >= 1:
        return None
    eta = (np.sqrt(k) + prod) / np.sqrt(1 - prod ** 2)
    r2yz = min(1.0, eta ** 2 * r2yxj / (1 - r2yxj))
    return r2dz, r2yz


def ajusta(b, se, dof, r2dz, r2yz):
    vies = se * np.sqrt(r2yz * r2dz / (1 - r2dz)) * np.sqrt(dof)
    adj = b - np.sign(b) * vies
    se_adj = se * np.sqrt((1 - r2yz) / (1 - r2dz)) * np.sqrt(dof / (dof - 1))
    q = stats.t.ppf(0.975, dof - 1)
    return float(adj), [float(adj - q * se_adj), float(adj + q * se_adj)]


def avalia(d, caso, anterior):
    hip, t, y, mask, adj, fe, _ = caso
    s = amostra(d, t, y, mask, adj, fe)
    Xfe = design(s, t, adj, fe, True)
    yv, dv = s[y].to_numpy(float), s[t].to_numpy(float)
    r = fit(yv, Xfe)
    b, se, dof = float(r.params[t]), float(r.bse[t]), float(r.df_resid)
    grupos = {"log_tamanho": ["log_tamanho"] if "log_tamanho" in Xfe.columns else [],
              "ef_ano": [c for c in Xfe.columns if c.startswith("ano_")],
              "ef_" + fe: [c for c in Xfe.columns if c.startswith(fe + "_")]}
    refs = {}
    for nome, g in grupos.items():
        if not g:
            continue
        r2dxj = r2_parcial(dv, Xfe.drop(columns=[t]), g)
        r2yxj = r2_parcial(yv, Xfe, g)
        por_k = {}
        for k in KS:
            lim = limite(r2dxj, r2yxj, k)
            if lim is None:
                por_k[str(k)] = {"informativo": False}
                continue
            est, ic = ajusta(b, se, dof, *lim)
            por_k[str(k)] = {"informativo": True, "r2_dz": lim[0], "r2_yz": lim[1], "efeito_ajustado": est, "ic95_ajustado": ic,
                             "exclui_zero_mesmo_sinal": bool(ic[0] > 0 if b > 0 else ic[1] < 0)}
        refs[nome] = {"r2_d_xj": r2dxj, "r2_y_xj": r2yxj, "k": por_k}
    f3 = "f3_ef_ano_" + fe
    formas = ["f1_hc1", "f2_cluster", f3, "f4_lineardml", "f5_floresta"]
    sinal_intervalo = len({np.sign(anterior[f]["efeito"]) for f in formas}) == 1 and \
        all(exclui_zero(anterior[f]) for f in ["f2_cluster", f3, "f4_lineardml"])
    k1 = {n: v["k"]["1"] for n, v in refs.items() if v["k"]["1"]["informativo"]}
    derruba = [n for n, v in k1.items() if not v["exclui_zero_mesmo_sinal"]]
    if sinal_intervalo:
        classe = "apoiado" if not derruba else "instavel: sensivel a confundidor tao forte quanto " + ", ".join(derruba)
    else:
        classe = anterior["classe"]
    return {"hipotese": hip, "tratamento": t, "resultado": y, "n": len(s), "efeito_f3": b, "se_convencional": se, "df": dof,
            "rv_conferencia": anterior["robustez"]["rv"], "referencias": refs, "criterios_sinal_intervalo": bool(sinal_intervalo),
            "classe_regra_antiga": anterior["classe"], "classe": classe}


def main(unidades, cadastro, perimetros, recorte, busca, saida):
    d = base(unidades, cadastro, perimetros, recorte)
    ant = json.load(open(busca, encoding="utf-8"))["estimativas"]
    res = []
    for caso, a in zip(casos(d), ant):
        assert (caso[0], caso[1], caso[2]) == (a["hipotese"], a["tratamento"], a["resultado"])
        o = avalia(d, caso, a)
        res.append(o)
        print(o["hipotese"], o["tratamento"], o["resultado"], o["classe_regra_antiga"].split(":")[0], "->", o["classe"], flush=True)
    resumo = {"plano_sha256": PLANO, "estimativas": len(res),
              "classes": pd.Series([o["classe"].split(":")[0] for o in res]).value_counts().to_dict(),
              "classes_regra_antiga": pd.Series([o["classe_regra_antiga"].split(":")[0] for o in res]).value_counts().to_dict()}
    Path(saida).write_text(json.dumps({"resumo": resumo, "estimativas": res}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:7])
