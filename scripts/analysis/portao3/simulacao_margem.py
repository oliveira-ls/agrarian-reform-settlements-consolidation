"""Gate 3 of Article 3: simulation with measurement error of +-0.10 and synthetic deprivation, no real data.

Each replicate draws, for N projects, a true deprivation fraction c, a measurement error e uniform in [-ERRO, ERRO]
(e > 0 is commission: the measure sees less deprivation than there is), the measured point m = clip(c - e) and an
interval [m - a, m + b] with half-widths a, b uniform in [0, MEIA] (the 0 and 500 m bands of energy, the 4 and 6 km
distances of access). A project is "atendido" when hi + M < corte, with M the commission margin added to the upper
limit, and the outcome is a false "atendido" when c >= corte. Reports, for each margin and cut, the mean and maximum
count of false "atendido" over the replicates and the share of projects declared "atendido", plus the adversarial
case with every error at +ERRO and no interval width.

Usage: python3 simulacao_margem.py OUT.json [N_PROJETOS]
"""
import json
import sys

import numpy as np

N, REPLICAS, SEMENTE, ERRO, MEIA = 7135, 200, 20261114, 0.10, 0.15
MARGENS = (0.0, 0.025, 0.05, 0.075, 0.10, 0.125)
CORTES = (0.3, 0.5, 0.7)
VERDADES = {"uniforme": lambda r, n: r.uniform(0, 1, n), "beta_0.5_2": lambda r, n: r.beta(0.5, 2, n)}


def replica(rng, verdade):
    c = VERDADES[verdade](rng, N)
    e = rng.uniform(-ERRO, ERRO, N)
    m = np.clip(c - e, 0, 1)
    hi = np.clip(m + rng.uniform(0, MEIA, N), 0, 1)
    return c, hi


def main(out, n=None):
    global N
    N = int(n) if n else N
    rng = np.random.default_rng(SEMENTE)
    res = {"parametros": {"projetos": N, "replicas": REPLICAS, "semente": SEMENTE, "erro": ERRO, "meia_largura_max": MEIA}}
    for verdade in VERDADES:
        sims = [replica(rng, verdade) for _ in range(REPLICAS)]
        tab = []
        for corte in CORTES:
            for M in MARGENS:
                falso = np.array([np.sum((hi + M < corte) & (c >= corte)) for c, hi in sims])
                atend = np.array([np.mean(hi + M < corte) for c, hi in sims])
                tab.append({"corte": corte, "margem": M, "falso_atendido_media": round(float(falso.mean()), 2),
                            "falso_atendido_max": int(falso.max()), "fracao_atendido": round(float(atend.mean()), 4)})
        res[verdade] = tab
    c = np.linspace(0, 1, 100001)
    res["adversario"] = [{"corte": k, "margem": M, "falso_atendido": int(np.sum((np.clip(c - ERRO, 0, 1) + M < k) & (c >= k)))}
                         for k in CORTES for M in MARGENS]
    open(out, "w").write(json.dumps(res, ensure_ascii=False, indent=1))
    for linha in res["uniforme"]:
        if linha["corte"] == 0.5:
            print(linha)
    print([a for a in res["adversario"] if a["corte"] == 0.5])


if __name__ == "__main__":
    main(*sys.argv[1:3])
