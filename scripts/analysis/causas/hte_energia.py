#!/usr/bin/env python3
"""Effects by subgroup of entry time on electricity deprivation, as fixed before running (articles/artigo_03_tipologia_indice_modelagem/analise/causas_busca_completa.md).

Sample: the signal layer of estima_sinal.py (contested acquisition, entry time over 30 days and up to 25 years).
Y = share of CNEFE dwellings in the perimeter without a matching consumer unit (electricity, 100 m point).
T = entry time in years. W = year of creation and log capacity. X = region dummies, log capacity, year of creation,
log(1 + distance to town in km). CausalForestDML (EconML) with random forest nuisances, 5 folds, 2,000 honest trees,
minimum leaf of 20. Refutations: permuted treatment, three seeds, five 80% subsamples. A group is reported as
different only when its 95% interval does not overlap another group's of the same variable and all checks pass.

Usage: python hte_energia.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv OUT.json
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from econml.dml import CausalForestDML
from sklearn.ensemble import RandomForestRegressor

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from estima import dados  # noqa: E402

FORMAS = {"Desapropriação", "Compra e Venda", "Adjudicação"}
SEMENTE = 20261105


def amostra(unidades, cadastro, perimetros, recorte):
    d = dados(unidades, cadastro, perimetros, recorte)
    u = {x["id"]: x for x in json.load(open(unidades, encoding="utf-8"))["unidades"]}
    d["energia_ponto"] = d.cd_sipra.map(lambda c: u[c]["itens"]["energia"]["ponto"])
    forma = d.merge(pq.read_table(perimetros, columns=["cd_sipra", "forma_obte"]).to_pandas().drop_duplicates("cd_sipra"),
                    on="cd_sipra", how="left").forma_obte
    s = d[forma.isin(FORMAS).values & (d.tempo_entrada > 30 / 365.25) & (d.tempo_entrada <= 25)].copy()
    s["log_dist"] = np.log1p(pd.to_numeric(s.d_cidade_km, errors="coerce"))
    s = s.dropna(subset=["energia_ponto", "tempo_entrada", "ano_criacao", "log_tamanho", "log_dist", "regiao"]).reset_index(drop=True)
    reg = pd.get_dummies(s.regiao, prefix="reg", drop_first=True).astype(float)
    X = pd.concat([reg, s[["log_tamanho", "ano_criacao", "log_dist"]].astype(float)], axis=1)
    W = s[["ano_criacao", "log_tamanho"]].astype(float)
    return s, X, W


def ajusta(Y, T, X, W, semente):
    rf = lambda: RandomForestRegressor(n_estimators=300, min_samples_leaf=10, n_jobs=-1, random_state=semente)
    est = CausalForestDML(model_y=rf(), model_t=rf(), cv=5, n_estimators=2000, min_samples_leaf=20, honest=True,
                          random_state=semente, n_jobs=-1)
    est.fit(Y, T, X=X, W=W)
    return est


def grupos(s):
    g = {f"regiao={r}": (s.regiao == r).values for r in sorted(s.regiao.unique())}
    for col, nome in (("log_tamanho", "capacidade"), ("ano_criacao", "ano_criacao"), ("log_dist", "distancia")):
        q = pd.qcut(s[col], 3, labels=["t1", "t2", "t3"], duplicates="drop")
        g.update({f"{nome}={t}": (q == t).values for t in ["t1", "t2", "t3"]})
    return g


def efeitos(est, X, gs):
    out = {"geral": _ic(est, X)}
    out.update({k: {**_ic(est, X[m]), "n": int(m.sum())} for k, m in gs.items()})
    return out


def _ic(est, Xg):
    lo, hi = est.ate_interval(X=Xg, alpha=0.05)
    return {"efeito": round(float(est.ate(X=Xg)), 6), "ic95": [round(float(lo), 6), round(float(hi), 6)]}


def main(unidades, cadastro, perimetros, recorte, out):
    s, X, W = amostra(unidades, cadastro, perimetros, recorte)
    Y, T = s.energia_ponto.to_numpy(float), s.tempo_entrada.to_numpy(float)
    gs = grupos(s)
    base = efeitos(ajusta(Y, T, X, W, SEMENTE), X, gs)
    rng = np.random.default_rng(SEMENTE)
    placebo = efeitos(ajusta(Y, rng.permutation(T), X, W, SEMENTE), X, gs)
    sementes = [efeitos(ajusta(Y, T, X, W, SEMENTE + k), X, gs) for k in (1, 2, 3)]
    subs = []
    for k in range(5):
        idx = np.sort(rng.choice(len(s), int(0.8 * len(s)), replace=False))
        gsub = {g: m[idx] for g, m in gs.items()}
        subs.append(efeitos(ajusta(Y[idx], T[idx], X.iloc[idx].reset_index(drop=True), W.iloc[idx].reset_index(drop=True),
                                   SEMENTE + 10 + k), X.iloc[idx].reset_index(drop=True), gsub))
    linhas = {}
    for g, e in base.items():
        sinal = np.sign(e["efeito"])
        linhas[g] = {**e,
                     "placebo_contem_zero": placebo[g]["ic95"][0] <= 0 <= placebo[g]["ic95"][1],
                     "sementes_mesmo_sinal": int(sum(np.sign(x[g]["efeito"]) == sinal for x in sementes)),
                     "subamostras_mesmo_sinal": int(sum(np.sign(x[g]["efeito"]) == sinal for x in subs))}
    for g, l in linhas.items():
        l["passa_testes"] = l["placebo_contem_zero"] and l["sementes_mesmo_sinal"] == 3 and l["subamostras_mesmo_sinal"] >= 4
    difere = []
    for var in ("regiao", "capacidade", "ano_criacao", "distancia"):
        gv = [g for g in linhas if g.startswith(var + "=")]
        for i, a in enumerate(gv):
            for b in gv[i + 1:]:
                A, B = linhas[a], linhas[b]
                separados = A["ic95"][1] < B["ic95"][0] or B["ic95"][1] < A["ic95"][0]
                if separados and A["passa_testes"] and B["passa_testes"]:
                    difere.append([a, b])
    res = {"n": len(s), "plano_sha256": "5b09acea0225712528bd941ebc9f7ee53c42530e4afd15f96d937ad8bcf16dc6", "efeitos": linhas,
           "pares_diferentes": difere, "media_resultado": round(float(Y.mean()), 6)}
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: (v["efeito"], v["ic95"], v["passa_testes"]) for k, v in linhas.items()}, ensure_ascii=False, indent=0))
    print("pares diferentes:", difere)


if __name__ == "__main__":
    main(*sys.argv[1:6])
