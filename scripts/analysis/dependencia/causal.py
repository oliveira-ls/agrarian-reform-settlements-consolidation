"""Article 3: exploratory causal assessment (not registered) of the associations between the three deprivations, with
DoWhy. Pure-sector projects only, where water is observed almost without mixing.

DAG: distance to town, Superintendencia, project age and log of dwellings are common causes of the three
deprivations. Access -> energy (grid extension follows roads), access -> water (truck supply and works depend on
roads), energy -> water (pumps of wells and network systems need electricity). Three questions, each with the
backdoor set implied by the DAG: energy -> water (adjusting for access and the common causes), access -> energy and
access -> water (total effect, without adjusting for the mediator energy). Linear regression estimator, and the
refuters placebo (permute), random common cause, data subset (80%, 100 runs) and an unobserved common cause of
moderate strength.

Usage: python3 causal.py PROJETOS_PUROS.parquet OUT.json (in an environment with DoWhy)
"""
import json
import sys

import numpy as np
import pandas as pd
from dowhy import CausalModel

SEMENTE = 20261121


def grafo(sr_cols):
    comuns = ["d_cidade_km", "idade", "log_dom"] + sr_cols
    arestas = [f"{c} -> {y}" for c in comuns for y in ("agua", "energia", "acesso")]
    arestas += ["acesso -> energia", "acesso -> agua", "energia -> agua"]
    return "digraph {" + "; ".join(arestas) + "}"


def avalia(df, g, tratamento, desfecho):
    m = CausalModel(data=df, treatment=tratamento, outcome=desfecho, graph=g)
    est_id = m.identify_effect(proceed_when_unidentifiable=True)
    est = m.estimate_effect(est_id, method_name="backdoor.linear_regression", confidence_intervals=True)
    ic = np.asarray(est.get_confidence_intervals()).ravel().tolist()
    r = {"efeito": float(est.value), "ic95": [float(v) for v in ic], "conjunto_backdoor": sorted(est_id.get_backdoor_variables())}
    pl = m.refute_estimate(est_id, est, method_name="placebo_treatment_refuter", placebo_type="permute", num_simulations=100, random_seed=SEMENTE)
    rc = m.refute_estimate(est_id, est, method_name="random_common_cause", num_simulations=100, random_seed=SEMENTE)
    ds = m.refute_estimate(est_id, est, method_name="data_subset_refuter", subset_fraction=0.8, num_simulations=100, random_seed=SEMENTE)
    uc = m.refute_estimate(est_id, est, method_name="add_unobserved_common_cause", confounders_effect_on_treatment="linear",
                           confounders_effect_on_outcome="linear", effect_strength_on_treatment=0.05, effect_strength_on_outcome=0.05)
    pv = lambda x: float(x.refutation_result["p_value"]) if isinstance(getattr(x, "refutation_result", None), dict) and "p_value" in x.refutation_result else None
    r["refutacao"] = {
        "placebo": {"efeito": float(pl.new_effect), "p": pv(pl), "aprovado": abs(pl.new_effect) < 0.1 * abs(est.value)},
        "causa_comum_aleatoria": {"efeito": float(rc.new_effect), "variacao_relativa": float(abs(rc.new_effect - est.value) / abs(est.value)),
                                  "aprovado": abs(rc.new_effect - est.value) / abs(est.value) < 0.10},
        "subconjunto": {"efeito": float(ds.new_effect), "aprovado": ic[0] <= ds.new_effect <= ic[1]},
        "causa_comum_nao_observada": {"efeito": float(np.mean(uc.new_effect)) if np.ndim(uc.new_effect) else float(uc.new_effect)}}
    return r


def main(arq, out):
    p = pd.read_parquet(arq)
    sr = pd.get_dummies(p.sr_componente, prefix="sr", drop_first=True).astype(float)
    sr.columns = [f"sr{i}" for i in range(sr.shape[1])]
    df = pd.concat([p[["agua", "energia", "acesso", "d_cidade_km", "idade", "log_dom"]].reset_index(drop=True), sr], axis=1)
    g = grafo(list(sr.columns))
    np.random.seed(SEMENTE)
    res = {"projetos_puros": len(df), "analise": "exploratoria, nao registrada",
           "energia_para_agua": avalia(df, g, "energia", "agua"),
           "acesso_para_energia": avalia(df, g, "acesso", "energia"),
           "acesso_para_agua_total": avalia(df, g, "acesso", "agua")}
    open(out, "w").write(json.dumps(res, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
    print(json.dumps(res, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))


if __name__ == "__main__":
    main(*sys.argv[1:3])
