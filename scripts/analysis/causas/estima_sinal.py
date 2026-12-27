#!/usr/bin/env python3
"""H1 re-estimated on a signal layer built from the data audit (auditoria_sinal.json).

Signal layer:
- Entry time only where it measures a contested acquisition (Desapropriação, Compra e Venda, Adjudicação), without the
  same-day or up-to-30-day records (default filling), negative values or more than 25 years.
- Continuous outcomes instead of decided states: electricity at the 100 m point, access at the 5 km point only for
  projects without a map gap, and water as the interval midpoint only where the interval is at most 0.2 wide.
- Estimates for Brazil and for the North apart from the rest, since the North dominates the deprivation.
Same estimator, refutations and unobserved common cause test as estima.py and sensibilidade_nao_observada.py.

Usage: python estima_sinal.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv OUT.json
"""

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from dowhy import CausalModel

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estima import dados, dummies  # noqa: E402

warnings.filterwarnings("ignore")
np.random.seed(20261105)
FORMAS = {"Desapropriação", "Compra e Venda", "Adjudicação"}


def estimar(df, t, y, comuns, rotulo):
    df = df[[t, y] + comuns].dropna().reset_index(drop=True)
    if len(df) < 200:
        return {"rotulo": rotulo, "n": len(df), "nota": "amostra pequena, não estimado"}
    m = CausalModel(data=df, treatment=t, outcome=y, common_causes=comuns)
    ie = m.identify_effect(proceed_when_unidentifiable=True)
    est = m.estimate_effect(ie, method_name="backdoor.linear_regression", confidence_intervals=True)
    lo, hi = (float(x) for x in np.ravel(est.get_confidence_intervals())[[0, -1]])
    v = float(est.value)
    pl = float(m.refute_estimate(ie, est, method_name="placebo_treatment_refuter", placebo_type="permute", num_simulations=30).new_effect)
    sb = float(m.refute_estimate(ie, est, method_name="data_subset_refuter", subset_fraction=0.8, num_simulations=30).new_effect)
    uc = float(np.ravel(m.refute_estimate(ie, est, method_name="add_unobserved_common_cause", confounders_effect_on_treatment="linear",
                                         confounders_effect_on_outcome="linear", effect_strength_on_treatment=0.2 * float(df[t].std()),
                                         effect_strength_on_outcome=0.2 * float(df[y].std())).new_effect)[0])
    passa = lo * hi > 0 and abs(pl) <= 0.2 * abs(v) and np.sign(sb) == np.sign(v) and abs(sb - v) <= 0.2 * abs(v)
    out = {"rotulo": rotulo, "n": len(df), "efeito_por_ano": round(v, 5), "ic95": [round(lo, 5), round(hi, 5)],
           "media_resultado": round(float(df[y].mean()), 4), "placebo": round(pl, 5), "subconjuntos": round(sb, 5),
           "causa_nao_observada_0_2": round(uc, 5), "passa_basicas": bool(passa), "resiste_nao_observada": bool(passa and np.sign(uc) == np.sign(v) and abs(uc) >= 0.5 * abs(v))}
    print(json.dumps(out, ensure_ascii=False), flush=True)
    return out


def main(unidades, cadastro, perimetros, recorte, out):
    d = dados(unidades, cadastro, perimetros, recorte)
    u = {x["id"]: x for x in json.load(open(unidades, encoding="utf-8"))["unidades"]}
    it = lambda i, k: d.cd_sipra.map(lambda c: u[c]["itens"][i][k])
    d["energia_ponto"] = it("energia", "ponto")
    d["acesso_ponto"] = it("acesso", "ponto").where(~d.lacuna)
    ag = d.cd_sipra.map(lambda c: u[c]["itens"]["agua"]["variantes"]["k1.48"])
    lo, hi = ag.map(lambda v: v["lo"]), ag.map(lambda v: v["hi"])
    d["agua_meio"] = ((lo + hi) / 2).where((hi - lo) <= 0.2)
    forma = d.merge(pq.read_table(perimetros, columns=["cd_sipra", "forma_obte"]).to_pandas().drop_duplicates("cd_sipra"), on="cd_sipra", how="left").forma_obte
    s = d[forma.isin(FORMAS).values & (d.tempo_entrada > 30 / 365.25) & (d.tempo_entrada <= 25)].copy()
    reg = dummies(s, "regiao", "reg")
    s = pd.concat([s, reg], axis=1)
    lugar = ["ano_criacao", "log_tamanho"] + list(reg.columns)
    res = {"camada_de_sinal": {"projetos": len(s), "de": len(d)}, "estimativas": []}
    for y, nome in (("agua_meio", "água, ponto médio de intervalo estreito"), ("energia_ponto", "energia, medida a 100 m"),
                    ("acesso_ponto", "acesso, medida a 5 km sem lacuna do mapa")):
        res["estimativas"].append(estimar(s, "tempo_entrada", y, lugar, f"H1 Brasil, {nome}"))
        norte = s[s.regiao == "N"]
        res["estimativas"].append(estimar(norte, "tempo_entrada", y, ["ano_criacao", "log_tamanho"], f"H1 Norte, {nome}"))
        resto = s[s.regiao != "N"]
        res["estimativas"].append(estimar(resto, "tempo_entrada", y, ["ano_criacao", "log_tamanho"] + [c for c in reg.columns if c != "reg_N"],
                                          f"H1 fora do Norte, {nome}"))
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res["camada_de_sinal"]))


if __name__ == "__main__":
    main(*sys.argv[1:6])
