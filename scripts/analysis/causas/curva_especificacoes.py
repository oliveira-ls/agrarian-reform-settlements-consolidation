#!/usr/bin/env python3
"""Successive approximation to the signal of H1 (entry time -> infrastructure deprivation): a specification curve.

Every data-cleaning choice that the audit flagged as a possible noise source becomes an axis with its options. For
each combination, the effect of one more year of entry time on the outcome is estimated by OLS with the adjustment set
of the validated graph (year of creation, log size, region dummies when the sample spans regions), with HC1 standard
errors. Signal is read where the sign is stable and the interval excludes zero across neighbouring specifications, and
where the effect holds or grows as cleaning gets stricter. An effect that fades as noise is removed is an artefact.
No causal claim: the full refutations run later, only on the region of the specification space where the signal holds.

Usage: python curva_especificacoes.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv OUT_DIR
"""

import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estima import dados  # noqa: E402

FORMAS = {"todas": None, "disputadas": {"Desapropriação", "Compra e Venda", "Adjudicação"}, "desapropriacao": {"Desapropriação"}}
PISOS = {"0": 0.0, "30d": 30 / 365.25, "180d": 180 / 365.25}
TETOS = {"10a": 10.0, "25a": 25.0}
REGIOES = {"Brasil": None, "Norte": {"N"}, "fora_do_Norte": {"NE", "CO", "SE", "S"}}


def ols(y, t, X):
    A = np.column_stack([np.ones(len(y)), t, X])
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    e = y - A @ beta
    n, k = A.shape
    inv = np.linalg.pinv(A.T @ A)
    cov = inv @ (A.T * (e ** 2)) @ A @ inv * n / max(1, n - k)
    se = float(np.sqrt(cov[1, 1]))
    return float(beta[1]), se


def main(unidades, cadastro, perimetros, recorte, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    d = dados(unidades, cadastro, perimetros, recorte)
    u = {x["id"]: x for x in json.load(open(unidades, encoding="utf-8"))["unidades"]}
    ag = d.cd_sipra.map(lambda c: u[c]["itens"]["agua"]["variantes"]["k1.48"])
    lo, hi = ag.map(lambda v: v["lo"]), ag.map(lambda v: v["hi"])
    larg = hi - lo
    en = d.cd_sipra.map(lambda c: u[c]["itens"]["energia"]["ponto"])
    ac = d.cd_sipra.map(lambda c: u[c]["itens"]["acesso"]["ponto"])
    forma = d.merge(pq.read_table(perimetros, columns=["cd_sipra", "forma_obte"]).to_pandas().drop_duplicates("cd_sipra"),
                    on="cd_sipra", how="left").forma_obte.values
    amazonas = (d.uf == "AM").values
    resultados = {
        "agua_estado_nao_atendido": d.agua_na.astype(float),
        "agua_meio_larg_0.1": ((lo + hi) / 2).where(larg <= 0.1),
        "agua_meio_larg_0.2": ((lo + hi) / 2).where(larg <= 0.2),
        "agua_meio_larg_0.3": ((lo + hi) / 2).where(larg <= 0.3),
        "energia_ponto": en,
        "energia_ponto_sem_AM": en.where(~amazonas),
        "acesso_ponto_com_lacuna": ac,
        "acesso_ponto_sem_lacuna": ac.where(~d.lacuna),
    }
    linhas = []
    for (fn, fs), (pn, pv), (tn, tv), (rn, rs) in itertools.product(FORMAS.items(), PISOS.items(), TETOS.items(), REGIOES.items()):
        m = (d.tempo_entrada > pv) & (d.tempo_entrada <= tv)
        if fs:
            m &= pd.Series(forma, index=d.index).isin(fs)
        if rs:
            m &= d.regiao.isin(rs)
        for yn, y in resultados.items():
            mm = m & y.notna() & d.ano_criacao.notna() & d.log_tamanho.notna()
            if mm.sum() < 150:
                continue
            X = [d.loc[mm, "ano_criacao"].to_numpy(float), d.loc[mm, "log_tamanho"].to_numpy(float)]
            if rs is None or len(rs) > 1:
                X += [x for x in pd.get_dummies(d.loc[mm, "regiao"], drop_first=True).astype(float).T.to_numpy()]
            b, se = ols(y[mm].to_numpy(float), d.loc[mm, "tempo_entrada"].to_numpy(float), np.column_stack(X))
            linhas.append({"forma": fn, "piso": pn, "teto": tn, "regiao": rn, "resultado": yn, "n": int(mm.sum()),
                           "efeito_por_ano": b, "ic_lo": b - 1.96 * se, "ic_hi": b + 1.96 * se, "media": float(y[mm].mean())})
    t = pd.DataFrame(linhas)
    t["significativo"] = (t.ic_lo * t.ic_hi) > 0
    t["efeito_relativo_10_anos"] = 10 * t.efeito_por_ano / t.media.replace(0, np.nan)
    t.to_csv(out / "curva_especificacoes.csv", index=False)
    resumo = []
    for (yn, rn), g in t.groupby(["resultado", "regiao"]):
        sinal = np.sign(g.efeito_por_ano.median())
        resumo.append({"resultado": yn, "regiao": rn, "especificacoes": len(g), "mediana_efeito_por_ano": round(float(g.efeito_por_ano.median()), 5),
                       "mesmo_sinal": round(float((np.sign(g.efeito_por_ano) == sinal).mean()), 3),
                       "significativas_mesmo_sinal": round(float(((np.sign(g.efeito_por_ano) == sinal) & g.significativo).mean()), 3),
                       "efeito_estrito": round(float(g[(g.forma == "desapropriacao") & (g.piso == "180d")].efeito_por_ano.median()), 5)
                       if ((g.forma == "desapropriacao") & (g.piso == "180d")).any() else None,
                       "efeito_frouxo": round(float(g[(g.forma == "todas") & (g.piso == "0")].efeito_por_ano.median()), 5)
                       if ((g.forma == "todas") & (g.piso == "0")).any() else None,
                       "mediana_relativa_10_anos": round(float(g.efeito_relativo_10_anos.median()), 3)})
    r = pd.DataFrame(resumo).sort_values(["regiao", "resultado"])
    r.to_csv(out / "curva_resumo.csv", index=False)
    print(r.to_string(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:6])
