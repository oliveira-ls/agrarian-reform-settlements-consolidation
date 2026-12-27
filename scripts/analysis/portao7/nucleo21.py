"""Core computations of Article 3 protocol 2.1, sections 6 to 9, used by the gate 7 check and later by the real run.

Section 6: own purity with vacancy bounds, ecological bounds of the deprivation share, project interval, item states with
cut and margin. Section 7: Alkire-Foster M0 with bounds. Section 8: partial correlations of the three deprivations
given covariates, with component bootstrap. Section 9: expected information gain and expected value of sample
information of the water state under a uniform prior on the identified interval, binomial or hypergeometric likelihood,
and the exact multiple-choice knapsack by dynamic programming.
"""
import numpy as np
from scipy.special import betainc, betaln, gammaln
from scipy.stats import hypergeom

CORTE = 0.5


def pureza_vacancia(d_p, d_s, o_s):
    """Bounds of the project share of occupied dwellings in a tract. v_s = max(0, d_s - o_s) vacant CNEFE dwellings;
    f_min puts all of them in the project, f_max none. Without a usable occupied count, the proportional rule d_p/d_s
    is both bounds."""
    d_p, d_s, o_s = (np.asarray(x, float) for x in (d_p, d_s, o_s))
    ok = np.isfinite(o_s) & (o_s > 0)
    v = np.maximum(0.0, d_s - np.where(ok, o_s, d_s))
    den = np.where(ok, o_s, 1.0)
    prop = np.clip(d_p / np.maximum(d_s, 1e-12), 0, 1)
    f_min = np.where(ok, np.clip((d_p - v) / den, 0, 1), prop)
    f_max = np.where(ok, np.clip(d_p / den, 0, 1), prop)
    return f_min, np.maximum(f_min, f_max)


def pureza_vacancia_k(d_p, d_s, o_s, k):
    """Minimum purity under the bounded-vacancy assumption: the project's vacancy rate is at most k times the rate of
    the rest of the tract, so v_p <= min(d_p, v_s, k d_p v_s / (k d_p + d_s - d_p)). k = inf gives pureza_vacancia."""
    d_p, d_s, o_s = (np.asarray(x, float) for x in (d_p, d_s, o_s))
    if np.isinf(k):
        return pureza_vacancia(d_p, d_s, o_s)[0]
    ok = np.isfinite(o_s) & (o_s > 0)
    v = np.maximum(0.0, d_s - np.where(ok, o_s, d_s))
    vp = np.minimum(np.minimum(d_p, v), k * d_p * v / np.maximum(k * d_p + d_s - d_p, 1e-12))
    prop = np.clip(d_p / np.maximum(d_s, 1e-12), 0, 1)
    return np.where(ok, np.clip((d_p - vp) / np.where(ok, o_s, 1.0), 0, 1), prop)


def limites_mistura(p, f):
    """Ecological (Duncan-Davis) bounds of the project share under tract share p and project purity f."""
    p, f = np.asarray(p, float), np.asarray(f, float)
    pos = f > 0
    fs = np.where(pos, f, 1.0)
    lo = np.where(pos, np.maximum(0.0, (p - 1 + fs) / fs), 0.0)
    hi = np.where(pos, np.minimum(1.0, p / fs), 1.0)
    return lo, hi


def intervalo_projeto(proj, p, d_p, f_min, f_max, n_proj):
    """Project interval: weighted mean of the piece bounds (weights d_p) at each purity extreme, then the union of the
    two extremes. Since lo(f) increases and hi(f) decreases in f, the union equals the interval at f_min."""
    w = np.bincount(proj, d_p, n_proj)
    w = np.where(w > 0, w, np.nan)
    los, his = [], []
    for f in (f_min, f_max):
        lo, hi = limites_mistura(p, f)
        los.append(np.bincount(proj, lo * d_p, n_proj) / w)
        his.append(np.bincount(proj, hi * d_p, n_proj) / w)
    return np.minimum(*los), np.maximum(*his)


def estados(lo, hi, corte=CORTE, margem=0.0):
    """2 = nao atendido (lower bound above the cut), 0 = atendido (upper bound plus margin below the cut), 1 = nao
    determinado."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    return np.where(lo > corte, 2, np.where(hi + margem < corte, 0, 1))


def m0(estados_itens):
    """Alkire-Foster adjusted headcount with k = 1 and equal weights: mean share of items not met. Lower bound counts
    undetermined as met, upper bound as not met. estados_itens: array (projects, items) with codes of estados()."""
    e = np.asarray(estados_itens)
    return float((e == 2).mean()), float((e >= 1).mean())


def correlacoes_parciais(X, Z):
    """Correlations of the columns of X after removing the linear effect of Z (with intercept): partial correlations
    of each pair of items given the covariates. Returns the three pairwise values in the order (0,1), (0,2), (1,2)."""
    Z1 = np.column_stack([np.ones(len(Z)), Z])
    beta, *_ = np.linalg.lstsq(Z1, X, rcond=None)
    R = X - Z1 @ beta
    C = np.corrcoef(R, rowvar=False)
    return np.array([C[0, 1], C[0, 2], C[1, 2]])


def bootstrap_componentes(X, Z, comp, b, rng, nivel=0.95):
    """Percentile intervals of the three partial correlations, resampling connected components with replacement."""
    ucomp, inv = np.unique(comp, return_inverse=True)
    membros = [np.flatnonzero(inv == k) for k in range(len(ucomp))]
    est = np.empty((b, 3))
    for i in range(b):
        idx = np.concatenate([membros[k] for k in rng.integers(0, len(ucomp), len(ucomp))])
        est[i] = correlacoes_parciais(X[idx], Z[idx])
    a = (1 - nivel) / 2
    return np.nanquantile(est, a, axis=0), np.nanquantile(est, 1 - a, axis=0)


def _h2(p):
    p = np.clip(p, 1e-300, 1)
    q = np.clip(1 - p, 1e-300, 1)
    return np.where((p <= 1e-300) | (q <= 1e-300), 0.0, -(p * np.log2(p) + q * np.log2(q)))


def medidas_binomial(lo, hi, n):
    """EIG (bits) and EVSI (expected reduction of the misaddressing risk) for one project, uniform prior on [lo, hi]
    for q and n lots drawn with binomial likelihood."""
    if hi - lo <= 1e-12 or n == 0:
        return 0.0, 0.0
    m = max(lo, CORTE)
    p0 = 0.0 if hi <= CORTE else (hi - m) / (hi - lo)
    y = np.arange(n + 1)
    a, b = y + 1.0, n - y + 1.0
    i_lo, i_hi, i_m = betainc(a, b, lo), betainc(a, b, hi), betainc(a, b, min(max(m, lo), hi))
    massa = i_hi - i_lo
    logc = gammaln(n + 1) - gammaln(y + 1) - gammaln(n - y + 1)
    py = np.exp(logc + betaln(a, b)) * massa / (hi - lo)
    py_ok = massa > 0
    post = np.where(py_ok, (i_hi - i_m) / np.where(py_ok, massa, 1), 0.0) if hi > CORTE else np.zeros(n + 1)
    eig = float(_h2(p0) - np.sum(py * _h2(post)))
    evsi = float(min(p0, 1 - p0) - np.sum(py * np.minimum(post, 1 - post)))
    return eig, evsi


def medidas_hipergeometrica(lo, hi, n, N):
    """Same measures with a finite population of N families: K families in deprivation, uniform prior on the integers
    of [ceil(lo N), floor(hi N)] (the nearest integer when the range is empty), hypergeometric likelihood."""
    k0, k1 = int(np.ceil(lo * N - 1e-9)), int(np.floor(hi * N + 1e-9))
    if k1 < k0:
        k0 = k1 = int(round((lo + hi) / 2 * N))
    K = np.arange(k0, k1 + 1)
    if len(K) == 1 or n == 0:
        return 0.0, 0.0
    alvo = K >= CORTE * N
    p0 = alvo.mean()
    y = np.arange(n + 1)
    L = hypergeom.pmf(y[:, None], N, K[None, :], n)
    py = L.mean(axis=1)
    post = np.where(py > 0, (L[:, alvo].sum(axis=1) / len(K)) / np.where(py > 0, py, 1), 0.0)
    eig = float(_h2(p0) - np.sum(py * _h2(post)))
    evsi = float(min(p0, 1 - p0) - np.sum(py * np.minimum(post, 1 - post)))
    return eig, evsi


def medidas(lo, hi, n, N):
    """Binomial likelihood, or hypergeometric when n exceeds 10% of the N families (section 9). A project cannot have
    more lots drawn than families, so n is capped at N."""
    if N:
        n = min(n, int(N))
    if N and n > 0.1 * N:
        return medidas_hipergeometrica(lo, hi, n, int(N))
    return medidas_binomial(lo, hi, n)


def mochila(valores, custos, teto):
    """Exact multiple-choice knapsack: one option per project, maximize the sum of values with total integer cost at most
    teto. valores, custos: arrays (projects, options), option 0 must cost 0. Returns (best value, chosen option per
    project)."""
    valores, custos = np.asarray(valores, float), np.asarray(custos, int)
    n, k = valores.shape
    dp = np.zeros(teto + 1)
    escolha = np.zeros((n, teto + 1), np.int8)
    for i in range(n):
        novo = np.full(teto + 1, -np.inf)
        for j in range(k):
            c = custos[i, j]
            if c > teto:
                continue
            cand = np.full(teto + 1, -np.inf)
            cand[c:] = dp[: teto + 1 - c] + valores[i, j]
            melhor = cand > novo
            novo[melhor] = cand[melhor]
            escolha[i, melhor] = j
        dp = novo
    b = int(np.argmax(dp))
    sel = np.zeros(n, int)
    for i in range(n - 1, -1, -1):
        sel[i] = escolha[i, b]
        b -= custos[i, sel[i]]
    return float(dp.max()), sel
