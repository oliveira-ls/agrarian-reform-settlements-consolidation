"""Article 3: independence between the three deprivations tested by its definition (joint distribution equal to the
product of the marginals), as a complement to the partial correlations of H4. Exploratory analysis, not registered.

Data: all pure-sector projects (minimum purity rule), central deprivations (water midpoint, energy and access point
values), covariates distance to town and Superintendencia, and the item states of all 7,135 projects.
For each pair of items:
1. Distance correlation (zero if and only if independence, for finite first moments), unconditional and on the
   residuals after the covariates, with a permutation test (2,000 permutations).
2. Mutual information of the tercile classes and the largest gap |P(i, j) - P(i) P(j)|, with a permutation test.
3. On the three states of all projects: the 3 x 3 table of joint probabilities against the product of the marginals,
   mutual information and permutation test.
Writes the pure-sector dataset for the causal analysis and a JSON with the tests.

Usage: python3 independencia.py TABELA.parquet DIVISAO.csv SIPRA.csv RECORTE.csv PECAS.parquet SETOR_MALHA.parquet CENSO_DOM1.parquet OUT_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import nucleo21 as nu

PURO, PERM, SEMENTE = 0.90, 2000, 20261120
PARES = (("agua", "energia"), ("agua", "acesso"), ("energia", "acesso"))


def dcor(x, y):
    def centra(v):
        d = np.abs(v[:, None] - v[None, :])
        return d - d.mean(0) - d.mean(1)[:, None] + d.mean()
    A, B = centra(x), centra(y)
    v = (A * B).mean()
    return float(np.sqrt(max(v, 0) / np.sqrt((A * A).mean() * (B * B).mean())))


def info_mutua(a, b):
    t = pd.crosstab(a, b).to_numpy() / len(a)
    pa, pb = t.sum(1, keepdims=True), t.sum(0, keepdims=True)
    m = t > 0
    return float((t[m] * np.log(t[m] / (pa @ pb)[m])).sum()), float(np.abs(t - pa @ pb).max())


def perm(estat, x, y, rng):
    obs = estat(x, y)
    nulo = np.array([estat(x, rng.permutation(y)) for _ in range(PERM)])
    return obs, float((1 + (nulo >= obs).sum()) / (PERM + 1))


def residuos(v, Z):
    Z1 = np.column_stack([np.ones(len(Z)), Z])
    b, *_ = np.linalg.lstsq(Z1, v, rcond=None)
    return v - Z1 @ b


def main(tabela, divisao, sipra, recorte, pecas, setor_malha, censo1, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t = pd.read_parquet(tabela).merge(pd.read_csv(divisao)[["cd_sipra", "parte", "componente", "sr_componente"]], on="cd_sipra")
    t = t.merge(pd.read_csv(sipra, usecols=["cd_sipra", "data_criacao"]), on="cd_sipra")
    t = t.merge(pd.read_csv(recorte, usecols=["cd_sipra", "d_cidade_km"]), on="cd_sipra", how="left")
    t["idade"] = (pd.Timestamp(2026, 11, 3) - pd.to_datetime(t.data_criacao, dayfirst=True)).dt.days / 365.25
    pc = pd.read_parquet(pecas)
    pc = pc[pc.cd_sipra.isin(t.cd_sipra) & (pc.dom > 0)]
    pc = pc.merge(pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"}), on="setor", how="left")
    o = pd.read_parquet(censo1, columns=["CD_setor", "V00001"])
    o["o_s"] = pd.to_numeric(o.V00001, errors="coerce")
    pc = pc.merge(o[["CD_setor", "o_s"]], left_on=pc.setor.str[:15], right_on="CD_setor", how="left")
    pc["d_s"] = np.maximum(pc.d_s.fillna(pc.dom), pc.groupby("setor").dom.transform("sum"))
    fmin, _ = nu.pureza_vacancia(pc.dom, pc.d_s, pc.o_s)
    pc["puro_dom"] = pc.dom * (fmin >= PURO)
    g = pc.groupby("cd_sipra")[["puro_dom", "dom"]].sum()
    t["puro"] = t.cd_sipra.map(g.puro_dom / g.dom >= PURO).fillna(False).astype(bool)
    p = t[t.puro].reset_index(drop=True)
    p = p.assign(agua=(p.agua_lo + p.agua_hi) / 2, d_cidade_km=p.d_cidade_km.fillna(p.d_cidade_km.median()), log_dom=np.log(p.dom))
    p[["cd_sipra", "parte", "componente", "sr_componente", "agua", "energia", "acesso", "d_cidade_km", "idade", "log_dom"]].to_parquet(out / "projetos_puros.parquet", index=False)
    Z = np.column_stack([p.d_cidade_km, pd.get_dummies(p.sr_componente, drop_first=True).to_numpy(float)])
    rng = np.random.default_rng(SEMENTE)
    res = {"projetos_puros": len(p), "permutacoes": PERM, "pares": {}}
    for a, b in PARES:
        x, y = p[a].to_numpy(), p[b].to_numpy()
        rx, ry = residuos(x, Z), residuos(y, Z)
        ta, tb = pd.qcut(pd.Series(x).rank(method="first"), 3, labels=False), pd.qcut(pd.Series(y).rank(method="first"), 3, labels=False)
        d0, pd0 = perm(dcor, x, y, rng)
        d1, pd1 = perm(dcor, rx, ry, rng)
        mi, pmi = perm(lambda u, v: info_mutua(u, v)[0], ta.to_numpy(), tb.to_numpy(), rng)
        res["pares"][f"{a}-{b}"] = {"dcor": d0, "p_dcor": pd0, "dcor_condicional": d1, "p_dcor_condicional": pd1,
                                               "info_mutua_tercis": mi, "p_info_mutua": pmi,
                                               "maior_desvio_conjunta_produto": info_mutua(ta, tb)[1]}
    st = {}
    for a, b in PARES:
        ea, eb = t[f"estado_{a}"].to_numpy(), t[f"estado_{b}"].to_numpy()
        mi, pmi = perm(lambda u, v: info_mutua(u, v)[0], ea, eb, rng)
        tab = pd.crosstab(ea, eb, normalize=True)
        prod = np.outer(tab.sum(1), tab.sum(0))
        st[f"{a}-{b}"] = {"info_mutua": mi, "p": pmi, "conjunta": tab.round(4).values.tolist(), "produto_marginais": np.round(prod, 4).tolist()}
    res["estados_todos_projetos"] = st
    (out / "independencia.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res["pares"], ensure_ascii=False, indent=1))
    print(json.dumps({k: {"info_mutua": v["info_mutua"], "p": v["p"]} for k, v in st.items()}, indent=1))




if __name__ == "__main__":
    main(*sys.argv[1:9])
