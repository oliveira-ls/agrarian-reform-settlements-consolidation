"""Feasibility test of the four analyses proposed for protocol 2.0, on a 20% sample of connected components of the
project-sector graph (stratified by Superintendency), with the real structure and synthetic deprivation. No deprivation
variable of the real data is read.

1. Pure-sector subset: size and structural selection bias (age, size, distance to town, Superintendency).
2. Detection of dependence among water, energy and access in the pure subset: mutual information of the binary states
   and first-factor share of the correlation matrix, against a permutation null, for latent loadings 0, 0.4 and 0.8.
3. Bayesian layer: probability of the water state with the truth unknown inside the identified interval, under a uniform
   prior and under a model fitted on the pure subset; entropy, Kullback-Leibler gain and calibration against the truth.
4. Survey optimization: expected entropy reduction of the water state per number of sampled lots (binomial likelihood),
   multiple-choice knapsack by dynamic programming under the budget of forms.

Usage: python3 viabilidade.py AUDIT_OUTPUT_DIR OUT_JSON
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import nucleo as nu
import simulacao as sm

SEMENTE, FRACAO_AMOSTRA, PURO, CORTE = 20261103, 0.20, 0.90, 0.5
CARGAS, PERMUTACOES, REPLICAS = (0.0, 0.4, 0.8), 200, 20
OPCOES_LOTES, TETO, GRADE = (0, 5, 10, 20, 40), 4393, 60


def estrutura_ampliada(saida):
    E = sm.estrutura(saida)
    s = Path(saida)
    # rows sorted by project and tract, so the seeded draws do not depend on the row order of the files
    partes = pd.concat(pd.read_parquet(p, columns=["cd_sipra", "setor", "dom"]) for p in sorted((s / "b_partes_malha").glob("*_assent_setor.parquet"))).sort_values(["cd_sipra", "setor"], kind="stable", ignore_index=True)
    a = pd.read_csv(s / "a_sipra_projetos.csv", usecols=["cd_sipra", "prefixo", "forma_obtencao", "sr", "capacidade", "ano_criacao"])
    b = pd.read_csv(s / "b_por_assentamento_malha.csv", usecols=["cd_sipra", "dom"])
    u = b.merge(a, on="cd_sipra")
    u = u[u.prefixo.isin(sm.MODALIDADES) & (u.forma_obtencao != "Reconhecimento") & (u.dom >= sm.MIN_DOM)].reset_index(drop=True)
    rec = pd.read_csv(s / "e_recorte_por_assentamento.csv", usecols=["cd_sipra", "d_cidade_km"])
    u = u.merge(rec, on="cd_sipra", how="left")
    partes = partes[partes.cd_sipra.isin(u.cd_sipra) & (partes.dom > 0)]
    tot = pd.read_parquet(s / "b_por_setor_malha.parquet", columns=["setor", "dom"]).rename(columns={"dom": "dom_setor"})
    partes = partes.merge(tot, on="setor", how="left")
    partes["f_propria"] = (partes.dom / partes.dom_setor).clip(1e-6, 1)
    pos = pd.Series(np.arange(len(u)), index=u.cd_sipra)
    E.update(u=u, f_propria=partes.f_propria.to_numpy(), assent_p=pos[partes.cd_sipra].to_numpy(),
             setor_p=pd.factorize(partes.setor)[0], dom_p=partes.dom.to_numpy(float))
    assert E["n"] == len(u)
    return E


def amostra_componentes(E, rng):
    n, ns = E["n"], E["setor_p"].max() + 1
    m = coo_matrix((np.ones(len(E["assent_p"])), (E["assent_p"], n + E["setor_p"])), shape=(n + ns, n + ns))
    _, rotulo = connected_components(m, directed=False)
    comp = rotulo[:n]
    sr = E["u"].sr.to_numpy()
    escolhido = np.zeros(n, bool)
    for g in np.unique(sr):
        cs = np.unique(comp[sr == g])
        sel = rng.choice(cs, max(1, round(FRACAO_AMOSTRA * len(cs))), replace=False)
        escolhido |= (sr == g) & np.isin(comp, sel)
    return escolhido, comp


def verdades_fatoriais(n, carga, rng):
    z = rng.normal(size=n)
    x = carga * z[:, None] + np.sqrt(1 - carga ** 2) * rng.normal(size=(n, 3))
    from scipy.stats import norm
    return np.clip(norm.cdf(x) ** 1.6, 0, 1)


def observa(E, t, rng):
    """Water through mixing with own purity, energy and access with address-level noise. Returns lo, hi, mid."""
    n = E["n"]
    f = E["f_propria"]
    q = t[E["assent_p"], 0]
    r = np.clip(q + rng.normal(0, sm.SIGMA_FORA, len(q)), 0, 1)
    lo_p, hi_p = nu.intervalo_mistura(f * q + (1 - f) * r, f)
    lo, hi, mid = (np.empty((n, 3)) for _ in range(3))
    lo[:, 0] = nu.agrega(lo_p, E["dom_p"], E["assent_p"], n)
    hi[:, 0] = nu.agrega(hi_p, E["dom_p"], E["assent_p"], n)
    mid[:, 0] = nu.agrega(f * q + (1 - f) * r, E["dom_p"], E["assent_p"], n)
    for k in (1, 2):
        lo[:, k] = np.clip(t[:, k] - rng.random(n) * sm.LARG_ENDERECO, 0, 1)
        hi[:, k] = np.clip(t[:, k] + rng.random(n) * sm.LARG_ENDERECO, 0, 1)
        mid[:, k] = t[:, k]
    return lo, hi, mid


def info_mutua(a, b):
    tab = np.histogram2d(a, b, bins=2)[0] / len(a)
    pa, pb = tab.sum(1), tab.sum(0)
    with np.errstate(divide="ignore", invalid="ignore"):
        termo = tab * np.log(tab / np.outer(pa, pb))
    return float(np.nansum(termo))


def deteccao(X, rng):
    """Mutual information of the binary states (water against the other two) and first-eigenvalue share, each with
    a permutation p-value."""
    B = (X >= CORTE).astype(float)
    mi = info_mutua(B[:, 0], B[:, 1]) + info_mutua(B[:, 0], B[:, 2])
    ev = np.linalg.eigvalsh(np.corrcoef(X.T))[-1] / 3
    nulo_mi, nulo_ev = [], []
    for _ in range(PERMUTACOES):
        P = np.column_stack([rng.permutation(X[:, k]) for k in range(3)])
        Bp = (P >= CORTE).astype(float)
        nulo_mi.append(info_mutua(Bp[:, 0], Bp[:, 1]) + info_mutua(Bp[:, 0], Bp[:, 2]))
        nulo_ev.append(np.linalg.eigvalsh(np.corrcoef(P.T))[-1] / 3)
    return {"p_mi": float((np.array(nulo_mi) >= mi).mean()), "p_fator": float((np.array(nulo_ev) >= ev).mean()), "fracao_fator": float(ev)}


def entropia(p):
    p = np.clip(p, 1e-12, 1 - 1e-12)
    return -(p * np.log2(p) + (1 - p) * np.log2(1 - p))


def grade_priori(lo, hi, centro=None, escala=None):
    """Prior weights on a grid inside each interval: uniform, or a normal around a model prediction truncated to it."""
    g = lo[:, None] + (hi - lo)[:, None] * (np.arange(GRADE) + 0.5)[None, :] / GRADE
    if centro is None:
        w = np.ones_like(g)
    else:
        w = np.exp(-0.5 * ((g - centro[:, None]) / escala) ** 2) + 1e-300
    return g, w / w.sum(1, keepdims=True)


def ganho_lotes(g, w, n):
    """Expected entropy reduction of the state q >= CORTE after sampling n lots with binomial likelihood."""
    h0 = entropia((w * (g >= CORTE)).sum(1))
    if n == 0:
        return np.zeros(len(g))
    from scipy.stats import binom
    y = np.arange(n + 1)
    L = binom.pmf(y[None, None, :], n, g[:, :, None])
    marg = np.einsum("ig,igy->iy", w, L)
    post_alto = np.einsum("ig,igy->iy", w * (g >= CORTE), L) / np.maximum(marg, 1e-300)
    return h0 - (marg * entropia(post_alto)).sum(1)


def mochila(valores, custos, teto):
    """Multiple-choice knapsack by dynamic programming: one option per item, integer costs, budget teto."""
    dp = np.zeros(teto + 1)
    escolha = np.zeros((len(valores), teto + 1), np.int8)
    for i, (v, c) in enumerate(zip(valores, custos)):
        novo = dp.copy()
        arg = np.zeros(teto + 1, np.int8)
        for k, (vk, ck) in enumerate(zip(v, c)):
            if ck == 0 or ck > teto:
                continue
            cand = np.full(teto + 1, -np.inf)
            cand[ck:] = dp[:-ck] + vk
            melhor = cand > novo
            novo[melhor], arg[melhor] = cand[melhor], k
        dp, escolha[i] = novo, arg
    return dp


def main(saida, out):
    t0 = time.time()
    rng = np.random.default_rng(SEMENTE)
    E = estrutura_ampliada(saida)
    sel, comp = amostra_componentes(E, rng)
    u = E["u"]
    dom_puro = np.bincount(E["assent_p"], weights=E["dom_p"] * (E["f_propria"] >= PURO), minlength=E["n"])
    puro = dom_puro / np.bincount(E["assent_p"], weights=E["dom_p"], minlength=E["n"]) >= PURO
    vies = {"amostra_projetos": int(sel.sum()), "amostra_componentes": int(len(np.unique(comp[sel]))),
            "puros_na_amostra": int((sel & puro).sum()), "puros_no_universo": int(puro.sum()),
            "superintendencias_com_puro_na_amostra": int(u.sr[sel & puro].nunique())}
    for col in ("ano_criacao", "dom", "capacidade", "d_cidade_km"):
        vies[col] = {"puros": float(u.loc[puro, col].median()), "demais": float(u.loc[~puro, col].median())}
    vies["menos_de_15_anos_puros"] = int((puro & (u.ano_criacao > 2011)).sum())

    det = {}
    for carga in CARGAS:
        reps = []
        for r in range(REPLICAS):
            rr = np.random.default_rng(SEMENTE + 1000 * int(10 * carga) + r)
            t = verdades_fatoriais(E["n"], carga, rr)
            lo, hi, mid = observa(E, t, rr)
            reps.append(deteccao(mid[sel & puro], rr))
        det[str(carga)] = {"poder_mi": float(np.mean([x["p_mi"] < 0.05 for x in reps])),
                           "poder_fator": float(np.mean([x["p_fator"] < 0.05 for x in reps])),
                           "fracao_fator_mediana": float(np.median([x["fracao_fator"] for x in reps]))}

    bayes = {}
    for carga in (0.0, 0.8):
        rr = np.random.default_rng(SEMENTE + 7 + int(10 * carga))
        t = verdades_fatoriais(E["n"], carga, rr)
        lo, hi, mid = observa(E, t, rr)
        treino = sel & puro
        Xt = np.column_stack([np.ones(treino.sum()), mid[treino, 1], mid[treino, 2]])
        beta, *_ = np.linalg.lstsq(Xt, mid[treino, 0], rcond=None)
        resid = float(np.std(mid[treino, 0] - Xt @ beta))
        alvo = sel & ~puro & (lo[:, 0] < CORTE) & (hi[:, 0] >= CORTE)
        pred = np.column_stack([np.ones(alvo.sum()), mid[alvo, 1], mid[alvo, 2]]) @ beta
        res = {"nao_determinados_amostra": int(alvo.sum())}
        for nome, (g, w) in {"uniforme": grade_priori(lo[alvo, 0], hi[alvo, 0]),
                             "modelo": grade_priori(lo[alvo, 0], hi[alvo, 0], pred, resid)}.items():
            p = (w * (g >= CORTE)).sum(1)
            verdade = t[alvo, 0] >= CORTE
            kl = (w * np.log2(np.maximum(w * GRADE, 1e-300))).sum(1)
            res[nome] = {"entropia_media": float(entropia(p).mean()), "kl_media_bits": float(kl.mean()),
                         "decididos_a_90pct": float(((p >= 0.9) | (p <= 0.1)).mean()),
                         "erro_entre_decididos": float((((p >= 0.9) & ~verdade) | ((p <= 0.1) & verdade)).sum() / max(1, ((p >= 0.9) | (p <= 0.1)).sum())),
                         "brier": float(((p - verdade) ** 2).mean())}
        bayes[str(carga)] = res

    rr = np.random.default_rng(SEMENTE + 99)
    t = verdades_fatoriais(E["n"], 0.4, rr)
    lo, hi, _ = observa(E, t, rr)
    alvo = np.flatnonzero((lo[:, 0] < CORTE) & (hi[:, 0] >= CORTE))
    g, w = grade_priori(lo[alvo, 0], hi[alvo, 0])
    t1 = time.time()
    valores = np.column_stack([ganho_lotes(g, w, n) for n in OPCOES_LOTES])
    dp = mochila(valores, [OPCOES_LOTES] * len(valores), TETO)
    otim = {"nao_determinados_universo": int(len(alvo)), "entropia_total_bits": float(entropia((w * (g >= CORTE)).sum(1)).sum()),
            "reducao_por_teto": {str(b): float(dp[b]) for b in (500, 1000, 2000, TETO)},
            "segundos_mochila": round(time.time() - t1, 1)}
    res = {"vies_setor_puro": vies, "deteccao_dependencia": det, "camada_bayesiana": bayes, "otimizacao_vistorias": otim,
           "segundos_total": round(time.time() - t0, 1)}
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
