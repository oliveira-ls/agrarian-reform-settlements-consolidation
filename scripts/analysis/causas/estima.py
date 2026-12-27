#!/usr/bin/env python3
"""Exploratory estimation of the validated causal hypotheses H1, H2 and H4 (H3 waits for public credit data).

Adjustment sets are the minimal backdoor sets read from the validated graphs (saida/identificacao.json):
    H1  tempo de entrada -> infraestrutura nao atendida   | regiao, ano de criacao, tamanho
    H2  divergencia de area -> registro fora do prazo     | regiao, ano de criacao, tamanho   (projects past the deadline)
    H4  infraestrutura nao atendida -> registro fora do prazo | superintendencia, ano de criacao (region is nested in it)
Estimator: DoWhy backdoor linear regression (effect on the probability, linear probability model), with the three
refutations of DoWhy: placebo treatment, random common cause and data subsets. An effect is reported as
surviving only if the placebo effect is near zero (its interval includes zero) and the other two keep the sign and stay
within 20% of the estimate. Sensitivity: distance to town added, access map gaps read as not provided, and a binary
version of the entry time. Nothing here is a confirmed causal result until every arrow has an open, carded source.

Usage: python estima.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv OUT.json
"""

import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from dowhy import CausalModel

warnings.filterwarnings("ignore")
np.random.seed(20261105)

REGIAO = {**dict.fromkeys(["AC", "AM", "AP", "PA", "RO", "RR", "TO"], "N"), **dict.fromkeys(["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"], "NE"),
          **dict.fromkeys(["DF", "GO", "MS", "MT"], "CO"), **dict.fromkeys(["ES", "MG", "RJ", "SP"], "SE"), **dict.fromkeys(["PR", "RS", "SC"], "S")}


def num(s):
    return pd.to_numeric(s.astype(str).str.replace(",", "."), errors="coerce")


def dados(unidades, cadastro, perimetros, recorte):
    u = json.load(open(unidades, encoding="utf-8"))["unidades"]
    est = lambda x, i: x["itens"][i]["variantes"][x["itens"][i]["variante_padrao"]]["estado"]
    d = pd.DataFrame([{"cd_sipra": x["id"], "uf": x["uf"], "classe": x["classe_legal"], "fase": x["fase"], "capacidade": x["capacidade"],
                       "agua_na": est(x, "agua") == "nao_atendido", "energia_na": est(x, "energia") == "nao_atendido",
                       "acesso_na": est(x, "acesso") == "nao_atendido", "lacuna": bool(x["itens"]["acesso"].get("lacuna_mapa")),
                       "data_criacao": x["data_criacao"]} for x in u])
    c = pd.read_csv(cadastro, usecols=["cd_sipra", "sr"], dtype=str)
    p = pq.read_table(perimetros, columns=["cd_sipra", "area_hecta", "area_calc_", "data_obten", "num_famili"]).to_pandas().drop_duplicates("cd_sipra")
    r = pd.read_csv(recorte, usecols=["cd_sipra", "d_cidade_km"])
    # the register field called UF is the code prefix, which for five superintendencies is not a state: take the state
    # from the geometry (uf_geografica.py), in uf_geografica.csv next to RECORTE
    g = pd.read_csv(Path(recorte).with_name("uf_geografica.csv"), usecols=["cd_sipra", "uf"], dtype=str).rename(columns={"uf": "uf_geo"})
    d = d.merge(c, on="cd_sipra", how="left").merge(p, on="cd_sipra", how="left").merge(r, on="cd_sipra", how="left")
    d = d.merge(g, on="cd_sipra", how="left")
    if d.uf_geo.isna().any():
        raise ValueError(f"{int(d.uf_geo.isna().sum())} projetos sem UF geografica")
    d["uf_codigo"], d["uf"] = d.uf, d.uf_geo
    criacao = pd.to_datetime(d.data_criacao)
    d["tempo_entrada"] = (criacao - pd.to_datetime(d.data_obten, dayfirst=True, errors="coerce")).dt.days / 365.25
    a, ac = num(d.area_hecta), num(d.area_calc_)
    d["divergencia_area"] = ((ac - a).abs() / a.replace(0, np.nan) > 0.10).astype(float).where(a.notna() & ac.notna())
    d["infra_na"] = (d.agua_na | d.energia_na | (d.acesso_na & ~d.lacuna)).astype(float)
    d["infra_na_lacuna"] = (d.agua_na | d.energia_na | d.acesso_na).astype(float)
    d["registro_fora"] = (d.fase != "07").astype(float)
    d["ano_criacao"] = criacao.dt.year
    d["log_tamanho"] = np.log(d.capacidade.clip(lower=1))
    d["regiao"] = d.uf.map(REGIAO)
    return d


def dummies(d, col, prefixo):
    m = pd.get_dummies(d[col], prefix=prefixo, drop_first=True).astype(float)
    m.columns = [c.replace(" ", "_").replace("-", "_").replace("(", "").replace(")", "") for c in m.columns]
    return m


def estimar(df, t, y, comuns, rotulo):
    df = df[[t, y] + comuns].dropna().reset_index(drop=True)
    m = CausalModel(data=df, treatment=t, outcome=y, common_causes=comuns)
    ie = m.identify_effect(proceed_when_unidentifiable=True)
    est = m.estimate_effect(ie, method_name="backdoor.linear_regression", confidence_intervals=True, test_significance=True)
    ci = est.get_confidence_intervals()
    lo, hi = (float(np.ravel(ci)[0]), float(np.ravel(ci)[-1])) if ci is not None else (None, None)
    ref = {}
    pl = m.refute_estimate(ie, est, method_name="placebo_treatment_refuter", placebo_type="permute", num_simulations=50)
    rc = m.refute_estimate(ie, est, method_name="random_common_cause", num_simulations=50)
    sb = m.refute_estimate(ie, est, method_name="data_subset_refuter", subset_fraction=0.8, num_simulations=50)
    v = float(est.value)
    ref["placebo"] = float(pl.new_effect)
    ref["causa_comum_aleatoria"] = float(rc.new_effect)
    ref["subconjuntos"] = float(sb.new_effect)
    perto = lambda x: abs(x - v) <= 0.2 * abs(v) and np.sign(x) == np.sign(v)
    passa = (lo is not None and lo * hi > 0) and abs(ref["placebo"]) <= 0.2 * abs(v) and perto(ref["causa_comum_aleatoria"]) and perto(ref["subconjuntos"])
    out = {"rotulo": rotulo, "n": len(df), "tratamento": t, "resultado": y, "ajuste": comuns if len(comuns) <= 6 else f"{len(comuns)} variáveis",
           "efeito": round(v, 4), "ic95": [round(lo, 4), round(hi, 4)] if lo is not None else None,
           "media_resultado": round(float(df[y].mean()), 4), "refutacoes": {k: round(x, 4) for k, x in ref.items()}, "sobrevive": bool(passa)}
    print(json.dumps(out, ensure_ascii=False), flush=True)
    return out


def main(unidades, cadastro, perimetros, recorte, out):
    d = dados(unidades, cadastro, perimetros, recorte)
    res = {"projetos": len(d), "excluidos_tempo_negativo": int((d.tempo_entrada < 0).sum())}
    reg = dummies(d, "regiao", "reg")
    base = pd.concat([d, reg], axis=1)
    lugar = ["ano_criacao", "log_tamanho"] + list(reg.columns)
    ok = base[(base.tempo_entrada >= 0) & (base.tempo_entrada <= 40)].copy()
    ok["entrada_longa"] = (ok.tempo_entrada > 2).astype(float)
    r = []
    r.append(estimar(ok, "tempo_entrada", "infra_na", lugar, "H1, efeito por ano de entrada"))
    r.append(estimar(ok, "entrada_longa", "infra_na", lugar, "H1, entrada acima de 2 anos"))
    r.append(estimar(ok, "tempo_entrada", "infra_na", lugar + ["d_cidade_km"], "H1, com a distância à cidade"))
    r.append(estimar(ok, "tempo_entrada", "infra_na_lacuna", lugar, "H1, lacuna do mapa como não atendido"))
    for item in ("agua_na", "energia_na", "acesso_na"):
        ok[item + "_f"] = ok[item].astype(float)
        r.append(estimar(ok, "tempo_entrada", item + "_f", lugar, f"H1, só {item.split('_')[0]}"))
    venc = base[base.classe != "antes_do_prazo"].copy()
    r.append(estimar(venc, "divergencia_area", "registro_fora", lugar, "H2, projetos vencidos"))
    sr = dummies(venc, "sr", "sr")
    venc2 = pd.concat([venc, sr], axis=1)
    r.append(estimar(venc2, "infra_na", "registro_fora", ["ano_criacao"] + list(sr.columns), "H4, projetos vencidos"))
    res["estimativas"] = r
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:6])
