"""Article 3, narrowing step 1: calibration of the bounded-vacancy assumption from structure only (no deprivation).

Vacancy rate of a tract: r_s = max(0, d_s - o_s) / d_s, with d_s the CNEFE private dwellings and o_s the Census 2022
occupied private dwellings. In tracts where one universe project holds at least 90% of the CNEFE private dwellings
(proportional share), r_s is essentially the project's vacancy rate. For each municipality with such tracts and with
rural tracts without any project, m = (vacancy rate of the project-dominated tracts) / (vacancy rate of the rural
tracts without project), both pooled by dwellings. The distribution of m across municipalities, weighted by the
dwellings of the project-dominated tracts, gives the bound k of the assumption "the project's vacancy rate is at most
k times the tract's": k95 (main) and k50 and 1 (sensitivities).

Usage: python3 calibra_vacancia.py PECAS.parquet SETOR_MALHA.parquet CENSO_DOM1.parquet MALHA_SETORES.parquet OUT.json
"""
import json
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq


def quantil_ponderado(x, w, q):
    o = np.argsort(x)
    c = np.cumsum(np.asarray(w, float)[o]) / np.sum(w)
    return float(np.asarray(x)[o][np.searchsorted(c, q)])


def main(pecas, setor_malha, censo1, malha, out):
    st = pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"})
    o = pd.read_parquet(censo1, columns=["CD_setor", "V00001"])
    o = o.assign(setor=o.CD_setor.str[:15], o_s=pd.to_numeric(o.V00001, errors="coerce"))[["setor", "o_s"]]
    m = pq.read_table(malha, columns=["CD_SETOR", "SITUACAO", "CD_MUN"]).to_pandas().rename(columns={"CD_SETOR": "setor"})
    s = st.merge(o, on="setor").merge(m, on="setor")
    s = s[(s.d_s > 0) & s.o_s.notna() & (s.o_s > 0)]
    s["vagos"] = np.maximum(0, s.d_s - s.o_s)
    pc = pd.read_parquet(pecas)
    proj = pc.groupby("setor").agg(dom_proj=("dom", "sum"), max_proj=("dom", "max")).reset_index()
    s = s.merge(proj, on="setor", how="left").fillna({"dom_proj": 0, "max_proj": 0})
    s["dominado"] = s.max_proj / s.d_s >= 0.9
    s["sem_projeto"] = (s.dom_proj == 0) & (s.SITUACAO == "Rural")
    a = s[s.dominado].groupby("CD_MUN")[["vagos", "d_s"]].sum()
    b = s[s.sem_projeto].groupby("CD_MUN")[["vagos", "d_s"]].sum()
    t = a.join(b, lsuffix="_proj", rsuffix="_ref", how="inner")
    t = t[(t.d_s_ref >= 30) & (t.vagos_ref > 0)]
    t["m"] = (t.vagos_proj / t.d_s_proj) / (t.vagos_ref / t.d_s_ref)
    res = {"setores_dominados": int(s.dominado.sum()), "municipios": len(t),
           "taxa_vagos_dominados": float(a.vagos.sum() / a.d_s.sum()), "taxa_vagos_rurais_sem_projeto": float(b.vagos.sum() / b.d_s.sum()),
           "m_quantis_ponderados": {str(q): quantil_ponderado(t.m, t.d_s_proj, q) for q in (0.25, 0.5, 0.75, 0.9, 0.95, 0.99)},
           "k95": quantil_ponderado(t.m, t.d_s_proj, 0.95), "k50": quantil_ponderado(t.m, t.d_s_proj, 0.5)}
    t[["m", "d_s_proj"]].to_csv(out.replace(".json", "_m.csv"))
    open(out, "w").write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
