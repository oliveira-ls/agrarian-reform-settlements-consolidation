"""Water of Article 3, protocol 2.1, section 6, with the gate 5 rules C1 to C5.

Tract share of deprivation from the 2022 Census main form of water supply (V00111 to V00118 over V00001):
adequate = general network, deep well, shallow well and spring (V00111 to V00114), deprivation = water truck, rivers
and dams, and other form (V00115, V00117, V00118), stored rain water (V00116) only in the upper limit. Confidential
cells (X): exact recovery by subtraction when one cell is X, otherwise each X lies between 1 and 2 dwellings with the
known residual as their sum, and the deprivation count takes its minimum (lower limit) and maximum (upper limit) under
that constraint. A tract without a Census row (C1) or with the total suppressed (C2) gives deprivation between 0 and 1.
The project interval uses the vacancy bounds of purity and the ecological bounds of nucleo21 (lower limit from the
lower tract share, upper limit from the upper tract share, both at the minimum purity).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import nucleo21 as nu

ADEQUADO = ["V00111", "V00112", "V00113", "V00114"]
CARENCIA = ["V00115", "V00117", "V00118"]
CHUVA = "V00116"
AGUA = ADEQUADO + CARENCIA + [CHUVA]


def faixa_setor(total, celulas):
    """Lower and upper deprivation share of one tract. celulas: dict variable -> int or None (None = X)."""
    if total is None or not np.isfinite(total) or total <= 0:
        return 0.0, 1.0
    conhecido = sum(v for v in celulas.values() if v is not None)
    x = [k for k, v in celulas.items() if v is None]
    resto = total - conhecido
    if len(x) == 1:
        celulas = {**celulas, x[0]: resto}
        x = []
    def soma_min_max(sub):
        if not x:
            return 0, 0
        n, s = len(x), sum(1 for k in x if k in sub)
        r = min(max(resto, n), 2 * n)
        return max(s, r - 2 * (n - s)), min(2 * s, r - (n - s))
    conh = lambda sub: sum(celulas[k] for k in sub if celulas[k] is not None)
    lo_x, _ = soma_min_max(set(CARENCIA))
    _, hi_x = soma_min_max(set(CARENCIA) | {CHUVA})
    lo = (conh(CARENCIA) + lo_x) / total
    hi = (conh(CARENCIA + [CHUVA]) + hi_x) / total
    return float(np.clip(lo, 0, 1)), float(np.clip(hi, 0, 1))


def faixas_censo(dom1, dom2):
    """Tract table with p_lo and p_hi from the two Census files (codes as text, X for confidential)."""
    t = dom1.merge(dom2, left_on="CD_setor", right_on="setor", how="outer")
    t["setor15"] = t.CD_setor.fillna(t.setor).str[:15]
    num = lambda s: pd.to_numeric(s, errors="coerce")
    tot = num(t.V00001)
    cel = {v: num(t[v]) for v in AGUA}
    marca = {v: t[v].eq("X") for v in AGUA}
    res = []
    for i in range(len(t)):
        if t.V00001.iloc[i] == "X" or pd.isna(t.V00001.iloc[i]) or pd.isna(t.setor.iloc[i]):
            res.append((0.0, 1.0))
            continue
        c = {v: (None if marca[v].iloc[i] else int(cel[v].iloc[i]) if pd.notna(cel[v].iloc[i]) else 0) for v in AGUA}
        res.append(faixa_setor(float(tot.iloc[i]), c))
    return pd.DataFrame({"setor15": t.setor15, "o_s": tot, "p_lo": [a for a, _ in res], "p_hi": [b for _, b in res]})


def intervalo_agua_k(pecas, d_s, faixas, n_proj, proj_index, k):
    """Project water interval with the minimum purity of the bounded-vacancy assumption at k (narrowing step 1)."""
    p = pecas.merge(d_s, on="setor", how="left").merge(faixas, left_on=pecas.setor.str[:15], right_on="setor15", how="left")
    p["p_lo"], p["p_hi"] = p.p_lo.fillna(0.0), p.p_hi.fillna(1.0)
    p["d_s"] = np.maximum(p.d_s.fillna(p.dom), p.groupby("setor").dom.transform("sum"))
    f = nu.pureza_vacancia_k(p.dom, p.d_s, p.o_s, k)
    proj = proj_index[p.cd_sipra].to_numpy()
    lo, _ = nu.intervalo_projeto(proj, p.p_lo.to_numpy(), p.dom.to_numpy(float), f, f, n_proj)
    _, hi = nu.intervalo_projeto(proj, p.p_hi.to_numpy(), p.dom.to_numpy(float), f, f, n_proj)
    return lo, hi


def intervalo_agua(pecas, d_s, faixas, n_proj, proj_index):
    """Project water interval from pieces (cd_sipra, setor, dom), CNEFE dwellings per tract and the tract shares.
    Tracts without Census data (C1) enter with p in [0, 1]."""
    p = pecas.merge(d_s, on="setor", how="left").merge(faixas, left_on=pecas.setor.str[:15], right_on="setor15", how="left")
    p["p_lo"], p["p_hi"] = p.p_lo.fillna(0.0), p.p_hi.fillna(1.0)
    p["d_s"] = np.maximum(p.d_s.fillna(p.dom), p.groupby("setor").dom.transform("sum"))
    f_min, f_max = nu.pureza_vacancia(p.dom, p.d_s, p.o_s)
    proj = proj_index[p.cd_sipra].to_numpy()
    lo, _ = nu.intervalo_projeto(proj, p.p_lo.to_numpy(), p.dom.to_numpy(float), f_min, f_max, n_proj)
    _, hi = nu.intervalo_projeto(proj, p.p_hi.to_numpy(), p.dom.to_numpy(float), f_min, f_max, n_proj)
    f_prop = np.clip(p.dom / p.d_s, 0, 1).to_numpy()
    lo_p, _ = nu.intervalo_projeto(proj, p.p_lo.to_numpy(), p.dom.to_numpy(float), f_prop, f_prop, n_proj)
    _, hi_p = nu.intervalo_projeto(proj, p.p_hi.to_numpy(), p.dom.to_numpy(float), f_prop, f_prop, n_proj)
    fmin_proj = np.bincount(proj, p.dom * f_min, n_proj) / np.bincount(proj, p.dom, n_proj)
    return pd.DataFrame({"agua_lo": lo, "agua_hi": hi, "agua_lo_proporcional": lo_p, "agua_hi_proporcional": hi_p,
                         "pureza_min_media": fmin_proj})
