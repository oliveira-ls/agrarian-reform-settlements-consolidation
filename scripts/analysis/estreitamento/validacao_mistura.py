"""Article 3: validation of the water approximation on real data by artificial mixing (pseudo-mixing).

In a nearly pure project the water share is observed almost without mixing, so it serves as a known truth. Each
pure project is merged with one real rural tract without any project from the same municipality, drawn at random
(seed SEMENTE, several draws per project). The merged tract has the occupied dwellings, the CNEFE dwellings and the
deprivation counts of both. The project interval is then computed by the article's method (vacancy bound k and
ecological bounds) and checked against the project's own share: coverage when the lower bound, computed from the
lower tract share, is at most the project's lower share and the upper bound is at least its upper share. The test
uses only real counts, so it also tests the vacancy assumption, because the true vacancy of the project and of the
neighbour tract are the observed ones.

Usage: python3 validacao_mistura.py PECAS.parquet SETOR_MALHA.parquet CENSO_DIR MALHA_SETORES.parquet DIVISAO.csv OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "medidas"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import agua as ag
import nucleo21 as nu

KS = (0.72, 1.0, 1.48, 2.58, np.inf)
SEMENTE, SORTEIOS, PURO = 20261123, 20, 0.90
ESTRATOS = ((0.0, 0.3), (0.3, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.01))


def main(pecas, setor_malha, censo, malha, divisao, out):
    u = pd.read_csv(divisao)
    pc = pd.read_parquet(pecas)
    pc = pc[pc.cd_sipra.isin(set(u.cd_sipra)) & (pc.dom > 0)]
    ds = pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"})
    c = Path(censo)
    d1 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio1_BR.parquet", columns=["CD_setor", "V00001"])
    d2 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.parquet", columns=["setor"] + ag.AGUA)
    m = pq.read_table(malha, columns=["CD_SETOR", "SITUACAO", "CD_MUN"]).to_pandas().rename(columns={"CD_SETOR": "setor"})
    pc = pc.merge(ds, on="setor", how="left").merge(m[["setor", "CD_MUN"]], on="setor", how="left")
    o1 = d1.assign(setor15=d1.CD_setor.str[:15], o_s=pd.to_numeric(d1.V00001, errors="coerce"))[["setor15", "o_s"]]
    pc = pc.merge(o1, left_on=pc.setor.str[:15], right_on="setor15", how="left")
    pc["d_s"] = np.maximum(pc.d_s.fillna(pc.dom), pc.groupby("setor").dom.transform("sum"))
    fmin, _ = nu.pureza_vacancia(pc.dom, pc.d_s, pc.o_s)
    pc["puro_dom"] = pc.dom * (fmin >= PURO)
    g = pc.groupby("cd_sipra")[["puro_dom", "dom"]].sum()
    puros = set(g.index[g.puro_dom / g.dom >= PURO])
    tocados = set(pc.setor)
    viz = m[(m.SITUACAO == "Rural") & ~m.setor.isin(tocados) & m.CD_MUN.isin(set(pc.CD_MUN))]
    alvo = set(pc[pc.cd_sipra.isin(puros)].setor.str[:15]) | set(viz.setor.str[:15])
    fx = ag.faixas_censo(d1[d1.CD_setor.str[:15].isin(alvo)], d2[d2.setor.str[:15].isin(alvo)])
    fx = fx[fx.o_s.notna() & (fx.o_s > 0) & ~((fx.p_lo == 0) & (fx.p_hi == 1))]
    viz = viz.assign(setor15=viz.setor.str[:15]).merge(fx, on="setor15").merge(ds, on="setor")
    viz = viz[viz.d_s > 0]
    # each pure project as one block: its tracts summed (occupied, CNEFE dwellings, deprivation counts)
    pp = pc[pc.cd_sipra.isin(puros)].drop(columns=["o_s"]).merge(fx, left_on=pc[pc.cd_sipra.isin(puros)].setor.str[:15], right_on="setor15", how="inner", suffixes=("", "_f"))
    pp = pp.drop_duplicates(["cd_sipra", "setor"])
    blocos = pp.groupby("cd_sipra").apply(lambda x: pd.Series({"d_p": x.dom.sum(), "d_s": x.d_s.sum(), "o_s": x.o_s.sum(),
                                                               "c_lo": (x.p_lo * x.o_s).sum(), "c_hi": (x.p_hi * x.o_s).sum(),
                                                               "mun": x.CD_MUN.mode().iloc[0]}), include_groups=False).reset_index()
    blocos = blocos[blocos.mun.isin(set(viz.CD_MUN)) & (blocos.o_s > 0)]
    rng = np.random.default_rng(SEMENTE)
    por_mun = {k: v for k, v in viz.groupby("CD_MUN")}
    linhas = []
    for b in blocos.itertuples():
        cand = por_mun[b.mun]
        for _ in range(SORTEIOS):
            n = cand.iloc[rng.integers(len(cand))]
            o_mix, d_mix = b.o_s + n.o_s, b.d_s + n.d_s
            p_lo, p_hi = (b.c_lo + n.p_lo * n.o_s) / o_mix, (b.c_hi + n.p_hi * n.o_s) / o_mix
            linhas.append((b.cd_sipra, b.d_p, d_mix, o_mix, p_lo, p_hi, b.c_lo / b.o_s, b.c_hi / b.o_s, b.o_s / o_mix))
    t = pd.DataFrame(linhas, columns=["cd_sipra", "d_p", "d_s", "o_s", "p_lo", "p_hi", "v_lo", "v_hi", "fracao_projeto"])
    res = {"projetos_puros_validados": int(t.cd_sipra.nunique()), "misturas": len(t),
           "fracao_do_projeto_no_setor_misturado": {q: round(float(t.fracao_projeto.quantile(float(q))), 3) for q in ("0.1", "0.5", "0.9")}, "por_k": {}}
    for k in KS:
        f = nu.pureza_vacancia_k(t.d_p, t.d_s, t.o_s, k)
        lo, _ = nu.limites_mistura(t.p_lo, f)
        _, hi = nu.limites_mistura(t.p_hi, f)
        cob = (lo <= t.v_lo + 1e-9) & (hi >= t.v_hi - 1e-9)
        res["por_k"]["inf" if np.isinf(k) else str(k)] = {"cobertura": round(float(cob.mean()), 4),
                                                          "cobertura_por_projeto_p10": round(float(cob.groupby(t.cd_sipra).mean().quantile(0.1)), 4),
                                                          "largura_mediana": round(float(np.median(hi - lo)), 4),
                                                          "por_estrato_da_fracao": {f"{a:.1f}-{b:.1f}": {"misturas": int(m.sum()), "cobertura": round(float(cob[m].mean()), 4),
                                                                                                         "largura_mediana": round(float(np.median((hi - lo)[m])), 4)}
                                                                                    for a, b in ESTRATOS for m in [(t.fracao_projeto >= a) & (t.fracao_projeto < b)] if m.any()}}
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:7])
