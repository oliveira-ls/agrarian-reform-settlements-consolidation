#!/usr/bin/env python3
"""Unobserved common cause refutation for the effects that survived the three basic refutations in estima.py.

DoWhy simulates a confounder with linear effect on treatment and outcome over a grid of strengths and re-estimates.
Reported: the effect at each strength and the smallest strength (as a share of the treatment and outcome standard
deviations) at which the effect changes sign or its interval reaches zero.

Usage: python sensibilidade_nao_observada.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv OUT.json
"""

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from dowhy import CausalModel

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estima import dados, dummies  # noqa: E402

warnings.filterwarnings("ignore")
np.random.seed(20261105)
FORCAS = [0.01, 0.02, 0.05, 0.1, 0.2]


def testar(df, t, y, comuns, rotulo):
    df = df[[t, y] + comuns].dropna().reset_index(drop=True)
    m = CausalModel(data=df, treatment=t, outcome=y, common_causes=comuns)
    ie = m.identify_effect(proceed_when_unidentifiable=True)
    est = m.estimate_effect(ie, method_name="backdoor.linear_regression")
    linhas = []
    for f in FORCAS:
        kt = f * float(df[t].std())
        ky = f * float(df[y].std())
        r = m.refute_estimate(ie, est, method_name="add_unobserved_common_cause", confounders_effect_on_treatment="linear",
                              confounders_effect_on_outcome="linear", effect_strength_on_treatment=kt, effect_strength_on_outcome=ky)
        linhas.append({"forca_relativa": f, "efeito": round(float(np.ravel(r.new_effect)[0]), 5)})
    vira = next((l["forca_relativa"] for l in linhas if np.sign(l["efeito"]) != np.sign(est.value) or abs(l["efeito"]) < 1e-6), None)
    out = {"rotulo": rotulo, "efeito": round(float(est.value), 5), "grade": linhas, "forca_que_anula": vira}
    print(json.dumps(out, ensure_ascii=False), flush=True)
    return out


def main(unidades, cadastro, perimetros, recorte, out):
    d = dados(unidades, cadastro, perimetros, recorte)
    reg = dummies(d, "regiao", "reg")
    base = pd.concat([d, reg], axis=1)
    lugar = ["ano_criacao", "log_tamanho"] + list(reg.columns)
    ok = base[(base.tempo_entrada >= 0) & (base.tempo_entrada <= 40)].copy()
    for item in ("agua_na", "acesso_na"):
        ok[item + "_f"] = ok[item].astype(float)
    venc = base[base.classe != "antes_do_prazo"].copy()
    r = [testar(ok, "tempo_entrada", "infra_na_lacuna", lugar, "H1, lacuna do mapa como não atendido"),
         testar(ok, "tempo_entrada", "agua_na_f", lugar, "H1, só água"),
         testar(ok, "tempo_entrada", "acesso_na_f", lugar, "H1, só acesso"),
         testar(venc, "divergencia_area", "registro_fora", lugar, "H2, projetos vencidos")]
    Path(out).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:6])
