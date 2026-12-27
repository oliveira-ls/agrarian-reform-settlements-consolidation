"""Article 3, section 9: what field sampling decides without the uniform prior, and the capacity indicator.

1. Prior-free sample size. With n of the N families drawn at random without replacement (N the SIPRA capacity), the
   state is decided when the exact one-sided hypergeometric test of K = floor(N / 2) rejects at 5% in the direction of
   the sample count. For a true share at distance delta from the cutoff, the probability of the correct decision is
   the power at K = ceil((0.5 + delta) N). Reported, per undetermined project: the smallest n with power of at least
   0.9 (at most N), for delta 0.1, 0.2 and 0.3, its quartiles and how many projects need at most 40 plots, the largest
   option of section 9.
2. Class of priors. For the allocation chosen under the uniform prior at 4,393 forms (bounded vacancy, no fixed
   cost), the expected number of projects decided (posterior probability of majority deprivation >= 0.9 or <= 0.1)
   under Beta(a, b) priors truncated to the identified interval, with the likelihood of section 9 (hypergeometric when
   n exceeds 10% of the families, binomial otherwise). The uniform member reproduces the registered curve.
3. Capacity indicator (protocol, section 9): projects whose CNEFE private dwellings exceed the SIPRA capacity.

Usage: python3 sem_priori.py TABELA_K.parquet SIPRA.csv MALHA_ASSENT.csv OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import betainc, betaln, gammaln
from scipy.stats import beta as beta_dist, hypergeom

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import nucleo21 as nu

K, TETO, OPCOES, LIMIAR = "1.48", 4393, (0, 5, 10, 20, 40), 0.9
PRIORIS = {"uniforme": (1, 1), "jeffreys": (0.5, 0.5), "centrada": (2, 2), "baixa": (1, 2), "alta": (2, 1)}


def n_sem_priori(N, delta, alfa=0.05, alvo=0.9):
    N = int(N)
    k0, k1 = N // 2, int(np.ceil((0.5 + delta) * N))
    if k1 > N or N < 2:
        return None
    for n in range(1, N + 1):
        y = np.arange(n + 1)
        crit = y[hypergeom.sf(y - 1, N, k0, n) <= alfa]
        if len(crit) and hypergeom.sf(crit[0] - 1, N, k1, n) >= alvo:
            return n
    return None


def decidido_beta(lo, hi, n, N, a, b):
    if n == 0 or hi - lo <= 1e-12:
        return 0.0
    if N and n > 0.1 * N:
        N = int(N)
        k0, k1 = int(np.ceil(lo * N - 1e-9)), int(np.floor(hi * N + 1e-9))
        if k1 < k0:
            return 0.0
        Kv = np.arange(k0, k1 + 1)
        w = beta_dist.pdf((Kv + 0.5) / (N + 1), a, b)
        w = w / w.sum()
        y = np.arange(n + 1)
        L = hypergeom.pmf(y[:, None], N, Kv[None, :], n)
        py = L @ w
        acima = Kv >= 0.5 * N
        post = np.where(py > 0, (L[:, acima] @ w[acima]) / np.where(py > 0, py, 1), 0)
        return float(np.sum(py * ((post >= LIMIAR) | (post <= 1 - LIMIAR))))
    y = np.arange(n + 1)
    A, Bb = y + a, n - y + b
    massa = betainc(A, Bb, hi) - betainc(A, Bb, lo)
    norm0 = betainc(a, b, hi) - betainc(a, b, lo)
    py = np.exp(gammaln(n + 1) - gammaln(y + 1) - gammaln(n - y + 1) + betaln(A, Bb) - betaln(a, b)) * massa / norm0
    acima = betainc(A, Bb, hi) - betainc(A, Bb, min(max(lo, 0.5), hi))
    post = np.where(massa > 0, acima / np.where(massa > 0, massa, 1), 0.0) if hi > 0.5 else np.zeros(n + 1)
    return float(np.sum(py * ((post >= LIMIAR) | (post <= 1 - LIMIAR))))


def main(tabela, sipra, malha, out):
    t = pd.read_parquet(tabela).merge(pd.read_csv(sipra, usecols=["cd_sipra", "capacidade"]), on="cd_sipra")
    nd = t[t[f"estado_agua_k{K}"] == 1].reset_index(drop=True)
    lo, hi, cap = nd[f"agua_lo_k{K}"].to_numpy(), nd[f"agua_hi_k{K}"].to_numpy(), nd.capacidade.to_numpy()
    res = {"projetos_nao_determinados": len(nd), "n_sem_priori": {}}
    for d in (0.1, 0.2, 0.3):
        tab = {N: n_sem_priori(N, d) for N in np.unique(cap)}
        n = np.array([tab[N] if tab[N] is not None else np.nan for N in cap], float)
        res["n_sem_priori"][str(d)] = {"quartis_n": [float(v) for v in np.nanpercentile(n, [25, 50, 75])],
                                       "projetos_ate_40": int((n <= 40).sum()), "projetos_sem_n": int(np.isnan(n).sum())}
    val = np.array([[sum(nu.medidas(a, b, m, N)) for m in OPCOES] for a, b, N in zip(lo, hi, cap)])
    lotes = np.minimum(np.array(OPCOES)[None, :], cap[:, None])
    custos = np.where(lotes > 0, lotes, 0).astype(int)
    _, sel = nu.mochila(val, custos, TETO)
    n_sel = lotes[np.arange(len(nd)), sel]
    res["visitados"] = int((n_sel > 0).sum())
    res["decididos_por_priori"] = {nome: round(sum(decidido_beta(a_, b_, int(n), N, *ab) for a_, b_, n, N in zip(lo, hi, n_sel, cap)), 1)
                                   for nome, ab in PRIORIS.items()}
    m = pd.read_csv(malha, usecols=["cd_sipra", "dom_sobre_capacidade"])
    m = m[m.cd_sipra.isin(t.cd_sipra)]
    r = m.dom_sobre_capacidade.replace([np.inf, -np.inf], np.nan)
    res["capacidade"] = {"projetos": int(r.notna().sum()), "acima_da_capacidade": int((r > 1).sum()),
                         "fracao_acima": round(float((r > 1).mean()), 4), "razao_mediana": round(float(r.median()), 3),
                         "razao_p90": round(float(r.quantile(0.9)), 3)}
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
