"""Article 3, protocol 2.1, section 6 and gate 3: energy margin of the false "atendido", measured in the exploratory part.

Each project gets the municipality that holds most of its CNEFE private dwellings (first seven digits of the tract
code). For each municipality, the BDGD share without consumer unit is the sum of max(0, D - U_100) over the
exploratory projects divided by the sum of D. The main reference is the Cadastro Unico of August 2026 (families of
the agrarian reform settlement group, type of lighting, family table): without energy = oil, kerosene or gas, candle
and other form, over the families with an answer. "Elétrica sem medidor" is reported apart, and also added to the
reference in a variant. The sensitivity reference is the 2017 Agricultural Census, table 6778, establishments of
"concessionário(a) ou assentado(a) aguardando titulação definitiva" without electricity, over those with an answer.
Municipalities enter with at least 30 dwellings in exploratory perimeters and 30 families (or establishments) in the
reference. The measured margin is the 90th percentile of the positive differences (reference minus BDGD), weighted by
the families (or establishments) of the reference, and the applied margin is the largest of 0.10 and the measure.

Usage: python3 margem_energia.py MEDIDAS.parquet DIVISAO.csv PARTES_DIR CADUNICO_ILUMINACAO.parquet CENSO_AGRO_DIR OUT.json
"""
import glob
import json
import sys

import numpy as np
import pandas as pd

MIN, PISO, QUANTIL = 30, 0.10, 0.90
SEM_ENERGIA = ["Óleo, querosene ou gás", "Vela", "Outra forma"]


def quantil_ponderado(x, w, q):
    o = np.argsort(x)
    x, w = np.asarray(x)[o], np.asarray(w, float)[o]
    c = np.cumsum(w) / w.sum()
    return float(x[np.searchsorted(c, q)])


def municipio_projeto(partes_dir):
    p = pd.concat(pd.read_parquet(f, columns=["cd_sipra", "setor", "dom"]) for f in sorted(glob.glob(f"{partes_dir}/*_assent_setor.parquet")))
    p["cd_mun"] = p.setor.str[:7]
    m = p.groupby(["cd_sipra", "cd_mun"]).dom.sum().reset_index().sort_values(["cd_sipra", "dom"], ascending=[True, False])
    return m.drop_duplicates("cd_sipra")[["cd_sipra", "cd_mun"]]


def cadunico(arq):
    d = pd.read_parquet(arq)
    d = d[d.tabela == 0]
    cat = d[d.linha == 1].set_index(["cod_municipio", "coluna"]).texto
    tot = d[d.texto.eq("TOTAL") & d.coluna.eq(0)][["cod_municipio", "linha"]]
    t = d.merge(tot, on=["cod_municipio", "linha"])
    t = t[(t.coluna >= 1)]
    t["categoria"] = [cat.get((m, c - 1)) for m, c in zip(t.cod_municipio, t.coluna)]
    t = t[t.categoria.notna()]
    t["n"] = pd.to_numeric(t.texto.str.replace(".", "", regex=False), errors="coerce").fillna(0)
    w = t.pivot_table(index="cod_municipio", columns="categoria", values="n", aggfunc="sum").fillna(0)
    resp = w.drop(columns=["Sem Resposta"], errors="ignore").sum(axis=1)
    return pd.DataFrame({"cd_mun": w.index, "fam": resp.to_numpy(), "sem_energia": w[SEM_ENERGIA].sum(axis=1).to_numpy(),
                         "sem_medidor": w["Elétrica sem medidor"].to_numpy()})


def censo_agro(pasta):
    d = pd.concat(pd.read_parquet(f) for f in sorted(glob.glob(f"{pasta}/sidra_6778_energia_*.parquet")))
    d = d[d.D5N.str.startswith("Concession") & (d.D6N == "Total") & (d.D7N == "Total") & (d.D8N == "Total") & (d.D9N == "Total")]
    d["v"] = pd.to_numeric(d.V, errors="coerce").fillna(0)
    w = d.pivot_table(index="D1C", columns="D4N", values="v", aggfunc="sum").fillna(0)
    return pd.DataFrame({"cd_mun": w.index, "fam": (w["Tinham"] + w["Não tinham"]).to_numpy(), "sem_energia": w["Não tinham"].to_numpy()})


def margem(bdgd, ref, col="sem_energia"):
    t = bdgd.merge(ref, on="cd_mun")
    t = t[(t.D >= MIN) & (t.fam >= MIN)].copy()
    t["frac_ref"] = t[col] / t.fam
    t["dif"] = t.frac_ref - t.frac_bdgd
    pos = t[t.dif > 0]
    m = quantil_ponderado(pos.dif, pos.fam, QUANTIL) if len(pos) else 0.0
    return {"municipios": int(len(t)), "diferencas_positivas": int(len(pos)), "margem_medida": round(m, 4),
            "margem_aplicada": round(max(PISO, m), 4), "mediana_dif": round(float(t.dif.median()), 4),
            "frac_ref_ponderada": round(float((t[col]).sum() / t.fam.sum()), 4),
            "frac_bdgd_ponderada": round(float(t.S.sum() / t.D.sum()), 4)}


def main(medidas, divisao, partes_dir, cad, agro, out):
    r = pd.read_parquet(medidas, columns=["cd_sipra", "dom", "u_100"])
    d = pd.read_csv(divisao)
    r = r.merge(d[["cd_sipra", "parte"]], on="cd_sipra").merge(municipio_projeto(partes_dir), on="cd_sipra", how="left")
    r = r[r.parte == "exploratoria"]
    r["S"] = np.maximum(0, r.dom - r.u_100)
    b = r.groupby("cd_mun").agg(D=("dom", "sum"), S=("S", "sum")).reset_index()
    b["frac_bdgd"] = b.S / b.D
    c = cadunico(cad)
    res = {"projetos_exploratoria": int(len(r)), "sem_municipio": int(r.cd_mun.isna().sum()),
           "cadunico": margem(b, c), "cadunico_com_sem_medidor": margem(b, c.assign(x=c.sem_energia + c.sem_medidor), "x"),
           "censo_agro_2017": margem(b, censo_agro(agro))}
    open(out, "w").write(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:7])
