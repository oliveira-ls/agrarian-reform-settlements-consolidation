#!/usr/bin/env python3
"""Complete causal search with public data, as fixed before running (articles/artigo_03_tipologia_indice_modelagem/analise/causas_busca_completa.md).

For every hypothesis, treatment and outcome: five adjustment forms (OLS HC1, OLS clustered by UF, year and UF fixed
effects clustered by UF, LinearDML, CausalForestDML with region effects), minimum detectable effect and precision of
the null, Cinelli and Hazlett robustness value on the fixed effects form, Holm correction, the subset created from
2008 and the description of projects without distance to town. Each path is classified by the plan's rules.

Scales for the precision rule: entry time over 10 years, binary treatments by a change of category, number of items by
one item, the continuous log area ratio by one standard deviation (the plan did not fix this last scale).

Usage: python busca_completa.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv OUT_DIR
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import statsmodels.api as sm
from econml.dml import CausalForestDML, LinearDML
from scipy import stats
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from estima import dados  # noqa: E402

SEMENTE = 20261105
FORMAS = {"Desapropriação", "Compra e Venda", "Adjudicação"}
PLANO = "504dc66f56b98db02e95013689077544a72d8136f55bbac519098e93ffe5aca9"


def base(unidades, cadastro, perimetros, recorte):
    d = dados(unidades, cadastro, perimetros, recorte)
    u = {x["id"]: x for x in json.load(open(unidades, encoding="utf-8"))["unidades"]}
    it = lambda i, k: d.cd_sipra.map(lambda c: u[c]["itens"][i][k])
    d["energia_ponto"] = it("energia", "ponto")
    d["acesso_ponto"] = it("acesso", "ponto").where(~d.lacuna)
    ag = d.cd_sipra.map(lambda c: u[c]["itens"]["agua"]["variantes"]["k1.48"])
    lo, hi = ag.map(lambda v: v["lo"]), ag.map(lambda v: v["hi"])
    d["agua_meio"] = ((lo + hi) / 2).where((hi - lo) <= 0.2)
    d["agua_na_f"] = d.agua_na.astype(float)
    d["energia_na_f"] = d.energia_na.astype(float)
    d["acesso_na_f"] = d.acesso_na.astype(float).where(~d.lacuna)
    d["n_itens_na"] = d.agua_na.astype(float) + d.energia_na.astype(float) + (d.acesso_na & ~d.lacuna).astype(float)
    per = pq.read_table(perimetros, columns=["cd_sipra", "forma_obte", "area_hecta", "area_calc_"]).to_pandas().drop_duplicates("cd_sipra")
    d = d.merge(per[["cd_sipra", "forma_obte"]], on="cd_sipra", how="left")
    num = lambda s: pd.to_numeric(s.astype(str).str.replace(",", "."), errors="coerce")
    d["log_razao_area"] = np.abs(np.log(num(d.area_calc_) / num(d.area_hecta).replace(0, np.nan)))
    d["log_razao_area"] = d.log_razao_area.replace([np.inf, -np.inf], np.nan)
    d["desapropriacao"] = (d.forma_obte == "Desapropriação").astype(float).where(d.forma_obte.notna())
    d["entrada_longa"] = (d.tempo_entrada > 2).astype(float)
    return d


def casos(d):
    sinal = d.forma_obte.isin(FORMAS) & (d.tempo_entrada > 30 / 365.25) & (d.tempo_entrada <= 25)
    venc = d.classe != "antes_do_prazo"
    lugar = ["ano_criacao", "log_tamanho"]
    ys1 = ["agua_meio", "energia_ponto", "acesso_ponto", "agua_na_f", "energia_na_f", "acesso_na_f"]
    c = []
    for y in ys1:
        c.append(("H1", "tempo_entrada", y, sinal, lugar, "uf", 10.0))
        c.append(("H1", "entrada_longa", y, sinal, lugar, "uf", 1.0))
        c.append(("H1b", "desapropriacao", y, d.forma_obte.notna(), lugar, "uf", 1.0))
    c.append(("H2", "divergencia_area", "registro_fora", venc, lugar, "uf", 1.0))
    c.append(("H2", "log_razao_area", "registro_fora", venc, lugar, "uf", None))
    c.append(("H4", "infra_na", "registro_fora", venc, ["ano_criacao"], "sr", 1.0))
    c.append(("H4", "n_itens_na", "registro_fora", venc, ["ano_criacao"], "sr", 1.0))
    return c


def ols(y, X, cov, grupos=None):
    m = sm.OLS(y, sm.add_constant(X, has_constant="add"))
    r = m.fit(cov_type=cov, cov_kwds={"groups": grupos} if cov == "cluster" else None)
    return r


def design(s, t, adj, fe, efeito_fixo):
    if efeito_fixo:
        X = pd.concat([s[[t]], s[[a for a in adj if a != "ano_criacao"]],
                       pd.get_dummies(s.ano_criacao.astype(int), prefix="ano", drop_first=True),
                       pd.get_dummies(s[fe], prefix=fe, drop_first=True)], axis=1)
    elif fe == "sr":
        X = pd.concat([s[[t] + adj], pd.get_dummies(s.sr, prefix="sr", drop_first=True)], axis=1)
    else:
        X = pd.concat([s[[t] + adj], pd.get_dummies(s.regiao, prefix="reg", drop_first=True)], axis=1)
    return X.astype(float)


def rv(tstat, dof, alpha=None):
    f = abs(tstat) / np.sqrt(dof)
    if alpha is not None:
        f = f - stats.t.ppf(1 - alpha / 2, dof - 1) / np.sqrt(dof - 1)
        if f <= 0:
            return 0.0
    return float(0.5 * (np.sqrt(f ** 4 + 4 * f ** 2) - f ** 2))


def r2_parcial(r, nome):
    tv = r.tvalues[nome]
    return float(tv ** 2 / (tv ** 2 + r.df_resid))


def estima_caso(d, hip, t, y, mask, adj, fe, escala):
    cols = [t, y, "ano_criacao", "log_tamanho", "regiao", "uf", "sr"]
    s = d[mask.fillna(False).values][cols].dropna().reset_index(drop=True)
    s = s[s.groupby(fe)[fe].transform("size") >= 2]
    s = s.reset_index(drop=True)
    binario = set(np.unique(s[t])) <= {0.0, 1.0}
    esc = escala if escala is not None else float(s[t].std())
    media = float(s[y].mean())
    out = {"hipotese": hip, "tratamento": t, "resultado": y, "n": len(s), "media_resultado": round(media, 6),
           "escala_tratamento": round(esc, 6), "binario": bool(binario)}
    yv = s[y].to_numpy(float)
    X = design(s, t, adj, fe, False)
    Xfe = design(s, t, adj, fe, True)
    r1 = ols(yv, X, "HC1")
    r2 = ols(yv, X, "cluster", s[fe].to_numpy())
    r3 = ols(yv, Xfe, "cluster", s[fe].to_numpy())
    r3c = ols(yv, Xfe, "nonrobust")
    for nome, r in (("f1_hc1", r1), ("f2_cluster", r2), ("f3_ef_ano_" + fe, r3)):
        b, se = float(r.params[t]), float(r.bse[t])
        lo, hi = b - 1.96 * se, b + 1.96 * se
        out[nome] = {"efeito": b, "ic95": [lo, hi], "p": float(r.pvalues[t]), "mde": 2.8 * se,
                     "nulo_preciso": bool(lo > -0.2 * abs(media) / esc and hi < 0.2 * abs(media) / esc)}
    t3 = float(r3c.tvalues[t])
    adj_names = [a for a in adj if a in Xfe.columns]
    ry = ols(yv, Xfe.drop(columns=[t]), "nonrobust")
    rt = ols(s[t].to_numpy(float), Xfe.drop(columns=[t]), "nonrobust")
    bench = max([max(r2_parcial(ry, a), r2_parcial(rt, a)) for a in adj_names] or [0.0])
    out["robustez"] = {"rv": rv(t3, r3c.df_resid), "rv_alfa_005": rv(t3, r3c.df_resid, 0.05), "referencia_covariavel_mais_forte": bench}
    W = pd.concat([s[adj], pd.get_dummies(s.regiao if fe == "uf" else s.sr, drop_first=True)], axis=1).astype(float)
    my = RandomForestRegressor(n_estimators=300, min_samples_leaf=10, n_jobs=-1, random_state=SEMENTE)
    mt = (RandomForestClassifier if binario else RandomForestRegressor)(n_estimators=300, min_samples_leaf=10, n_jobs=-1, random_state=SEMENTE)
    ld = LinearDML(model_y=my, model_t=mt, discrete_treatment=binario, cv=5, random_state=SEMENTE)
    ld.fit(yv, s[t].to_numpy(float), X=None, W=W)
    lo, hi = ld.ate_interval(alpha=0.05)
    out["f4_lineardml"] = {"efeito": float(ld.ate()), "ic95": [float(lo), float(hi)]}
    Xcf = pd.concat([s[adj], pd.get_dummies(s.regiao, prefix="reg", drop_first=True)], axis=1).astype(float)
    my2 = RandomForestRegressor(n_estimators=300, min_samples_leaf=10, n_jobs=-1, random_state=SEMENTE)
    mt2 = (RandomForestClassifier if binario else RandomForestRegressor)(n_estimators=300, min_samples_leaf=10, n_jobs=-1, random_state=SEMENTE)
    cf = CausalForestDML(model_y=my2, model_t=mt2, discrete_treatment=binario, cv=5, n_estimators=2000, min_samples_leaf=20,
                         honest=True, random_state=SEMENTE, n_jobs=-1)
    cf.fit(yv, s[t].to_numpy(float), X=Xcf, W=None)
    lo, hi = cf.ate_interval(X=Xcf, alpha=0.05)
    out["f5_floresta"] = {"efeito": float(cf.ate(X=Xcf)), "ic95": [float(lo), float(hi)], "por_regiao": {}}
    for rg in sorted(s.regiao.unique()):
        m = (s.regiao == rg).values
        if m.sum() >= 30:
            lo, hi = cf.ate_interval(X=Xcf[m], alpha=0.05)
            out["f5_floresta"]["por_regiao"][rg] = {"efeito": float(cf.ate(X=Xcf[m])), "ic95": [float(lo), float(hi)], "n": int(m.sum())}
    out["classe"] = classifica(out)
    return out


def exclui_zero(e):
    return e["ic95"][0] > 0 or e["ic95"][1] < 0


def classifica(o):
    formas = ["f1_hc1", "f2_cluster", "f3_ef_ano_uf" if "f3_ef_ano_uf" in o else "f3_ef_ano_sr", "f4_lineardml", "f5_floresta"]
    f3 = formas[2]
    sinais = {np.sign(o[f]["efeito"]) for f in formas}
    chave = [o["f2_cluster"], o[f3], o["f4_lineardml"]]
    rob = o["robustez"]
    if len(sinais) == 1 and all(exclui_zero(e) for e in chave) and rob["rv"] > rob["referencia_covariavel_mais_forte"]:
        return "apoiado"
    if not any(exclui_zero(e) for e in chave):
        return "nulo_preciso" if o["f2_cluster"]["nulo_preciso"] and o[f3]["nulo_preciso"] else "nulo_impreciso"
    div = [f for f in formas if np.sign(o[f]["efeito"]) != np.sign(o["f2_cluster"]["efeito"]) or not exclui_zero(o[f])]
    return "instavel: " + ", ".join(div)


def holm(res):
    ps = [(i, o["f3_ef_ano_" + ("sr" if o["hipotese"] == "H4" else "uf")]["p"]) for i, o in enumerate(res)]
    ps.sort(key=lambda x: x[1])
    k, rej, parou = len(ps), {}, False
    for j, (i, p) in enumerate(ps):
        ok = (not parou) and p <= 0.05 / (k - j)
        parou = parou or not ok
        rej[i] = ok
    return rej


def main(unidades, cadastro, perimetros, recorte, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    d = base(unidades, cadastro, perimetros, recorte)
    res = []
    for c in casos(d):
        o = estima_caso(d, *c)
        res.append(o)
        print(o["hipotese"], o["tratamento"], o["resultado"], o["n"], o["classe"], flush=True)
    rej = holm(res)
    for i, o in enumerate(res):
        o["holm_rejeita_f3"] = rej[i]
    rec = d[d.tempo_entrada.notna()].copy()
    recentes = []
    for c in casos(d):
        if c[0] != "H1":
            continue
        hip, t, y, mask, adj, fe, esc = c
        o = estima_caso(d, hip + "_desde_2008", t, y, mask & (d.ano_criacao >= 2008), adj, fe, esc)
        recentes.append(o)
        print(o["hipotese"], t, y, o["n"], o["classe"], flush=True)
    sem = pd.to_numeric(d.d_cidade_km, errors="coerce").isna()
    dist = {"sem_distancia": int(sem.sum()), "de": len(d),
            "por_regiao": {str(k): int(v) for k, v in d[sem].regiao.value_counts().items()},
            "por_forma": {str(k): int(v) for k, v in d[sem].forma_obte.fillna("sem forma").value_counts().head(8).items()},
            "por_decada": {str(int(k)): int(v) for k, v in (d[sem].ano_criacao // 10 * 10).value_counts().sort_index().items()},
                    "com_resultado_energia": int((sem & d.energia_ponto.notna()).sum()),
            "no_recorte": int(d.cd_sipra.isin(pd.read_csv(recorte, usecols=["cd_sipra"]).cd_sipra).sum()),
            "sem_distancia_no_recorte": int((sem & d.cd_sipra.isin(pd.read_csv(recorte, usecols=["cd_sipra"]).cd_sipra)).sum())}
    resumo = {"plano_sha256": PLANO, "estimativas": len(res), "rejeicoes_f3_5pct": sum(o[("f3_ef_ano_sr" if o["hipotese"] == "H4" else "f3_ef_ano_uf")]["p"] < 0.05 for o in res),
              "esperadas_ao_acaso": round(0.05 * len(res), 1), "holm_rejeicoes": sum(rej.values()),
              "classes": pd.Series([o["classe"].split(":")[0] for o in res]).value_counts().to_dict()}
    (out / "busca_completa.json").write_text(json.dumps({"resumo": resumo, "estimativas": res, "desde_2008": recentes, "distancia": dist},
                                                        ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:6])
