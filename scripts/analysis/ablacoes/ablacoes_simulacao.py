"""Article 3, protocol 2.1, section 12: registered ablations in the simulation, where the truth is known.

Real structure of the 7,135 projects with synthetic deprivation, as in gate 7 and narrowing step 1: the vacancy
multiplier of each piece is drawn from the calibrated distribution, the deprivation shares are synthetic and the
CNEFE dwellings carry a relative error of 0.10. The main rule is the bounded vacancy at k = 1.48. A state is wrong
when it is decided against the truth (provided with true share >= 0.5, or not provided with true share <= 0.5).

- Own purity: the purity of any perimeter, the other settlements of the tract counted as inside. Metric: wrong states.
- Purity range: proportional rule only (d_p / d_s). Metric: coverage of the bounds.
- Interval: central point, the project share taken as the tract share. Metric: wrong states.
- Rain only in the upper bound: a synthetic share of rain water among the households not in strict deprivation.
  Since the norm does not settle whether a cistern is adequate, the truth has two readings. Rain as deprivation and
  rain as adequate in both bounds are the ablations. Metric: determined share and wrong states under each reading.
- Dynamic programming: greedy by marginal gain over marginal cost on the undetermined projects of the main rule,
  binomial likelihood, at 1,000 and 4,393 forms. Metric: gap to the optimum.
The margin ablation is the simulation of gate 3 (simulacao_margem.json) and is not repeated here.

Usage: python3 ablacoes_simulacao.py AUDITORIA_SAIDA DIVISAO.csv CENSO_DOM1.parquet CALIBRACAO_M.csv OUT.json
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nucleo21 as nu
from conferencia_portao7 import estrutura
from ablacoes_reais import guloso

K, ERRO, REPLICAS, SEMENTE, CORTE = 1.48, 0.10, 30, 20261125, 0.5
REPLICAS_MOCHILA, TETOS, OPCOES = 3, (1000, 4393), (0, 5, 10, 20, 40)


def errados(lo, hi, v):
    e = nu.estados(lo, hi)
    return float(np.mean(((e == 0) & (v >= CORTE)) | ((e == 2) & (v <= CORTE))))


def ponto(q, v):
    return float(np.mean(((q < CORTE) & (v >= CORTE)) | ((q > CORTE) & (v <= CORTE))))


def replica(args):
    pc, n, mcal, semente, mochila = args
    rng = np.random.default_rng(semente)
    d_p, d_s = pc.dom.to_numpy(float), pc.d_s.to_numpy(float)
    o_s = np.where(np.isfinite(pc.o_s) & (pc.o_s > 0), pc.o_s, d_s)
    v_s = np.maximum(0, d_s - o_s)
    sid, proj = pc.sid.to_numpy(), pc.proj.to_numpy()
    m = rng.choice(mcal.m.to_numpy(), len(d_p), p=(mcal.d_s_proj / mcal.d_s_proj.sum()).to_numpy())
    occ = d_p - np.minimum(np.minimum(d_p, v_s), m * d_p * v_s / np.maximum(m * d_p + d_s - d_p, 1e-12))
    o_sec = o_s[np.unique(sid, return_index=True)[1]]
    occ *= np.minimum(1, o_s / np.maximum(np.bincount(sid, occ)[sid], 1e-9))
    resto = np.maximum(o_sec - np.bincount(sid, occ), 0)
    c_peca = np.clip(rng.uniform(0, 1, n)[proj] + rng.normal(0, 0.1, len(d_p)), 0, 1)
    c_viz = rng.uniform(0, 1, sid.max() + 1)
    w_peca = np.clip(rng.uniform(0, 0.2, n)[proj] + rng.normal(0, 0.03, len(d_p)), 0, 1) * (1 - c_peca)
    w_viz = rng.uniform(0, 0.2, sid.max() + 1) * (1 - c_viz)
    tr = lambda a, b: np.clip((np.bincount(sid, occ * a) + resto * b) / o_sec, 0, 1)
    pr = lambda a: np.bincount(proj, occ * a, n) / np.maximum(np.bincount(proj, occ, n), 1e-9)
    p_e, p_c = tr(c_peca, c_viz), tr(c_peca + w_peca, c_viz + w_viz)
    v_e, v_c = pr(c_peca), pr(c_peca + w_peca)
    d_obs = np.minimum(np.maximum(np.round(d_p * (1 + rng.uniform(-ERRO, ERRO, len(d_p)))), 1), d_s)
    f = nu.pureza_vacancia_k(d_obs, d_s, o_s, K)
    iv = lambda p, f: nu.intervalo_projeto(proj, p[sid], d_obs, f, f, n)
    # without rain: the three purity and interval ablations
    lo, hi = iv(p_e, f)
    d_todos = np.bincount(sid, d_obs)[sid]
    lo_t, hi_t = iv(p_e, nu.pureza_vacancia_k(d_todos, d_s, o_s, K))
    f_prop = np.clip(d_obs / d_s, 0, 1)
    lo_p, hi_p = iv(p_e, f_prop)
    q = np.bincount(proj, d_obs * p_e[sid], n) / np.bincount(proj, d_obs, n)
    cob = lambda a, b: float(np.mean((v_e >= a - 1e-9) & (v_e <= b + 1e-9)))
    out = {"pureza_propria": {"principal": errados(lo, hi, v_e), "ablacao": errados(lo_t, hi_t, v_e)},
           "faixa_pureza": {"principal": cob(lo, hi), "ablacao": cob(lo_p, hi_p)},
           "intervalo": {"principal": errados(lo, hi, v_e), "ablacao": ponto(q, v_e), "indeterminados_principal": float(np.mean(nu.estados(lo, hi) == 1))}}
    # rain
    lo_r, hi_r = iv(p_e, f)[0], iv(p_c, f)[1]
    lo_cc, hi_cc = iv(p_c, f)
    out["chuva"] = {}
    for nome, (a, b) in {"principal": (lo_r, hi_r), "chuva_carencia": (lo_cc, hi_cc), "chuva_adequada": (lo, hi)}.items():
        out["chuva"][nome] = {"determinada": float(np.mean(nu.estados(a, b) != 1)), "errados_leitura_adequada": errados(a, b, v_e),
                              "errados_leitura_carencia": errados(a, b, v_c)}
    if mochila:
        nd = np.flatnonzero(nu.estados(lo_r, hi_r) == 1)
        val = np.array([[sum(nu.medidas(lo_r[i], hi_r[i], k, None)) for k in OPCOES] for i in nd])
        custos = np.tile(np.array(OPCOES), (len(nd), 1))
        out["mochila"] = []
        for teto in TETOS:
            o, _ = nu.mochila(val, custos, teto)
            g, _ = guloso(val, custos, teto)
            out["mochila"].append({"teto": teto, "projetos": len(nd), "otimo": o, "guloso": g, "perda_relativa": (o - g) / o})
    return out


def main(aud, divisao, censo1, mcal, out):
    u, pc = estrutura(aud, divisao, censo1)
    m = pd.read_csv(mcal)
    tarefas = [(pc, len(u), m, SEMENTE + i, i < REPLICAS_MOCHILA) for i in range(REPLICAS)]
    with ProcessPoolExecutor() as ex:
        reps = list(ex.map(replica, tarefas))
    resumo = lambda xs: {"media": round(float(np.mean(xs)), 4), "minimo": round(float(np.min(xs)), 4), "maximo": round(float(np.max(xs)), 4)}
    res = {"replicas": REPLICAS, "k": K, "erro_dominios": ERRO}
    for bloco in ("pureza_propria", "faixa_pureza", "intervalo"):
        res[bloco] = {c: resumo([r[bloco][c] for r in reps]) for c in reps[0][bloco]}
    res["chuva"] = {nome: {c: resumo([r["chuva"][nome][c] for r in reps]) for c in reps[0]["chuva"][nome]} for nome in reps[0]["chuva"]}
    res["mochila"] = [{"teto": t, "projetos": [r["mochila"][j]["projetos"] for r in reps[:REPLICAS_MOCHILA]],
                       "perda_relativa": [round(r["mochila"][j]["perda_relativa"], 6) for r in reps[:REPLICAS_MOCHILA]]} for j, t in enumerate(TETOS)]
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
