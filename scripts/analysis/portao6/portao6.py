"""Gate 6 of Article 3 protocol 2.1: what is fixed in the exploratory part, before the confirmatory part is opened.

Only exploratory projects are read for any fit (checked by assertion). Fixed and written to a JSON file:
- H2: fase 07 among the overdue projects (fase 10 out), model A with a natural cubic spline of age (4 degrees of
  freedom, knots from the exploratory part) and model B with A plus a ridge-penalized intercept per
  Superintendencia, the penalty chosen by 5-fold cross-validation grouped by connected component (log-loss).
- H3: undetermined water state, model A with a natural cubic spline of the project minimum purity (4 degrees of
  freedom) and model B with A plus the legal class, both with a negligible L2 term (C = 1e6) because minimum purity 0
  determines the state.
- Pure-sector projects: at least 90% of the dwellings in tracts where the project holds a minimum purity of 0.9.
- Auxiliary water model: weighted least squares of the central water deprivation on central energy and access and
  Superintendencia, in the exploratory pure-sector projects, with weights 1 / P(pure) from a logistic model of
  creation year, log dwellings, distance to town and Superintendencia fitted on all exploratory projects; residual
  standard deviation and the range of P(pure) in the subset (reach of the model).
- Composite measure: loadings of the first principal component of the three standardized central deprivations in the
  exploratory pure-sector projects, with means and standard deviations.

Usage: python3 portao6.py TABELA.parquet DIVISAO.csv SIPRA.csv RECORTE.csv PECAS.parquet SETOR_MALHA.parquet CENSO_DOM1.parquet OUT.json
"""
import json
import sys

import numpy as np
import pandas as pd
from patsy import dmatrix
from scipy.optimize import minimize
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), "..", "portao7"))
import nucleo21 as nu

REF, SEMENTE, PURO = pd.Timestamp(2026, 11, 3), 20261112, 0.90
LAMBDAS = np.logspace(-3, 3, 13)


def spline(x, nos):
    return np.asarray(dmatrix(f"cr(x, knots={tuple(nos[1:-1])}, lower_bound={nos[0]}, upper_bound={nos[-1]}, constraints='center') - 1",
                              {"x": np.clip(x, nos[0], nos[-1])}))


def nos(x):
    return [float(v) for v in np.quantile(x, [0, 0.25, 0.5, 0.75, 1])]


def logloss(y, p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def logit_ridge(X, Z, y, lam):
    """Logistic regression with intercept, unpenalized X and ridge penalty lam on Z."""
    A = np.column_stack([np.ones(len(y)), X, Z])
    k = 1 + X.shape[1]

    def f(b):
        eta = A @ b
        return np.sum(np.logaddexp(0, eta) - y * eta) + lam * np.sum(b[k:] ** 2), A.T @ (1 / (1 + np.exp(-eta)) - y) + np.r_[np.zeros(k), 2 * lam * b[k:]]

    return minimize(f, np.zeros(A.shape[1]), jac=True, method="L-BFGS-B").x


def prediz(b, X, Z):
    return 1 / (1 + np.exp(-(np.column_stack([np.ones(len(X)), X, Z]) @ b)))


def main(tabela, divisao, sipra, recorte, pecas, setor_malha, censo1, out):
    t = pd.read_parquet(tabela).merge(pd.read_csv(divisao)[["cd_sipra", "parte", "componente", "sr_componente"]], on="cd_sipra")
    s = pd.read_csv(sipra, usecols=["cd_sipra", "data_criacao", "fase", "ano_criacao"])
    t = t.merge(s, on="cd_sipra").merge(pd.read_csv(recorte, usecols=["cd_sipra", "d_cidade_km"]), on="cd_sipra", how="left")
    e = t[t.parte == "exploratoria"].reset_index(drop=True)
    assert (e.parte == "exploratoria").all() and len(e) == 2085
    dc = pd.to_datetime(e.data_criacao, dayfirst=True)
    e["idade"] = (REF - dc).dt.days / 365.25
    v15 = dc + pd.DateOffset(years=15)
    e["classe"] = np.where(v15 <= pd.Timestamp(2017, 6, 1), "vencido_ate_2017", np.where(v15 <= REF, "vencido_depois_2017", "antes_do_prazo"))
    sr = pd.get_dummies(e.sr_componente).astype(float)
    res = {"projetos_exploratoria": len(e)}

    # H2
    h = e[(e.classe != "antes_do_prazo") & (e.fase != 10)]
    Z = sr.loc[h.index].to_numpy()
    h = h.reset_index(drop=True)
    y = (h.fase == 7).to_numpy(float)
    kn = nos(h.idade)
    X = spline(h.idade, kn)
    rng = np.random.default_rng(SEMENTE)
    comps = h.componente.unique()
    dobra = dict(zip(comps, rng.permutation(len(comps)) % 5))
    f = h.componente.map(dobra).to_numpy()
    cv = []
    for lam in LAMBDAS:
        perdas = [logloss(y[f == k], prediz(logit_ridge(X[f != k], Z[f != k], y[f != k], lam), X[f == k], Z[f == k])) for k in range(5)]
        cv.append(float(np.mean(perdas)))
    lam = float(LAMBDAS[int(np.argmin(cv))])
    bA = logit_ridge(X, np.zeros((len(y), 0)), y, 0.0)
    bB = logit_ridge(X, Z, y, lam)
    res["h2"] = {"projetos": len(h), "fase07": int(y.sum()), "nos_idade": kn, "lambda_escolhido": lam,
                 "perda_cv_por_lambda": dict(zip([float(l) for l in LAMBDAS], cv)), "coef_A": bA.tolist(), "coef_B": bB.tolist(),
                 "superintendencias": list(sr.columns)}

    # H3
    ynd = (e.estado_agua == 1).to_numpy(float)
    # about 40% of the projects have minimum purity 0, so the inner knots are the quartiles of the positive values
    pos = e.pureza_min_media[e.pureza_min_media > 0]
    kp = [0.0] + [float(v) for v in np.quantile(pos, [0.25, 0.5, 0.75])] + [float(e.pureza_min_media.max())]
    XA = spline(e.pureza_min_media, kp)
    cl = pd.get_dummies(e.classe, drop_first=True).astype(float)
    mA = LogisticRegression(C=1e6, max_iter=5000).fit(XA, ynd)
    mB = LogisticRegression(C=1e6, max_iter=5000).fit(np.column_stack([XA, cl.to_numpy()]), ynd)
    res["h3"] = {"projetos": len(e), "nao_determinados": int(ynd.sum()), "nos_pureza": kp, "classes_dummies": list(cl.columns),
                 "A": {"intercepto": float(mA.intercept_[0]), "coef": mA.coef_[0].tolist()},
                 "B": {"intercepto": float(mB.intercept_[0]), "coef": mB.coef_[0].tolist()}}

    # pure-sector projects (minimum purity by piece)
    pc = pd.read_parquet(pecas)
    pc = pc[pc.cd_sipra.isin(e.cd_sipra) & (pc.dom > 0)]
    pc = pc.merge(pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"}), on="setor", how="left")
    o = pd.read_parquet(censo1, columns=["CD_setor", "V00001"])
    o["o_s"] = pd.to_numeric(o.V00001, errors="coerce")
    pc = pc.merge(o[["CD_setor", "o_s"]], left_on=pc.setor.str[:15], right_on="CD_setor", how="left")
    pc["d_s"] = np.maximum(pc.d_s.fillna(pc.dom), pc.groupby("setor").dom.transform("sum"))
    fmin, _ = nu.pureza_vacancia(pc.dom, pc.d_s, pc.o_s)
    pc["puro_dom"] = pc.dom * (fmin >= PURO)
    g = pc.groupby("cd_sipra")[["puro_dom", "dom"]].sum()
    e["puro"] = e.cd_sipra.map(g.puro_dom / g.dom >= PURO).fillna(False).astype(bool)

    # auxiliary water model
    W = np.column_stack([e.ano_criacao, np.log(e.dom), e.d_cidade_km.fillna(e.d_cidade_km.median()), sr.to_numpy()])
    prop = LogisticRegression(C=1e6, max_iter=5000).fit(W, e.puro).predict_proba(W)[:, 1]
    p = e[e.puro].copy()
    p["agua_c"], p["energia_c"], p["acesso_c"] = (p.agua_lo + p.agua_hi) / 2, p.energia, p.acesso
    w = 1 / prop[e.puro.to_numpy()]
    srp = sr[e.puro.to_numpy()]
    srp = srp.loc[:, srp.sum() > 0]
    A = np.column_stack([np.ones(len(p)), p.energia_c, p.acesso_c, srp.iloc[:, 1:].to_numpy()])
    sw = np.sqrt(w)
    beta, *_ = np.linalg.lstsq(A * sw[:, None], p.agua_c.to_numpy() * sw, rcond=None)
    resid = p.agua_c.to_numpy() - A @ beta
    res["modelo_auxiliar"] = {"projetos_puros": int(len(p)), "coef": dict(zip(["intercepto", "energia", "acesso"] + list(srp.columns[1:]), beta.tolist())),
                              "dp_residual_ponderado": float(np.sqrt(np.sum(w * resid ** 2) / np.sum(w))),
                              "alcance_p_puro": [float(prop[e.puro.to_numpy()].min()), float(prop[e.puro.to_numpy()].max())],
                              "propensao_variaveis": ["ano_criacao", "log_domicilios", "d_cidade_km"] + list(sr.columns)}

    # composite measure
    M = p[["agua_c", "energia_c", "acesso_c"]].to_numpy()
    mu, dp = M.mean(axis=0), M.std(axis=0, ddof=1)
    val, vec = np.linalg.eigh(np.cov((M - mu) / dp, rowvar=False))
    v = vec[:, -1] * np.sign(vec[:, -1].sum())
    res["medida_composta"] = {"cargas": dict(zip(["agua", "energia", "acesso"], v.tolist())), "medias": mu.tolist(), "desvios": dp.tolist(),
                              "fracao_variancia": float(val[-1] / val.sum())}
    res["h4"] = {"criterio": "ao menos uma das tres correlacoes parciais com intervalo de bootstrap de 98,33% que exclui zero (Bonferroni)",
                 "bootstrap": {"reamostras": 2000, "semente": 20261113}}
    open(out, "w").write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({k: (v if k in ("projetos_exploratoria",) else {kk: vv for kk, vv in v.items() if kk in ("projetos", "fase07", "lambda_escolhido", "nao_determinados", "projetos_puros", "dp_residual_ponderado", "alcance_p_puro", "cargas", "fracao_variancia", "coef")}) for k, v in res.items() if k != "h4"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:9])
