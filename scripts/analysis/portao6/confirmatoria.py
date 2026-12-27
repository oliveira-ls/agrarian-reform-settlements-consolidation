"""Article 3 protocol 2.1: H2, H3, H4 and the auxiliary water model on the confirmatory part, with the values frozen in
gate 6 (registro_portao6.json, SHA-256 registered in the team repository, PR #91). Nothing is refitted.

H2 (declared exploratory): gain in mean log-loss of model B (age spline plus Superintendencia) over model A (age
spline) among the confirmatory overdue projects. H3: the same gain for the undetermined water state, model B (purity
spline plus legal class) over model A (purity spline); it holds when the 95% bootstrap interval is above zero. H4:
partial correlations of the three central deprivations given distance to town and Superintendencia in the confirmatory
pure-sector projects; it holds when at least one 98.33% interval excludes zero. Auxiliary model: Brier score of the
probability of majority deprivation against the uniform prior and calibration slope, in the confirmatory pure-sector
projects. Bootstrap: 2,000 resamples of connected components, seed 20261113.

Usage: python3 confirmatoria.py TABELA.parquet DIVISAO.csv SIPRA.csv RECORTE.csv PECAS.parquet SETOR_MALHA.parquet CENSO_DOM1.parquet REGISTRO.json OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.linear_model import LogisticRegression

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import nucleo21 as nu
from portao6 import PURO, REF, logloss, spline

B, SEMENTE = 2000, 20261113


def boot(valor, comp, rng):
    """Percentile interval of a statistic of per-project terms, resampling components."""
    u, inv = np.unique(comp, return_inverse=True)
    membros = [np.flatnonzero(inv == k) for k in range(len(u))]
    est = [valor(np.concatenate([membros[k] for k in rng.integers(0, len(u), len(u))])) for _ in range(B)]
    return [float(np.quantile(est, 0.025)), float(np.quantile(est, 0.975))]


def dummies(serie, colunas):
    return np.column_stack([(serie == c).to_numpy(float) for c in colunas]) if colunas else np.zeros((len(serie), 0))


def main(tabela, divisao, sipra, recorte, pecas, setor_malha, censo1, registro, out):
    R = json.load(open(registro))
    t = pd.read_parquet(tabela).merge(pd.read_csv(divisao)[["cd_sipra", "parte", "componente", "sr_componente"]], on="cd_sipra")
    t = t.merge(pd.read_csv(sipra, usecols=["cd_sipra", "data_criacao", "fase"]), on="cd_sipra")
    t = t.merge(pd.read_csv(recorte, usecols=["cd_sipra", "d_cidade_km"]), on="cd_sipra", how="left")
    c = t[t.parte == "confirmatoria"].reset_index(drop=True)
    dc = pd.to_datetime(c.data_criacao, dayfirst=True)
    c["idade"] = (REF - dc).dt.days / 365.25
    v15 = dc + pd.DateOffset(years=15)
    c["classe"] = np.where(v15 <= pd.Timestamp(2017, 6, 1), "vencido_ate_2017", np.where(v15 <= REF, "vencido_depois_2017", "antes_do_prazo"))
    rng = np.random.default_rng(SEMENTE)
    res = {"projetos_confirmatoria": len(c)}

    # H2
    h = c[(c.classe != "antes_do_prazo") & (c.fase != 10)].reset_index(drop=True)
    y = (h.fase == 7).to_numpy(float)
    X = spline(h.idade, R["h2"]["nos_idade"])
    lin = lambda b, X, Z: 1 / (1 + np.exp(-(np.column_stack([np.ones(len(X)), X, Z]) @ np.asarray(b))))
    pA = lin(R["h2"]["coef_A"], X, np.zeros((len(y), 0)))
    pB = lin(R["h2"]["coef_B"], X, dummies(h.sr_componente, R["h2"]["superintendencias"]))
    g = lambda i: logloss(y[i], pA[i]) - logloss(y[i], pB[i])
    res["h2"] = {"projetos": len(h), "fase07": int(y.sum()), "perda_A": logloss(y, pA), "perda_B": logloss(y, pB),
                 "ganho": g(np.arange(len(y))), "ic95": boot(g, h.componente.to_numpy(), rng)}

    # H3
    ynd = (c.estado_agua == 1).to_numpy(float)
    XA = spline(c.pureza_min_media, R["h3"]["nos_pureza"])
    cl = dummies(pd.Series(c.classe), R["h3"]["classes_dummies"])
    sig = lambda m, X: 1 / (1 + np.exp(-(m["intercepto"] + X @ np.asarray(m["coef"]))))
    qA, qB = sig(R["h3"]["A"], XA), sig(R["h3"]["B"], np.column_stack([XA, cl]))
    g3 = lambda i: logloss(ynd[i], qA[i]) - logloss(ynd[i], qB[i])
    ic3 = boot(g3, c.componente.to_numpy(), rng)
    res["h3"] = {"projetos": len(c), "nao_determinados": int(ynd.sum()), "perda_A": logloss(ynd, qA), "perda_B": logloss(ynd, qB),
                 "ganho": g3(np.arange(len(c))), "ic95": ic3, "sustenta": bool(ic3[0] > 0)}

    # pure-sector projects in the confirmatory part
    pc = pd.read_parquet(pecas)
    pc = pc[pc.cd_sipra.isin(c.cd_sipra) & (pc.dom > 0)]
    pc = pc.merge(pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"}), on="setor", how="left")
    o = pd.read_parquet(censo1, columns=["CD_setor", "V00001"])
    o["o_s"] = pd.to_numeric(o.V00001, errors="coerce")
    pc = pc.merge(o[["CD_setor", "o_s"]], left_on=pc.setor.str[:15], right_on="CD_setor", how="left")
    pc["d_s"] = np.maximum(pc.d_s.fillna(pc.dom), pc.groupby("setor").dom.transform("sum"))
    fmin, _ = nu.pureza_vacancia(pc.dom, pc.d_s, pc.o_s)
    pc["puro_dom"] = pc.dom * (fmin >= PURO)
    gq = pc.groupby("cd_sipra")[["puro_dom", "dom"]].sum()
    p = c[c.cd_sipra.map(gq.puro_dom / gq.dom >= PURO).fillna(False).astype(bool)].reset_index(drop=True)
    agua_c = ((p.agua_lo + p.agua_hi) / 2).to_numpy()
    M = np.column_stack([agua_c, p.energia, p.acesso])
    Z = np.column_stack([p.d_cidade_km.fillna(p.d_cidade_km.median()), pd.get_dummies(p.sr_componente, drop_first=True).to_numpy(float)])
    r4 = nu.correlacoes_parciais(M, Z)
    lo4, hi4 = nu.bootstrap_componentes(M, Z, p.componente.to_numpy(), B, rng, nivel=1 - 0.05 / 3)
    sust4 = bool(np.any((lo4 > 0) | (hi4 < 0)))
    res["h4"] = {"projetos_puros": len(p), "pares": ["agua-energia", "agua-acesso", "energia-acesso"], "correlacoes": r4.tolist(),
                 "ic9833_inf": lo4.tolist(), "ic9833_sup": hi4.tolist(), "sustenta": sust4}
    if sust4:
        mc = R["medida_composta"]
        res["medida_composta"] = {"publicada_para_projetos_puros": len(p),
                                  "valores_resumo": pd.Series(((M - mc["medias"]) / mc["desvios"]) @ np.asarray(list(mc["cargas"].values()))).describe().round(3).to_dict()}

    # auxiliary water model: usage criterion
    ma = R["modelo_auxiliar"]
    coef = ma["coef"]
    media = coef["intercepto"] + coef["energia"] * p.energia + coef["acesso"] * p.acesso + p.sr_componente.map(coef).fillna(0.0)
    lo, hi, sd = p.agua_lo.to_numpy(), p.agua_hi.to_numpy(), ma["dp_residual_ponderado"]
    Fa, Fb, Fm = (norm.cdf((v - media.to_numpy()) / sd) for v in (lo, hi, np.maximum(lo, 0.5)))
    massa = np.maximum(Fb - Fa, 1e-12)
    p_mod = np.where(hi <= 0.5, 0.0, np.where(lo >= 0.5, 1.0, (Fb - Fm) / massa))
    larg = np.maximum(hi - lo, 1e-12)
    p_uni = np.where(hi <= 0.5, 0.0, np.where(lo >= 0.5, 1.0, (hi - np.maximum(lo, 0.5)) / larg))
    alvo = (agua_c >= 0.5).astype(float)
    b_mod, b_uni = float(np.mean((p_mod - alvo) ** 2)), float(np.mean((p_uni - alvo) ** 2))
    lp = np.log(np.clip(p_mod, 1e-6, 1 - 1e-6) / (1 - np.clip(p_mod, 1e-6, 1 - 1e-6)))
    incl = float(LogisticRegression(C=1e6, max_iter=5000).fit(lp[:, None], alvo).coef_[0][0]) if 0 < alvo.sum() < len(alvo) else float("nan")
    usa = bool(b_mod <= 0.9 * b_uni and 0.8 <= incl <= 1.2)
    res["modelo_auxiliar"] = {"projetos_puros": len(p), "brier_modelo": b_mod, "brier_uniforme": b_uni,
                              "reducao_relativa": (1 - b_mod / b_uni) if b_uni > 0 else float("nan"), "inclinacao_calibracao": incl, "usado": usa}
    open(out, "w").write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:10])
