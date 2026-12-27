"""Article 3: feasibility of a second narrowing step with the municipal Cadastro Unico of settled families.

Measures only, changes no result. Two parts.

Water ceiling. The Cadastro Unico (August 2026, agrarian reform settlement group, family table) gives, by
municipality, the form of water supply of settled families. Strict deprivation = "Outra forma", upper deprivation =
"Outra forma" + "Cisterna", over the families with an answer, matching the Census rule (stored rain water only in the
upper limit). Premise A: the upper water share of a project is at most the upper Cadastro Unico share of its
municipality. Premise B, weaker: the dwelling-weighted mean over the projects of a municipality is at most that share.
Each premise is bracketed: it surely holds where the project upper bound is already under the ceiling, and surely
fails where the project lower bound is above it. The bracket is tight on the nearly pure projects (purity >= 0.90,
as in the dependence analysis), where the Census share is observed almost without mixing. Effect: median width and
water states with k = 1.48, before and after the ceiling, leaving unchanged the projects whose lower bound is above it.

Electricity tolerance. For each state, the tolerance (0, 100 or 500 m) whose municipal BDGD share best reproduces the
Cadastro Unico share without electricity is chosen on the exploratory part (dwelling-weighted mean absolute error)
and evaluated on the confirmatory part against the fixed 100 m.

Reference "sem_energia" alone and also with "Eletrica sem medidor", since a meterless connection has no consumer unit.

Usage: python3 viabilidade_cadunico.py TABELA_K.parquet PECAS.parquet SETOR_MALHA.parquet CENSO1.parquet
       CADUNICO_ILUM_AGUA.parquet DIVISAO.csv OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "medidas"))
import nucleo21 as nu
from margem_energia import cadunico as cadunico_energia, quantil_ponderado

PURO, MIN, K = 0.90, 30, "1.48"
TOLERANCIAS = (0, 100, 500)


def cadunico_agua(arq):
    d = pd.read_parquet(arq)
    d = d[(d.tabela == 0) & (d.linha >= 2)]
    rot = d[d.coluna == 0].set_index(["cod_municipio", "linha"]).texto
    tot = d.loc[d.groupby(["cod_municipio", "linha"]).coluna.idxmax()]
    tot = tot.assign(categoria=[rot.get((m, li)) for m, li in zip(tot.cod_municipio, tot.linha)],
                     n=pd.to_numeric(tot.texto.str.replace(".", "", regex=False), errors="coerce").fillna(0))
    w = tot.pivot_table(index="cod_municipio", columns="categoria", values="n", aggfunc="sum").fillna(0)
    fam = w[["Rede geral de distribuição", "Poço ou nascente", "Cisterna", "Outra forma"]].sum(axis=1)
    return pd.DataFrame({"cd_mun": w.index, "fam_agua": fam.to_numpy(), "cad_lo": (w["Outra forma"] / fam).to_numpy(),
                         "cad_hi": ((w["Outra forma"] + w["Cisterna"]) / fam).to_numpy()})


def municipio_e_pureza(pecas, setor_malha, censo1, ids):
    pc = pd.read_parquet(pecas)
    pc = pc[pc.cd_sipra.isin(ids) & (pc.dom > 0)]
    pc = pc.merge(pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"}), on="setor", how="left")
    o = pd.read_parquet(censo1, columns=["CD_setor", "V00001"])
    o["o_s"] = pd.to_numeric(o.V00001, errors="coerce")
    pc = pc.merge(o[["CD_setor", "o_s"]], left_on=pc.setor.str[:15], right_on="CD_setor", how="left")
    pc["d_s"] = np.maximum(pc.d_s.fillna(pc.dom), pc.groupby("setor").dom.transform("sum"))
    fmin, _ = nu.pureza_vacancia(pc.dom, pc.d_s, pc.o_s)
    pc["puro_dom"] = pc.dom * (fmin >= PURO)
    pc["cd_mun"] = pc.setor.str[:7]
    g = pc.groupby("cd_sipra")[["puro_dom", "dom"]].sum()
    m = pc.groupby(["cd_sipra", "cd_mun"]).dom.sum().reset_index().sort_values(["cd_sipra", "dom"], ascending=[True, False])
    m = m.drop_duplicates("cd_sipra").set_index("cd_sipra").cd_mun
    return pd.DataFrame({"cd_sipra": g.index, "puro": (g.puro_dom / g.dom >= PURO).to_numpy(), "cd_mun": m.reindex(g.index).to_numpy()})


def colchete(lo, hi, teto, w):
    w = np.asarray(w, float)
    seguro, falha = hi <= teto, lo > teto
    return {"n": int(len(lo)), "vale_com_certeza": round(float(w[seguro].sum() / w.sum()), 4),
            "falha_com_certeza": round(float(w[falha].sum() / w.sum()), 4),
            "projetos_vale": int(seguro.sum()), "projetos_falha": int(falha.sum())}


def agua(t):
    lo, hi = t[f"agua_lo_k{K}"].to_numpy(), t[f"agua_hi_k{K}"].to_numpy()
    teto = t.cad_hi.to_numpy()
    tem = np.isfinite(teto) & (t.fam_agua.to_numpy() >= MIN) & np.isfinite(lo)
    p = t.puro.to_numpy() & tem
    res = {"projetos_com_teto": int(tem.sum()), "projetos_sem_teto": int((~tem).sum()),
           "premissa_A_puros": colchete(lo[p], hi[p], teto[p], t.dom[p]),
           "premissa_A_todos": colchete(lo[tem], hi[tem], teto[tem], t.dom[tem])}
    m = t[tem].assign(Dlo=lambda x: x.dom * x[f"agua_lo_k{K}"], Dhi=lambda x: x.dom * x[f"agua_hi_k{K}"])
    g = m.groupby("cd_mun").agg(D=("dom", "sum"), Dlo=("Dlo", "sum"), Dhi=("Dhi", "sum"), teto=("cad_hi", "first"), fam=("fam_agua", "first"))
    res["premissa_B_municipios"] = colchete((g.Dlo / g.D).to_numpy(), (g.Dhi / g.D).to_numpy(), g.teto.to_numpy(), g.D)
    # premise A: per-project ceiling, contradictions left unchanged
    hi_a = np.where(tem & (lo <= teto), np.minimum(hi, teto), hi)
    # premise B: sharp per-project upper bound under the municipal mean constraint
    m = m.merge(g[["D", "Dlo", "teto"]].rename(columns={"D": "DM", "Dlo": "DloM"}), left_on="cd_mun", right_index=True)
    folga = (m.teto * m.DM - (m.DloM - m.Dlo)) / m.dom
    ok_b = m.DloM <= m.teto * m.DM
    hi_b_m = np.where(ok_b, np.clip(np.minimum(m[f"agua_hi_k{K}"], folga), m[f"agua_lo_k{K}"], None), m[f"agua_hi_k{K}"])
    hi_b = pd.Series(hi, index=t.cd_sipra).copy()
    hi_b.loc[m.cd_sipra.to_numpy()] = hi_b_m
    hi_b = hi_b.to_numpy()

    # relaxed ceiling: slack = weighted 95th percentile of (hi - ceiling) over exploratory pure projects, checked on
    # the confirmatory pure projects
    ex, cf = p & (t.parte.to_numpy() == "exploratoria"), p & (t.parte.to_numpy() == "confirmatoria")
    res["teto_relaxado"], relaxados = {}, {}
    for q in (0.95, 0.99):
        folga = max(0.0, quantil_ponderado(hi[ex] - teto[ex], t.dom.to_numpy()[ex], q))
        teto_r = teto + folga
        relaxados[q] = np.where(tem & (lo <= teto_r), np.minimum(hi, teto_r), hi)
        res["teto_relaxado"][f"p{round(q * 100)}"] = {"folga": round(folga, 4), "puros_exploratoria": int(ex.sum()), "puros_confirmatoria": int(cf.sum()),
                                                     "confirmatoria": colchete(lo[cf], hi[cf], teto_r[cf], t.dom[cf])}

    def resumo(h):
        e = nu.estados(lo, h)
        return {"largura_mediana": round(float(np.nanmedian(h - lo)), 4), "estados": [int((e == k).sum()) for k in (0, 1, 2)]}
    res["efeito"] = {"k_1.48": resumo(hi), "premissa_A": resumo(hi_a), "premissa_B": resumo(hi_b), **{f"teto_relaxado_p{round(q * 100)}": resumo(h) for q, h in relaxados.items()}}
    res["efeito_puros_largura_mediana"] = {"k_1.48": round(float(np.nanmedian((hi - lo)[p])), 4)}
    return res


def energia(t, cad, col="sem_energia"):
    t = t.merge(cad.assign(sem_energia=cad[col]), on="cd_mun", how="left")
    out = {}
    for parte in ("exploratoria", "confirmatoria"):
        x = t[t.parte == parte]
        agg = {f"S{d}": (f"S{d}", "sum") for d in TOLERANCIAS}
        g = x.assign(**{f"S{d}": np.maximum(0, x.dom - x[f"u_{d}"]) for d in TOLERANCIAS}).groupby(["uf", "cd_mun"]).agg(
            D=("dom", "sum"), fam=("fam", "first"), sem_e=("sem_energia", "first"), **agg).reset_index()
        g = g[(g.D >= MIN) & (g.fam >= MIN)]
        for d in TOLERANCIAS:
            g[f"e{d}"] = (g[f"S{d}"] / g.D - g.sem_e / g.fam).abs()
        out[parte] = g
    ex, cf = out["exploratoria"], out["confirmatoria"]
    erro = lambda g, c: float((g[c] * g.D).sum() / g.D.sum())
    escolha = {uf: min(TOLERANCIAS, key=lambda d: erro(g, f"e{d}")) for uf, g in ex.groupby("uf")}
    cf = cf.assign(e_cal=[getattr(r, f"e{escolha.get(r.uf, 100)}") for r in cf.itertuples()])
    viés = lambda g, c: float(((g[c] / g.D - g.sem_e / g.fam) * g.D).sum() / g.D.sum())
    return {"escolha_por_uf": escolha, "municipios_exploratoria": int(len(ex)), "municipios_confirmatoria": int(len(cf)),
            "erro_medio_confirmatoria": {"100m_fixo": round(erro(cf, "e100"), 4), "calibrado_por_uf": round(erro(cf, "e_cal"), 4),
                                         **{f"{d}m_fixo": round(erro(cf, f"e{d}"), 4) for d in TOLERANCIAS}},
            "vies_confirmatoria_bdgd_menos_cadunico": {f"{d}m": round(viés(cf, f"S{d}"), 4) for d in TOLERANCIAS}}


def main(tabela, pecas, setor_malha, censo1, cad, divisao, out):
    t = pd.read_parquet(tabela).merge(pd.read_csv(divisao)[["cd_sipra", "parte"]], on="cd_sipra")
    t = t.merge(municipio_e_pureza(pecas, setor_malha, censo1, set(t.cd_sipra)), on="cd_sipra", how="left")
    t = t.merge(cadunico_agua(cad), on="cd_mun", how="left")
    t["uf"] = t.cd_mun.str[:2]
    ce = cadunico_energia(cad)
    te = t.drop(columns=["fam_agua", "cad_lo", "cad_hi"])
    res = {"puros": int(t.puro.sum()), "agua": agua(t),
           "energia_sem_energia": energia(te, ce),
           "energia_sem_energia_ou_sem_medidor": energia(te, ce.assign(x=ce.sem_energia + ce.sem_medidor), "x")}
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:8])
