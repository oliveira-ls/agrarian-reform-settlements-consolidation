"""Article 3, narrowing step 1: coverage of the project water interval under the bounded-vacancy assumption, on the
real structure with synthetic deprivation (same design as gate 7).

In each tract piece the true vacancy multiplier m (project vacancy rate over the rate of the rest of the tract) is
drawn from the calibrated distribution (weighted by dwellings), the project's vacant dwellings follow from m, and the
deprivation shares are synthetic. The interval is computed with the minimum purity at each k, with a relative error e
in the CNEFE dwellings of each piece. Reports mean and minimum coverage over the replicates and the median width.

Usage: python3 cobertura_k.py AUDITORIA_SAIDA DIVISAO.csv CENSO_DOM1.parquet CALIBRACAO_M.csv OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import nucleo21 as nu
from conferencia_portao7 import estrutura

KS = (0.72, 1.0, 1.48, 2.58, np.inf)
ERROS, REPLICAS, SEMENTE = (0.0, 0.10), 30, 20261122


def replica(pc, n, mcal, erro, rng):
    d_p, d_s = pc.dom.to_numpy(float), pc.d_s.to_numpy(float)
    o_s = np.where(np.isfinite(pc.o_s) & (pc.o_s > 0), pc.o_s, d_s)
    v_s = np.maximum(0, d_s - o_s)
    m = rng.choice(mcal.m.to_numpy(), len(d_p), p=(mcal.d_s_proj / mcal.d_s_proj.sum()).to_numpy())
    v_p = np.minimum(np.minimum(d_p, v_s), m * d_p * v_s / np.maximum(m * d_p + d_s - d_p, 1e-12))
    occ = d_p - v_p
    sid = pc.sid.to_numpy()
    soma = np.bincount(sid, occ)
    o_sec = o_s[np.unique(sid, return_index=True)[1]]
    occ *= np.minimum(1, o_s / np.maximum(soma[sid], 1e-9))
    c_proj = rng.uniform(0, 1, n)
    c_peca = np.clip(c_proj[pc.proj] + rng.normal(0, 0.1, len(d_p)), 0, 1)
    c_viz = rng.uniform(0, 1, sid.max() + 1)
    resto = np.maximum(o_sec - np.bincount(sid, occ), 0)
    p_s = np.clip((np.bincount(sid, occ * c_peca) + resto * c_viz) / o_sec, 0, 1)
    verdade = np.bincount(pc.proj, occ * c_peca, n) / np.maximum(np.bincount(pc.proj, occ, n), 1e-9)
    d_obs = np.minimum(np.maximum(np.round(d_p * (1 + rng.uniform(-erro, erro, len(d_p)))), 1), d_s)
    out = {}
    for k in KS:
        f = nu.pureza_vacancia_k(d_obs, d_s, o_s, k)
        lo, hi = nu.intervalo_projeto(pc.proj.to_numpy(), p_s[sid], d_obs, f, f, n)
        out[str(k)] = (float(np.mean((verdade >= lo - 1e-9) & (verdade <= hi + 1e-9))), float(np.nanmedian(hi - lo)))
    return out


def main(aud, divisao, censo1, mcal, out):
    rng = np.random.default_rng(SEMENTE)
    u, pc = estrutura(aud, divisao, censo1)
    m = pd.read_csv(mcal)
    res = {}
    for e in ERROS:
        reps = [replica(pc, len(u), m, e, rng) for _ in range(REPLICAS)]
        res[str(e)] = {k: {"cobertura_media": round(float(np.mean([r[k][0] for r in reps])), 4),
                           "cobertura_minima": round(float(np.min([r[k][0] for r in reps])), 4),
                           "largura_mediana": round(float(np.mean([r[k][1] for r in reps])), 4)} for k in reps[0]}
    res["passa_k_1.48_erro_0.10"] = res["0.1"]["1.48"]["cobertura_media"] >= 0.95
    open(out, "w").write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
