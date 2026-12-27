#!/usr/bin/env python3
"""Water with flexible adjustment, as fixed before running (articles/artigo_03_tipologia_indice_modelagem/analise/causas_busca_completa.md).

Same sample filter, estimator and refutations as hte_energia.py, with Y = midpoint of the water interval (k = 1.48)
where the interval is at most 0.2 wide. Adds the North and outside-North averages from the same forest, a forest
without distance on the sample that keeps projects without distance, and OLS by stratum under four adjustment forms.

Usage: python hte_agua.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv OUT.json
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from curva_especificacoes import ols  # noqa: E402
from estima import dados  # noqa: E402
from hte_energia import FORMAS, SEMENTE, _ic, ajusta, grupos  # noqa: E402

PLANO = "bd512bae70c069970aa01761ab41e02f8c59e67a8b002cbde462792cf711c675"


def base(unidades, cadastro, perimetros, recorte):
    d = dados(unidades, cadastro, perimetros, recorte)
    u = {x["id"]: x for x in json.load(open(unidades, encoding="utf-8"))["unidades"]}
    ag = d.cd_sipra.map(lambda c: u[c]["itens"]["agua"]["variantes"]["k1.48"])
    lo, hi = ag.map(lambda v: v["lo"]), ag.map(lambda v: v["hi"])
    d["agua_meio"] = ((lo + hi) / 2).where((hi - lo) <= 0.2)
    forma = d.merge(pq.read_table(perimetros, columns=["cd_sipra", "forma_obte"]).to_pandas().drop_duplicates("cd_sipra"),
                    on="cd_sipra", how="left").forma_obte
    s = d[forma.isin(FORMAS).values & (d.tempo_entrada > 30 / 365.25) & (d.tempo_entrada <= 25)].copy()
    s["log_dist"] = np.log1p(pd.to_numeric(s.d_cidade_km, errors="coerce"))
    return s.dropna(subset=["agua_meio", "tempo_entrada", "ano_criacao", "log_tamanho", "regiao"]).reset_index(drop=True)


def matrizes(s, com_dist=True):
    reg = pd.get_dummies(s.regiao, prefix="reg", drop_first=True).astype(float)
    cols = ["log_tamanho", "ano_criacao"] + (["log_dist"] if com_dist else [])
    return pd.concat([reg, s[cols].astype(float)], axis=1), s[["ano_criacao", "log_tamanho"]].astype(float)


def efeitos(est, X, gs):
    return {"geral": _ic(est, X), **{k: {**_ic(est, X[m]), "n": int(m.sum())} for k, m in gs.items()}}


def main(unidades, cadastro, perimetros, recorte, out):
    todos = base(unidades, cadastro, perimetros, recorte)
    s = todos.dropna(subset=["log_dist"]).reset_index(drop=True)
    X, W = matrizes(s)
    Y, T = s.agua_meio.to_numpy(float), s.tempo_entrada.to_numpy(float)
    gs = {"norte": (s.regiao == "N").values, "fora_do_norte": (s.regiao != "N").values, **grupos(s)}
    principal = efeitos(ajusta(Y, T, X, W, SEMENTE), X, gs)
    rng = np.random.default_rng(SEMENTE)
    placebo = efeitos(ajusta(Y, rng.permutation(T), X, W, SEMENTE), X, gs)
    sementes = [efeitos(ajusta(Y, T, X, W, SEMENTE + k), X, gs) for k in (1, 2, 3)]
    subs = []
    for k in range(5):
        idx = np.sort(rng.choice(len(s), int(0.8 * len(s)), replace=False))
        Xi, Wi = X.iloc[idx].reset_index(drop=True), W.iloc[idx].reset_index(drop=True)
        subs.append(efeitos(ajusta(Y[idx], T[idx], Xi, Wi, SEMENTE + 10 + k), Xi, {g: m[idx] for g, m in gs.items()}))
    linhas = {}
    for g, e in principal.items():
        sinal = np.sign(e["efeito"])
        l = {**e, "placebo_contem_zero": placebo[g]["ic95"][0] <= 0 <= placebo[g]["ic95"][1],
             "sementes_mesmo_sinal": int(sum(np.sign(x[g]["efeito"]) == sinal for x in sementes)),
             "subamostras_mesmo_sinal": int(sum(np.sign(x[g]["efeito"]) == sinal for x in subs))}
        l["passa_testes"] = l["placebo_contem_zero"] and l["sementes_mesmo_sinal"] == 3 and l["subamostras_mesmo_sinal"] >= 4
        linhas[g] = l
    # sensitivity 2: forest without distance, sample keeping projects without distance
    X2, W2 = matrizes(todos, com_dist=False)
    g2 = {"norte": (todos.regiao == "N").values, "fora_do_norte": (todos.regiao != "N").values}
    sem_dist = efeitos(ajusta(todos.agua_meio.to_numpy(float), todos.tempo_entrada.to_numpy(float), X2, W2, SEMENTE), X2, g2)
    sem_dist["n"] = len(todos)
    # sensitivity 3: OLS by stratum under four adjustment forms
    linear = {}
    for nome, m in (("norte", s.regiao == "N"), ("fora_do_norte", s.regiao != "N")):
        q = s[m]
        y, t = q.agua_meio.to_numpy(float), q.tempo_entrada.to_numpy(float)
        reg = pd.get_dummies(q.regiao, drop_first=True).astype(float).T.to_numpy()
        ano_fe = pd.get_dummies(q.ano_criacao.astype(int), drop_first=True).astype(float).T.to_numpy()
        uf_fe = pd.get_dummies(q.uf, drop_first=True).astype(float).T.to_numpy()
        formas = {"linear": [q.ano_criacao.to_numpy(float), q.log_tamanho.to_numpy(float), *reg],
                  "linear_com_distancia": [q.ano_criacao.to_numpy(float), q.log_tamanho.to_numpy(float), q.log_dist.to_numpy(float), *reg],
                  "efeito_fixo_ano": [q.log_tamanho.to_numpy(float), *reg, *ano_fe],
                  "efeito_fixo_ano_e_uf": [q.log_tamanho.to_numpy(float), q.log_dist.to_numpy(float), *ano_fe, *uf_fe]}
        linear[nome] = {}
        for f, cols in formas.items():
            b, se = ols(y, t, np.column_stack(cols))
            linear[nome][f] = {"efeito": round(b, 6), "ic95": [round(b - 1.96 * se, 6), round(b + 1.96 * se, 6)], "n": int(m.sum())}
    N, F = linhas["norte"], linhas["fora_do_norte"]
    cond = {"intervalos_separados": N["ic95"][0] > F["ic95"][1] or F["ic95"][0] > N["ic95"][1],
            "norte_passa_testes": N["passa_testes"], "fora_passa_testes": F["passa_testes"],
            "sinal_mantido_sem_distancia": bool(np.sign(sem_dist["norte"]["efeito"]) == np.sign(N["efeito"]) and
                                                np.sign(sem_dist["fora_do_norte"]["efeito"]) == np.sign(F["efeito"])),
            "sinal_mantido_nas_quatro_formas": all(np.sign(linear[g][f]["efeito"]) == np.sign(linhas[g]["efeito"])
                                                   for g in linear for f in linear[g])}
    res = {"n": len(s), "plano_sha256": PLANO, "media_resultado": round(float(Y.mean()), 6), "efeitos": linhas,
           "sem_distancia": sem_dist, "linear_por_estrato": linear, "condicoes": cond, "achado_mantido": all(cond.values())}
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"n": len(s), "condicoes": cond, "achado_mantido": all(cond.values())}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:6])
