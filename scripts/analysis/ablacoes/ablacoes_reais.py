"""Article 3, protocol 2.1, section 12: registered ablations on the real data (parts 2 and 3).

Each ablation removes one component, with the rest at the main rule (water with the bounded vacancy at k = 1.48,
margins of 0.10 for electricity and access, exact knapsack with no fixed cost). On real data an ablation measures how
much the result changes, with a 95% bootstrap interval over connected components (2,000 resamples).

- Interval: central point, the project share taken as the tract share (deprivation uniform in the tract), keeping the
  rain and suppression bounds. Metric: projects that change state.
- Rain only in the upper bound: rain as deprivation in both bounds, and as adequate in both. Metric: determined share
  and projects that change state.
- Error margins: no margin for electricity and for access. Metric: projects that change state.
- Exact recovery of suppressed cells: each suppressed cell between 1 and 2 households, without the subtraction and
  without the residual. Metric: mean width of the water intervals.
- Dynamic programming: greedy choice by marginal gain over marginal cost. Metric: gap to the optimum, by ceiling.
- Fixed cost per project: read from the section 9 run (fixed cost 0 against 10 and 30), projects visited and gain.

The tract shares are recomputed here by faixa(), which reproduces agua.faixa_setor for the main rule (checked against
the stored table before any ablation).

Usage: python3 ablacoes_reais.py PECAS.parquet SETOR_MALHA.parquet CENSO_DIR TABELA_K.parquet DIVISAO.csv SIPRA.csv
       CURVAS_K148.json OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "medidas"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import agua as ag
import nucleo21 as nu

K, BOOT, SEMENTE, TETOS = 1.48, 2000, 20261124, (500, 1000, 2000, 4393)
OPCOES, FIXOS = (0, 5, 10, 20, 40), (0, 10, 30)
CAR, CHUVA = ag.CARENCIA, ag.CHUVA


def faixa(total, celulas, sub_lo, sub_hi, exata=True):
    """Tract deprivation bounds with deprivation sets sub_lo (lower) and sub_hi (upper). exata=False drops the
    subtraction and the residual: each suppressed cell lies between 1 and 2 households on its own."""
    if total is None or not np.isfinite(total) or total <= 0:
        return 0.0, 1.0
    conhecido = sum(v for v in celulas.values() if v is not None)
    x = [k for k, v in celulas.items() if v is None]
    resto = total - conhecido
    if exata and len(x) == 1:
        celulas = {**celulas, x[0]: resto}
        x = []

    def soma_min_max(sub):
        if not x:
            return 0, 0
        n, s = len(x), sum(1 for k in x if k in sub)
        if not exata:
            return s, 2 * s
        r = min(max(resto, n), 2 * n)
        return max(s, r - 2 * (n - s)), min(2 * s, r - (n - s))
    conh = lambda sub: sum(celulas[k] for k in sub if celulas[k] is not None)
    lo = (conh(sub_lo) + soma_min_max(set(sub_lo))[0]) / total
    hi = (conh(sub_hi) + soma_min_max(set(sub_hi))[1]) / total
    return float(np.clip(lo, 0, 1)), float(np.clip(hi, 0, 1))


def faixas(dom1, dom2, sub_lo, sub_hi, exata=True):
    t = dom1.merge(dom2, left_on="CD_setor", right_on="setor", how="outer")
    t["setor15"] = t.CD_setor.fillna(t.setor).str[:15]
    tot = pd.to_numeric(t.V00001, errors="coerce")
    cel = {v: pd.to_numeric(t[v], errors="coerce") for v in ag.AGUA}
    marca = {v: t[v].eq("X") for v in ag.AGUA}
    res = []
    for i in range(len(t)):
        if t.V00001.iloc[i] == "X" or pd.isna(t.V00001.iloc[i]) or pd.isna(t.setor.iloc[i]):
            res.append((0.0, 1.0))
            continue
        c = {v: (None if marca[v].iloc[i] else int(cel[v].iloc[i]) if pd.notna(cel[v].iloc[i]) else 0) for v in ag.AGUA}
        res.append(faixa(float(tot.iloc[i]), c, sub_lo, sub_hi, exata))
    return pd.DataFrame({"setor15": t.setor15, "o_s": tot, "p_lo": [a for a, _ in res], "p_hi": [b for _, b in res]})


def ponto_central(pc, fx, n, pos):
    p = pc.merge(fx, left_on=pc.setor.str[:15], right_on="setor15", how="left")
    p["p_lo"], p["p_hi"] = p.p_lo.fillna(0.0), p.p_hi.fillna(1.0)
    proj, w = pos[p.cd_sipra].to_numpy(), p.dom.to_numpy(float)
    d = np.bincount(proj, w, n)
    return np.bincount(proj, w * p.p_lo, n) / d, np.bincount(proj, w * p.p_hi, n) / d


def boot(valor_por_projeto, comp, rng, media=False):
    """Bootstrap over components of the sum (or mean) of a per-project quantity."""
    v = np.asarray(valor_por_projeto, float)
    cod, inv = np.unique(comp, return_inverse=True)
    s, c = np.bincount(inv, v, len(cod)), np.bincount(inv, minlength=len(cod)).astype(float)
    idx = rng.integers(0, len(cod), (BOOT, len(cod)))
    est = s[idx].sum(1) / (c[idx].sum(1) if media else 1)
    return [round(float(x), 4) for x in np.percentile(est, [2.5, 97.5])]


def mudanca(e0, e1, comp, rng):
    m = e0 != e1
    trans = pd.crosstab(pd.Series(e0, name="principal"), pd.Series(e1, name="ablacao"))
    return {"projetos_que_mudam": int(m.sum()), "ic95": boot(m, comp, rng),
            "estados_principal": [int((e0 == k).sum()) for k in (0, 1, 2)], "estados_ablacao": [int((e1 == k).sum()) for k in (0, 1, 2)],
            "transicoes": {f"{a}->{b}": int(trans.loc[a, b]) for a in trans.index for b in trans.columns if a != b and trans.loc[a, b]}}


def guloso(val, custos, teto):
    """Greedy for the multiple-choice knapsack: repeatedly take the feasible upgrade of largest marginal gain over
    marginal cost."""
    n, k = val.shape
    sel, gasto = np.zeros(n, int), 0
    while True:
        dv = val - val[np.arange(n), sel][:, None]
        dc = custos - custos[np.arange(n), sel][:, None]
        ok = (dc > 0) & (dc <= teto - gasto) & (dv > 0)
        if not ok.any():
            break
        razao = np.where(ok, dv / np.where(dc > 0, dc, 1), -np.inf)
        i, j = np.unravel_index(np.argmax(razao), razao.shape)
        gasto += int(dc[i, j])
        sel[i] = j
    return float(val[np.arange(n), sel].sum()), sel


def main(pecas, setor_malha, censo, tabela, divisao, sipra, curvas, out):
    rng = np.random.default_rng(SEMENTE)
    u = pd.read_csv(divisao)
    pos = pd.Series(np.arange(len(u)), index=u.cd_sipra)
    comp = u.componente.to_numpy()
    pc = pd.read_parquet(pecas)
    pc = pc[pc.cd_sipra.isin(pos.index) & (pc.dom > 0)]
    d_s = pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"})
    c = Path(censo)
    tocados = set(pc.setor.str[:15])
    d1 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio1_BR.parquet", columns=["CD_setor", "V00001"])
    d2 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.parquet", columns=["setor"] + ag.AGUA)
    d1, d2 = d1[d1.CD_setor.str[:15].isin(tocados)], d2[d2.setor.str[:15].isin(tocados)]
    t = pd.read_parquet(tabela).set_index("cd_sipra").loc[u.cd_sipra].reset_index()
    lo0, hi0 = t[f"agua_lo_k{K}"].to_numpy(), t[f"agua_hi_k{K}"].to_numpy()
    e0 = nu.estados(lo0, hi0)
    n = len(u)

    fx = {"principal": faixas(d1, d2, CAR, CAR + [CHUVA]),
          "chuva_carencia": faixas(d1, d2, CAR + [CHUVA], CAR + [CHUVA]),
          "chuva_adequada": faixas(d1, d2, CAR, CAR),
          "sigilo_1_2": faixas(d1, d2, CAR, CAR + [CHUVA], exata=False)}
    iv = {nome: ag.intervalo_agua_k(pc, d_s, f, n, pos, K) for nome, f in fx.items()}
    dif = float(np.nanmax(np.abs(np.r_[iv["principal"][0] - lo0, iv["principal"][1] - hi0])))
    assert dif < 1e-9, f"faixa() does not reproduce the stored table: {dif}"
    res = {"regra_principal": f"vacancia limitada k = {K}", "reproducao_da_tabela_max_dif": dif, "bootstrap": BOOT, "agua": {}}

    lc, hc = ponto_central(pc, fx["principal"], n, pos)
    res["agua"]["intervalo_ponto_central"] = mudanca(e0, nu.estados(lc, hc), comp, rng)
    for nome in ("chuva_carencia", "chuva_adequada"):
        e1 = nu.estados(*iv[nome])
        r = mudanca(e0, e1, comp, rng)
        r["fracao_determinada"] = round(float(np.mean(e1 != 1)), 4)
        res["agua"][nome] = r
    res["agua"]["fracao_determinada_principal"] = round(float(np.mean(e0 != 1)), 4)
    w0, w1 = hi0 - lo0, iv["sigilo_1_2"][1] - iv["sigilo_1_2"][0]
    ok = np.isfinite(w0) & np.isfinite(w1)
    res["agua"]["sigilo_1_2"] = {"largura_media_principal": round(float(w0[ok].mean()), 4), "largura_media_ablacao": round(float(w1[ok].mean()), 4),
                                 "aumento_medio": round(float((w1 - w0)[ok].mean()), 4),
                                 "ic95_aumento_medio": boot(np.where(ok, w1 - w0, 0), np.where(ok, comp, -1), rng, media=True),
                                 "projetos_com_largura_maior": int(((w1 - w0) > 1e-12).sum()), **{k: v for k, v in mudanca(e0, nu.estados(*iv["sigilo_1_2"]), comp, rng).items() if k in ("projetos_que_mudam", "transicoes")}}

    for item in ("energia", "acesso"):
        lo, hi = t[f"{item}_lo"].to_numpy(), t[f"{item}_hi"].to_numpy()
        res[f"{item}_sem_margem"] = mudanca(nu.estados(lo, hi, margem=0.10), nu.estados(lo, hi, margem=0.0), comp, rng)

    s = pd.read_csv(sipra, usecols=["cd_sipra", "capacidade"]).set_index("cd_sipra").capacidade
    nd = t[e0 == 1].reset_index(drop=True)
    cap = s.reindex(nd.cd_sipra).to_numpy()
    val = np.array([[sum(nu.medidas(a, b, m, N)) for m in OPCOES] for a, b, N in zip(nd[f"agua_lo_k{K}"], nd[f"agua_hi_k{K}"], cap)])
    lotes = np.minimum(np.array(OPCOES)[None, :], cap[:, None])
    res["mochila"] = []
    for fixo in FIXOS:
        custos = np.where(lotes > 0, lotes + fixo, 0).astype(int)
        for teto in TETOS:
            otimo, _ = nu.mochila(val, custos, teto)
            g, _ = guloso(val, custos, teto)
            res["mochila"].append({"custo_fixo": fixo, "teto": teto, "otimo": round(otimo, 3), "guloso": round(g, 3),
                                   "perda_relativa": round((otimo - g) / otimo, 5) if otimo else 0.0})
    cv = json.load(open(curvas))
    res["custo_fixo"] = [{k: c[k] for k in ("custo_fixo", "teto", "projetos_visitados", "eig_bits", "evsi", "decididos_esperados")} for c in cv["curvas"]]
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:9])
