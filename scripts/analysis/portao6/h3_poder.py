"""Article 3, H3: smallest detectable gain at the size of the confirmatory part, by simulation.

The real structure is kept (purity, legal class, split and components). The synthetic outcome follows the purity
model fitted in the exploratory part (gate 6 coefficients) plus an effect beta on the logit for the projects before
the legal deadline. For each beta, models A (purity spline) and B (spline plus legal class) are refitted in the
exploratory part and the gain in mean log loss is evaluated in the confirmatory part with a percentile bootstrap over
components, as in the registered test. Power is the share of replicates whose 95% interval lies above zero.

Monte Carlo error: each power carries a Wilson 95% interval over the replicates, and the smallest gain with power 0.8
is reported both at the point estimate and at the lower end of that interval.

Usage: python3 h3_poder.py TABELA.parquet DIVISAO.csv SIPRA.csv REGISTRO.json OUT.json [REPLICAS]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
from portao6 import REF, logloss, spline

BETAS, REPLICAS, BOOT, SEMENTE = (0.0, 0.25, 0.5, 0.75, 1.0, 1.5, 1.75, 2.0), 200, 300, 20261127


def dados(tabela, divisao, sipra, registro):
    R = json.load(open(registro))
    t = pd.read_parquet(tabela).merge(pd.read_csv(divisao)[["cd_sipra", "parte", "componente"]], on="cd_sipra")
    t = t.merge(pd.read_csv(sipra, usecols=["cd_sipra", "data_criacao"]), on="cd_sipra")
    v = pd.to_datetime(t.data_criacao, dayfirst=True) + pd.DateOffset(years=15)
    classe = np.where(v <= pd.Timestamp(2017, 6, 1), "vencido_ate_2017", np.where(v <= REF, "vencido_depois_2017", "antes_do_prazo"))
    X = spline(t.pureza_min_media, R["h3"]["nos_pureza"])
    cl = np.column_stack([(classe == c).astype(float) for c in R["h3"]["classes_dummies"]])
    eta = R["h3"]["A"]["intercepto"] + X @ np.asarray(R["h3"]["A"]["coef"])
    return X, cl, (classe == "antes_do_prazo").astype(float), eta, (t.parte == "exploratoria").to_numpy(), (t.parte == "confirmatoria").to_numpy(), t.componente.to_numpy()


def replica(args):
    X, cl, antes, eta, e, c, comp, beta, semente = args
    rng = np.random.default_rng(semente)
    y = (rng.random(len(eta)) < 1 / (1 + np.exp(-(eta + beta * antes)))).astype(float)
    XB = np.column_stack([X, cl])
    mA = LogisticRegression(C=1e6, max_iter=5000).fit(X[e], y[e])
    mB = LogisticRegression(C=1e6, max_iter=5000).fit(XB[e], y[e])
    qA, qB, yc = mA.predict_proba(X[c])[:, 1], mB.predict_proba(XB[c])[:, 1], y[c]
    g = lambda i: logloss(yc[i], qA[i]) - logloss(yc[i], qB[i])
    u, inv = np.unique(comp[c], return_inverse=True)
    membros = [np.flatnonzero(inv == k) for k in range(len(u))]
    est = [g(np.concatenate([membros[k] for k in rng.integers(0, len(u), len(u))])) for _ in range(BOOT)]
    return g(np.arange(len(yc))), float(np.quantile(est, 0.025)) > 0


def wilson(k, n, z=1.959964):
    p = k / n
    c, h = (p + z * z / (2 * n)) / (1 + z * z / n), z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return [round(float(c - h), 3), round(float(c + h), 3)]


def main(tabela, divisao, sipra, registro, out, replicas=None):
    global REPLICAS
    REPLICAS = int(replicas) if replicas else REPLICAS
    assert REPLICAS <= 1000, "seeds are SEMENTE + 1000 * beta index + replicate"
    X, cl, antes, eta, e, c, comp = dados(tabela, divisao, sipra, registro)
    tarefas = [(X, cl, antes, eta, e, c, comp, b, SEMENTE + 1000 * i + r) for i, b in enumerate(BETAS) for r in range(REPLICAS)]
    with ProcessPoolExecutor() as ex:
        rs = list(ex.map(replica, tarefas, chunksize=10))
    res = {"replicas": REPLICAS, "bootstrap": BOOT, "por_beta": []}
    for i, b in enumerate(BETAS):
        bloco = rs[i * REPLICAS:(i + 1) * REPLICAS]
        res["por_beta"].append({"beta": b, "ganho_medio": round(float(np.mean([x[0] for x in bloco])), 5),
                                "poder": round(float(np.mean([x[1] for x in bloco])), 3),
                                "poder_wilson95": wilson(int(sum(x[1] for x in bloco)), len(bloco))})
    ok = [x for x in res["por_beta"] if x["poder"] >= 0.8]
    seguro = [x for x in res["por_beta"] if x["poder_wilson95"][0] >= 0.8]
    res["menor_ganho_com_poder_0_8"] = ok[0]["ganho_medio"] if ok else None
    res["menor_ganho_com_poder_0_8_no_limite_inferior"] = seguro[0]["ganho_medio"] if seguro else None
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:7])
