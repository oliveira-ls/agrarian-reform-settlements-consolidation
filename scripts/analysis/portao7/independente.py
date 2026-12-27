"""Independent implementations for the gate 7 check of Article 3 protocol 2.1, written without reusing nucleo21.

- Section 9 binomial measures by numerical quadrature of the posterior over q.
- Section 9 hypergeometric measures by exact enumeration with integer binomial coefficients.
- Multiple-choice knapsack by mixed integer linear programming (HiGHS through scipy.optimize.milp).
- Project interval by brute force over a grid of purities inside [f_min, f_max], piece by piece.
- Partial correlations given covariates by the inverse of the joint covariance matrix.
"""
import math

import numpy as np
from scipy import integrate, sparse
from scipy.optimize import Bounds, LinearConstraint, milp

CORTE = 0.5


def _h(p):
    return 0.0 if p <= 0 or p >= 1 else -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


def binomial_quadratura(lo, hi, n):
    if hi - lo <= 1e-12 or n == 0:
        return 0.0, 0.0
    dens = 1.0 / (hi - lo)
    p0 = max(0.0, hi - max(lo, CORTE)) * dens
    eig, risco = _h(p0), min(p0, 1 - p0)
    opts = {"epsabs": 1e-14, "epsrel": 1e-12, "limit": 200}
    for y in range(n + 1):
        f = lambda q: math.comb(n, y) * q ** y * (1 - q) ** (n - y) * dens
        py = integrate.quad(f, lo, hi, **opts)[0]
        acima = integrate.quad(f, max(lo, CORTE), hi, **opts)[0] if hi > CORTE else 0.0
        post = acima / py if py > 0 else 0.0
        eig -= py * _h(post)
        risco -= py * min(post, 1 - post)
    return eig, risco


def hipergeometrica_enumeracao(lo, hi, n, N):
    k0, k1 = math.ceil(lo * N - 1e-9), math.floor(hi * N + 1e-9)
    if k1 < k0:
        k0 = k1 = round((lo + hi) / 2 * N)
    Ks = list(range(k0, k1 + 1))
    if len(Ks) == 1 or n == 0:
        return 0.0, 0.0
    tot = math.comb(N, n)
    p0 = sum(K >= CORTE * N for K in Ks) / len(Ks)
    eig, risco = _h(p0), min(p0, 1 - p0)
    for y in range(n + 1):
        lik = [math.comb(K, y) * math.comb(N - K, n - y) / tot for K in Ks]
        py = sum(lik) / len(Ks)
        if py <= 0:
            continue
        post = sum(l for l, K in zip(lik, Ks) if K >= CORTE * N) / len(Ks) / py
        eig -= py * _h(post)
        risco -= py * min(post, 1 - post)
    return eig, risco


def mochila_milp(valores, custos, teto):
    valores, custos = np.asarray(valores, float), np.asarray(custos, float)
    n, k = valores.shape
    c = -valores.ravel()
    uma = sparse.csr_matrix((np.ones(n * k), (np.repeat(np.arange(n), k), np.arange(n * k))), shape=(n, n * k))
    restr = [LinearConstraint(uma, 1, 1), LinearConstraint(custos.ravel()[None, :], 0, teto)]
    r = milp(c, constraints=restr, integrality=np.ones(n * k), bounds=Bounds(0, 1),
             options={"mip_rel_gap": 0, "presolve": True})
    return -r.fun


def intervalo_forca_bruta(proj, p, d_p, f_min, f_max, n_proj, grade=41):
    lo_tot, hi_tot, w = np.zeros(n_proj), np.zeros(n_proj), np.zeros(n_proj)
    for j in range(len(proj)):
        los, his = [], []
        for f in np.linspace(f_min[j], f_max[j], grade):
            if f <= 0:
                los.append(0.0)
                his.append(1.0)
            else:
                los.append(max(0.0, (p[j] - 1 + f) / f))
                his.append(min(1.0, p[j] / f))
        lo_tot[proj[j]] += min(los) * d_p[j]
        hi_tot[proj[j]] += max(his) * d_p[j]
        w[proj[j]] += d_p[j]
    with np.errstate(invalid="ignore"):
        return lo_tot / w, hi_tot / w


def parciais_precisao(X, Z):
    M = np.column_stack([X, Z])
    out = []
    for i, j in ((0, 1), (0, 2), (1, 2)):
        # partial correlation of i and j given Z only: invert the block of (i, j, Z)
        idx = [i, j] + list(range(3, M.shape[1]))
        Pij = np.linalg.inv(np.cov(M[:, idx], rowvar=False))
        out.append(-Pij[0, 1] / math.sqrt(Pij[0, 0] * Pij[1, 1]))
    return np.array(out)
