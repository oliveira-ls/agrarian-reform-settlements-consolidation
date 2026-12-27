"""Gate 7 of Article 3 protocol 2.1: code check on the real structure with synthetic deprivation.

No deprivation variable of the real data is read. The real structure is the universe of 7,135 projects with its split
(divisao_amostra.csv), the project-tract pieces with CNEFE private dwellings, the CNEFE private dwellings of each
tract, the Census 2022 occupied private dwellings of each tract (total only, V00001) and the distance to the nearest
town. Four checks, each against the protocol criterion:

1. Bounds with minimum and maximum purity: the project interval of nucleo21 equals a brute force over a purity grid
   inside [f_min, f_max], piece by piece (numerical difference below 1e-6).
2. Coverage under purity error: synthetic truth with vacancies placed at random inside each tract, piece-level
   heterogeneity of the deprivation share and a relative error e in the CNEFE dwellings of each piece. Criterion:
   coverage of 95% or more at e = 0.10, with 0, 0.05 and 0.20 reported.
3. Power of H4 at the size of the exploratory pure-sector subset, under the registered criterion (95% intervals) and
   with the Bonferroni correction approved on 04/11/2026 (98.33% intervals, read from the same bootstrap): 200
   replicates, component bootstrap with 2,000
   resamples, Wilson interval of the rejection rate, for latent loadings 0 (size under the null), 0.2 and 0.4.
4. Section 9 measures against independent computation: EIG and EVSI (binomial by quadrature, hypergeometric by exact
   enumeration) and the knapsack optimum (dynamic programming against MILP), difference below 1e-6. Partial
   correlations by residuals against the precision-matrix formula.

Usage: python3 conferencia_portao7.py AUDITORIA_SAIDA DIVISAO.csv CENSO_DOMICILIO1.parquet OUT.json
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).resolve().parent))
import independente as ind
import nucleo21 as nu

SEMENTE, REPLICAS, BOOT, PURO = 20261118, 200, 2000, 0.90
ERROS = (0.0, 0.05, 0.10, 0.20)
CARGAS = (0.0, 0.2, 0.4)


def wilson(k, n, z=1.959964):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return round(float(c - h), 4), round(float(c + h), 4)


def estrutura(aud, divisao, censo):
    aud = Path(aud)
    u = pd.read_csv(divisao)
    rec = pd.read_csv(aud / "e_recorte_por_assentamento.csv", usecols=["cd_sipra", "d_cidade_km"])
    u = u.merge(rec, on="cd_sipra", how="left").reset_index(drop=True)
    pos = pd.Series(np.arange(len(u)), index=u.cd_sipra)
    # rows sorted by project and tract, so the seeded draws do not depend on the row order of the files
    pc = pd.concat(pd.read_parquet(f, columns=["cd_sipra", "setor", "dom"]) for f in sorted((aud / "b_partes_malha").glob("*_assent_setor.parquet"))).sort_values(["cd_sipra", "setor"], kind="stable", ignore_index=True)
    pc = pc[pc.cd_sipra.isin(pos.index) & (pc.dom > 0)].reset_index(drop=True)
    st = pd.read_parquet(aud / "b_por_setor_malha.parquet", columns=["setor", "dom"]).rename(columns={"dom": "d_s"})
    o = pd.read_parquet(censo, columns=["CD_setor", "V00001"])
    o["o_s"] = pd.to_numeric(o.V00001, errors="coerce")
    pc = pc.merge(st, on="setor", how="left").merge(o[["CD_setor", "o_s"]], left_on=pc.setor.str[:15], right_on="CD_setor", how="left")
    pc["d_s"] = np.maximum(pc.d_s.fillna(pc.dom), pc.groupby("setor").dom.transform("sum"))
    return u, pc.assign(proj=pos[pc.cd_sipra].to_numpy(), sid=pd.factorize(pc.setor)[0])


def checa_limites(pc, n, rng):
    f_min, f_max = nu.pureza_vacancia(pc.dom, pc.d_s, pc.o_s)
    p = rng.uniform(0, 1, pc.sid.max() + 1)[pc.sid]
    lo, hi = nu.intervalo_projeto(pc.proj.to_numpy(), p, pc.dom.to_numpy(float), f_min, f_max, n)
    amostra = rng.choice(n, 400, replace=False)
    sel = np.isin(pc.proj.to_numpy(), amostra)
    lo2, hi2 = ind.intervalo_forca_bruta(pc.proj.to_numpy()[sel], p[sel], pc.dom.to_numpy(float)[sel], f_min[sel], f_max[sel], n)
    d = np.nanmax(np.abs(np.r_[lo[amostra] - lo2[amostra], hi[amostra] - hi2[amostra]]))
    return {"projetos_conferidos": 400, "max_diferenca": float(d), "passa": bool(d < 1e-6),
            "pecas_com_censo": int(np.isfinite(pc.o_s).sum()), "pecas": len(pc),
            "largura_mediana_f_min": round(float(np.nanmedian(hi - lo)), 4)}


def verdade_e_medida(pc, n, erro, rng):
    d_p, d_s = pc.dom.to_numpy(float), pc.d_s.to_numpy(float)
    o_s = np.where(np.isfinite(pc.o_s) & (pc.o_s > 0), pc.o_s, d_s)
    v_s = np.maximum(0, d_s - o_s)
    occ = d_p - rng.uniform(0, 1, len(d_p)) * np.minimum(d_p, v_s)
    soma = np.bincount(pc.sid, occ)
    escala = np.minimum(1, o_s / np.maximum(soma[pc.sid], 1e-9))
    occ *= escala
    c_proj = rng.uniform(0, 1, n)
    c_peca = np.clip(c_proj[pc.proj] + rng.normal(0, 0.1, len(d_p)), 0, 1)
    c_viz = rng.uniform(0, 1, pc.sid.max() + 1)
    resto = o_s[np.unique(pc.sid, return_index=True)[1]] - np.bincount(pc.sid, occ)
    p_s = (np.bincount(pc.sid, occ * c_peca) + np.maximum(resto, 0) * c_viz) / o_s[np.unique(pc.sid, return_index=True)[1]]
    verdade = np.bincount(pc.proj, occ * c_peca, n) / np.maximum(np.bincount(pc.proj, occ, n), 1e-9)
    d_obs = np.minimum(np.maximum(np.round(d_p * (1 + rng.uniform(-erro, erro, len(d_p)))), 1), d_s)
    f_min, f_max = nu.pureza_vacancia(d_obs, d_s, o_s)
    lo, hi = nu.intervalo_projeto(pc.proj.to_numpy(), np.clip(p_s, 0, 1)[pc.sid], d_obs, f_min, f_max, n)
    return verdade, lo, hi


def cobertura(pc, n, rng, replicas=50):
    out = {}
    for e in ERROS:
        cob = []
        for _ in range(replicas):
            v, lo, hi = verdade_e_medida(pc, n, e, rng)
            cob.append(float(np.mean((v >= lo - 1e-9) & (v <= hi + 1e-9))))
        out[str(e)] = {"media": round(float(np.mean(cob)), 4), "minima": round(float(np.min(cob)), 4)}
    out["passa"] = out["0.1"]["media"] >= 0.95
    return out


def puros(pc, n):
    f_min, _ = nu.pureza_vacancia(pc.dom, pc.d_s, pc.o_s)
    dom_puro = np.bincount(pc.proj, pc.dom * (f_min >= PURO), n)
    return dom_puro / np.maximum(np.bincount(pc.proj, pc.dom, n), 1e-9) >= PURO


def poder_h4(u, pc, n, rng):
    sel = np.flatnonzero(puros(pc, n) & (u.parte == "exploratoria").to_numpy())
    sub = u.iloc[sel]
    dist = sub.d_cidade_km.fillna(sub.d_cidade_km.median()).to_numpy()
    sr = pd.get_dummies(sub.sr_componente, drop_first=True).to_numpy(float)
    Z = np.column_stack([dist, sr])
    comp = sub.componente.to_numpy()
    out = {"projetos_puros_exploratoria": int(len(sel)), "projetos_puros_universo": int(puros(pc, n).sum())}
    ucomp, inv = np.unique(comp, return_inverse=True)
    membros = [np.flatnonzero(inv == k) for k in range(len(ucomp))]
    bonf = {}
    for carga in CARGAS:
        rej = rej_b = 0
        for _ in range(REPLICAS):
            z = rng.normal(size=len(sel))
            X = norm.cdf(carga * z[:, None] + np.sqrt(1 - carga ** 2) * rng.normal(size=(len(sel), 3)))
            # same draws as nu.bootstrap_componentes, keeping the replicates to read the registered 95% intervals and
            # the Bonferroni 98.33% intervals (decision of 04/11/2026) from the same bootstrap
            est = np.empty((BOOT, 3))
            for i in range(BOOT):
                idx = np.concatenate([membros[k] for k in rng.integers(0, len(ucomp), len(ucomp))])
                est[i] = nu.correlacoes_parciais(X[idx], Z[idx])
            for nivel, conta in ((0.95, "r"), (1 - 0.05 / 3, "b")):
                a = (1 - nivel) / 2
                lo_ic, hi_ic = np.nanquantile(est, a, axis=0), np.nanquantile(est, 1 - a, axis=0)
                fora = bool(np.any((lo_ic > 0) | (hi_ic < 0)))
                rej, rej_b = (rej + fora, rej_b) if conta == "r" else (rej, rej_b + fora)
        out[str(carga)] = {"rejeicoes": rej, "replicas": REPLICAS, "taxa": round(rej / REPLICAS, 4), "wilson95": wilson(rej, REPLICAS)}
        bonf[str(carga)] = {"rejeicoes": rej_b, "replicas": REPLICAS, "taxa": round(rej_b / REPLICAS, 4), "wilson95": wilson(rej_b, REPLICAS)}
    out["bonferroni"] = bonf
    X = rng.uniform(size=(len(sel), 3))
    out["parciais_max_diferenca"] = float(np.max(np.abs(nu.correlacoes_parciais(X, Z) - ind.parciais_precisao(X, Z))))
    return out


def secao9(rng):
    difs_b, difs_h = [], []
    for _ in range(150):
        lo = rng.uniform(0, 0.9)
        hi = min(1, lo + rng.uniform(0.01, 0.8))
        n = int(rng.choice([5, 10, 20, 40]))
        a, b = nu.medidas_binomial(lo, hi, n), ind.binomial_quadratura(lo, hi, n)
        difs_b.append(max(abs(a[0] - b[0]), abs(a[1] - b[1])))
        N = int(rng.integers(n + 1, 10 * n))
        a, b = nu.medidas_hipergeometrica(lo, hi, n, N), ind.hipergeometrica_enumeracao(lo, hi, n, N)
        difs_h.append(max(abs(a[0] - b[0]), abs(a[1] - b[1])))
    ops = np.array([0, 5, 10, 20, 40])
    res_m = []
    for proj, teto, fixo in ((300, 500, 10), (1500, 2000, 0), (3442, 4393, 30)):
        lohi = np.sort(rng.uniform(0, 1, (proj, 2)), axis=1)
        N = rng.integers(10, 400, proj)
        val = np.array([[sum(nu.medidas(l, h, k, m)) for k in ops] for (l, h), m in zip(lohi, N)])
        cus = np.where(ops > 0, ops + fixo, 0)[None, :].repeat(proj, 0)
        t0 = time.time()
        v_dp, sel = nu.mochila(val, cus, teto)
        t_dp = time.time() - t0
        v_milp = ind.mochila_milp(val, cus, teto)
        res_m.append({"projetos": proj, "teto": teto, "custo_fixo": fixo, "dp": v_dp, "milp": v_milp,
                      "diferenca": abs(v_dp - v_milp), "custo_usado": int(cus[np.arange(proj), sel].sum()), "segundos_dp": round(t_dp, 2)})
    d_b, d_h = float(max(difs_b)), float(max(difs_h))
    d_m = max(r["diferenca"] for r in res_m)
    return {"binomial_max_diferenca": d_b, "hipergeometrica_max_diferenca": d_h, "mochila": res_m,
            "passa": bool(d_b < 1e-6 and d_h < 1e-6 and d_m < 1e-6)}


def main(aud, divisao, censo, out, replicas=None, so_h4=None):
    global REPLICAS
    REPLICAS = int(replicas) if replicas else REPLICAS
    rng = np.random.default_rng(SEMENTE)
    u, pc = estrutura(aud, divisao, censo)
    n = len(u)
    r = {"projetos": n, "semente": SEMENTE, "replicas_h4": REPLICAS}
    etapas = (("limites", lambda: checa_limites(pc, n, rng)), ("cobertura", lambda: cobertura(pc, n, rng)),
                    ("secao9", lambda: secao9(rng)), ("h4", lambda: poder_h4(u, pc, n, rng)))
    for nome, f in (etapas[3:] if so_h4 == "so_h4" else etapas):
        t0 = time.time()
        r[nome] = f()
        r[nome]["segundos"] = round(time.time() - t0, 1)
        print(nome, json.dumps(r[nome], ensure_ascii=False), flush=True)
    Path(out).write_text(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:7])
