"""Article 3, protocol 2.1, section 7: each conclusion with the share of sensitivity combinations in which it holds,
by the sensitivity map of protocol 2.1 (section 12), fixed before computing, plus the electricity triage by
distributor of the BDGD version row of the same map.

C1 water thesis: the decided share of water before the deadline is below that of each class past the deadline.
C2 contrary result: electricity and access decided in more than half of the projects of each legal class.
C3 H3: the 95% interval of the gain of the legal class beyond purity contains zero or lies below it (models refitted
   in the exploratory part with the registered specification and evaluated in the confirmatory part).
C4 H4: at least one 98.33% interval of the partial correlations excludes zero, pure-sector threshold 0.80, 0.90, 0.95.
Each conclusion is reported one dimension at a time and over the full factorial of its mapped dimensions.

Usage: python3 sensibilidades.py TABELA_K.parquet PECAS.parquet SETOR_MALHA.parquet CENSO_DIR DIVISAO.csv SIPRA.csv
       RECORTE.csv BDGD_DIR CADUNICO_ILUM_AGUA.parquet OUT_DIR
"""
import itertools
import json
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

BASE = Path(__file__).resolve().parents[1]
for sub in ("medidas", "portao7", "portao6", "ablacoes"):
    sys.path.insert(0, str(BASE / sub))
import agua as ag
import nucleo21 as nu
from ablacoes_reais import faixas
from margem_energia import cadunico as cadunico_energia
from portao6 import logloss, nos, spline

REF = pd.Timestamp(2026, 11, 3)
REF_CENSO = pd.Timestamp(2022, 8, 1)
B, SEMENTE, MIN = 1000, 20261126, 30
CORTES = (0.3, 0.5, 0.7, "existencia")
KS = (np.inf, 0.72, 1.0, 1.48, 2.58)
CLASSES = ("antes_do_prazo", "vencido_ate_2017", "vencido_depois_2017")
POCO = ["V00113", "V00114"]


def estados(lo, hi, corte, margem=0.0):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    if corte == "existencia":
        return np.where(lo >= 1 - 1e-12, 2, np.where(hi + margem < 1, 0, 1))
    return nu.estados(lo, hi, corte=corte, margem=margem)


def classe_legal(data_criacao, anos, ref):
    v = pd.to_datetime(data_criacao, dayfirst=True) + pd.DateOffset(years=15 + anos)
    return np.where(v <= pd.Timestamp(2017, 6, 1), "vencido_ate_2017", np.where(v <= ref, "vencido_depois_2017", "antes_do_prazo"))


def intervalos_agua(pc, d_s, d1, d2, n, pos):
    """Water intervals for each purity rule (vacancy bound k, or proportional) and each reading of shallow wells."""
    out = {}
    for poco, (sub_lo, sub_hi) in {"adequado": (ag.CARENCIA, ag.CARENCIA + [ag.CHUVA]),
                                   "carencia": (ag.CARENCIA + POCO, ag.CARENCIA + POCO + [ag.CHUVA])}.items():
        fx = faixas(d1, d2, sub_lo, sub_hi)
        for k in KS:
            out[(poco, f"k{k}")] = ag.intervalo_agua_k(pc, d_s, fx, n, pos, k)
        p = pc.merge(d_s, on="setor", how="left").merge(fx, left_on=pc.setor.str[:15], right_on="setor15", how="left")
        p["p_lo"], p["p_hi"] = p.p_lo.fillna(0.0), p.p_hi.fillna(1.0)
        p["d_s"] = np.maximum(p.d_s.fillna(p.dom), p.groupby("setor").dom.transform("sum"))
        f = np.clip(p.dom / p.d_s, 0, 1).to_numpy()
        proj = pos[p.cd_sipra].to_numpy()
        lo, _ = nu.intervalo_projeto(proj, p.p_lo.to_numpy(), p.dom.to_numpy(float), f, f, n)
        _, hi = nu.intervalo_projeto(proj, p.p_hi.to_numpy(), p.dom.to_numpy(float), f, f, n)
        out[(poco, "proporcional")] = (lo, hi)
        w = p.dom.to_numpy(float)
        out["pureza_proporcional"] = np.bincount(proj, w * f, n) / np.bincount(proj, w, n)
    return out


def municipio(pc):
    m = pc.assign(cd_mun=pc.setor.str[:7]).groupby(["cd_sipra", "cd_mun"]).dom.sum().reset_index()
    return m.sort_values(["cd_sipra", "dom"], ascending=[True, False]).drop_duplicates("cd_sipra").set_index("cd_sipra").cd_mun


def triagem(t, bdgd, cad):
    con = duckdb.connect()
    d = con.execute(f"""SELECT CAST(MUN AS VARCHAR) AS mun, DIST AS dist, count(*) AS n FROM read_parquet('{bdgd}/UCBT_tab_parte*.parquet')
                        GROUP BY 1, 2""").df()
    d["mun"] = d.mun.str.replace(r"\.0$", "", regex=True).str.zfill(7)
    dist_mun = d.sort_values(["mun", "n"], ascending=[True, False]).drop_duplicates("mun").set_index("mun").dist
    c = cad.assign(ref=(cad.sem_energia + cad.sem_medidor) / cad.fam.where(cad.fam > 0))
    g = t.assign(S=np.maximum(0, t.dom - t.u_100)).groupby("cd_mun").agg(D=("dom", "sum"), S=("S", "sum")).reset_index()
    g = g.merge(c[["cd_mun", "fam", "ref"]], on="cd_mun", how="left")
    g["dist"] = g.cd_mun.map(dist_mun)
    ok = g[(g.D >= MIN) & (g.fam >= MIN)].copy()
    ok["dif"] = ok.S / ok.D - ok.ref
    por = ok.groupby("dist").apply(lambda x: pd.Series({"municipios": len(x), "dif_media": float(np.average(x.dif, weights=x.D))}), include_groups=False)
    marcadas = sorted(por[(por.municipios >= 5) & (por.dif_media > 0.20)].index)
    return por.reset_index(), marcadas, t.cd_mun.map(dist_mun)


def h3(t, estado, classe, pureza, comp, rng):
    e, c = t.parte.to_numpy() == "exploratoria", t.parte.to_numpy() == "confirmatoria"
    y = (estado == 1).astype(float)
    pos = pureza[e][pureza[e] > 0]
    kp = [0.0] + [float(v) for v in np.quantile(pos, [0.25, 0.5, 0.75])] + [float(pureza[e].max())]
    X = spline(pureza, kp)
    cl = pd.get_dummies(pd.Series(classe)).reindex(columns=list(CLASSES), fill_value=0).iloc[:, 1:].to_numpy(float)
    mA = LogisticRegression(C=1e6, max_iter=5000).fit(X[e], y[e])
    mB = LogisticRegression(C=1e6, max_iter=5000).fit(np.column_stack([X, cl])[e], y[e])
    qA, qB = mA.predict_proba(X[c])[:, 1], mB.predict_proba(np.column_stack([X, cl])[c])[:, 1]
    yc = y[c]
    g = lambda i: logloss(yc[i], qA[i]) - logloss(yc[i], qB[i])
    u, inv = np.unique(comp[c], return_inverse=True)
    membros = [np.flatnonzero(inv == k) for k in range(len(u))]
    est = [g(np.concatenate([membros[k] for k in rng.integers(0, len(u), len(u))])) for _ in range(B)]
    lo, hi = float(np.quantile(est, 0.025)), float(np.quantile(est, 0.975))
    return {"ganho": g(np.arange(len(yc))), "ic95": [lo, hi], "mantem": bool(lo <= 0)}


def resumo(df, dims, col):
    um = {}
    for d in dims:
        outros = [x for x in dims if x != d]
        base = df.copy()
        for x in outros:
            base = base[base[x] == df[x].iloc[0]]
        um[d] = {str(v): bool(g[col].all()) for v, g in base.groupby(d)}
    return {"fatorial_combinacoes": len(df), "fatorial_fracao_mantem": round(float(df[col].mean()), 4), "uma_de_cada_vez": um}


def main(tabela, pecas, setor_malha, censo, divisao, sipra, recorte, bdgd, cad, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEMENTE)
    u = pd.read_csv(divisao)
    pos = pd.Series(np.arange(len(u)), index=u.cd_sipra)
    t = pd.read_parquet(tabela).set_index("cd_sipra").loc[u.cd_sipra].reset_index()
    t = t.merge(u[["cd_sipra", "parte", "componente"]], on="cd_sipra")
    t = t.merge(pd.read_csv(sipra, usecols=["cd_sipra", "data_criacao"]), on="cd_sipra")
    r = pd.read_csv(recorte, usecols=["cd_sipra", "dom", "dom_urb_alta", "dom_urb_baixa", "dom_nucleo_urb"]).rename(columns={"dom": "dom_r"})
    t = t.merge(r, on="cd_sipra", how="left")
    t["urbano"] = ((t.dom_urb_alta + t.dom_urb_baixa + t.dom_nucleo_urb) / t.dom_r > 0.5).fillna(False).to_numpy()
    pc = pd.read_parquet(pecas)
    pc = pc[pc.cd_sipra.isin(pos.index) & (pc.dom > 0)]
    t["cd_mun"] = t.cd_sipra.map(municipio(pc))
    d_s = pd.read_parquet(setor_malha, columns=["setor", "dom"]).rename(columns={"dom": "d_s"})
    c = Path(censo)
    tocados = set(pc.setor.str[:15])
    d1 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio1_BR.parquet", columns=["CD_setor", "V00001"])
    d2 = pd.read_parquet(c / "Agregados_por_setores_caracteristicas_domicilio2_BR_20250417.parquet", columns=["setor"] + ag.AGUA)
    d1, d2 = d1[d1.CD_setor.str[:15].isin(tocados)], d2[d2.setor.str[:15].isin(tocados)]
    iv = intervalos_agua(pc, d_s, d1, d2, len(u), pos)
    assert np.allclose(iv[("adequado", "k1.48")][0], t["agua_lo_k1.48"], equal_nan=True)

    # electricity triage by distributor
    por_dist, marcadas, dist = triagem(t, bdgd, cadunico_energia(cad))
    t["dist_marcada"] = dist.isin(marcadas).to_numpy()
    por_dist.to_csv(out / "triagem_distribuidoras.csv", index=False)
    res = {"triagem": {"distribuidoras_avaliadas": len(por_dist), "marcadas": marcadas,
                       "projetos_em_municipio_de_marcada": int(t.dist_marcada.sum())}}

    classes = {(a, ref): classe_legal(t.data_criacao, a, ref) for a in (0, 1, 2) for ref in (REF, REF_CENSO)}
    filtros = {(urb, tam): (~t.urbano.to_numpy() if urb == "sem_urbanos" else np.ones(len(t), bool)) & (t.dom.to_numpy() >= tam)
               for urb in ("todos", "sem_urbanos") for tam in (10, 30)}

    # C1
    linhas = []
    for (urb, tam), m in filtros.items():
        for (a, ref), cl in classes.items():
            for corte in CORTES:
                for (poco, pur), (lo, hi) in ((k, v) for k, v in iv.items() if k != "pureza_proporcional"):
                    e = estados(lo, hi, corte)
                    fr = {k: float(np.mean(e[m & (cl == k)] != 1)) if (m & (cl == k)).any() else np.nan for k in CLASSES}
                    linhas.append({"universo": urb, "tamanho": tam, "idade": a, "data_classe": ref.date().isoformat(), "corte": str(corte),
                                   "poco": poco, "pureza": pur, **{f"dec_{k}": fr[k] for k in CLASSES},
                                   "mantem": bool(fr["antes_do_prazo"] < fr["vencido_ate_2017"] and fr["antes_do_prazo"] < fr["vencido_depois_2017"])})
    c1 = pd.DataFrame(linhas)
    c1.to_csv(out / "c1_agua.csv", index=False)
    res["C1"] = resumo(c1, ["universo", "tamanho", "idade", "data_classe", "corte", "poco", "pureza"], "mantem")

    # C2
    energia = {"todas": ("energia_lo", "energia_hi"), "v2025": ("energia_lo_v2025", "energia_hi_v2025")}
    acesso = {("pavimentada", "permanente"): ("acesso_lo", "acesso_hi", "lacuna_mapa"),
              ("implantada", "permanente"): ("acesso_lo_com_implantada", "acesso_hi_com_implantada", "lacuna_mapa_com_implantada"),
              ("pavimentada", "nao_permanente"): ("acesso_lo_sem_tertiary_sem_superficie", "acesso_hi_sem_tertiary_sem_superficie", "lacuna_mapa_sem_tertiary_sem_superficie")}
    le, la = [], []
    for (urb, tam), m in filtros.items():
        for (a, ref), cl in classes.items():
            for corte in CORTES:
                for ver, (lo, hi) in energia.items():
                    for marg in (0.10, 0.204, 0.570):
                        for tri in (False, True):
                            e = estados(t[lo], t[hi], corte, marg)
                            if tri:
                                e = np.where((e == 2) & t.dist_marcada.to_numpy(), 1, e)
                            fr = {k: float(np.mean(e[m & (cl == k)] != 1)) for k in CLASSES}
                            le.append({"universo": urb, "tamanho": tam, "idade": a, "data_classe": ref.date().isoformat(), "corte": str(corte),
                                       "bdgd": ver, "margem": marg, "triagem": tri, **{f"dec_{k}": fr[k] for k in CLASSES},
                                       "nao_atendidos_antes": int(((e == 2) & m & (cl == "antes_do_prazo")).sum()),
                                       "mantem": bool(min(fr.values()) > 0.5)})
                for (snv, osm), (lo, hi, lac) in acesso.items():
                    for lacuna in ("como_esta", "nao_determinado"):
                        e = estados(t[lo], t[hi], corte, 0.10)
                        if lacuna == "nao_determinado":
                            e = np.where((e == 2) & t[lac].fillna(False).astype(bool).to_numpy(), 1, e)
                        fr = {k: float(np.mean(e[m & (cl == k)] != 1)) for k in CLASSES}
                        la.append({"universo": urb, "tamanho": tam, "idade": a, "data_classe": ref.date().isoformat(), "corte": str(corte),
                                   "snv": snv, "osm": osm, "lacuna": lacuna, **{f"dec_{k}": fr[k] for k in CLASSES},
                                   "nao_atendidos_antes": int(((e == 2) & m & (cl == "antes_do_prazo")).sum()),
                                   "mantem": bool(min(fr.values()) > 0.5)})
    c2e, c2a = pd.DataFrame(le), pd.DataFrame(la)
    c2e.to_csv(out / "c2_energia.csv", index=False)
    c2a.to_csv(out / "c2_acesso.csv", index=False)
    comuns = ["universo", "tamanho", "idade", "data_classe", "corte"]
    res["C2_energia"] = resumo(c2e, comuns + ["bdgd", "margem", "triagem"], "mantem")
    res["C2_acesso"] = resumo(c2a, comuns + ["snv", "osm", "lacuna"], "mantem")
    res["C2_acesso"]["nota"] = "SNV com a implantada junto com OpenStreetMap nao permanente nao foi calculado na medida; o fatorial cobre 3 das 4 celulas"

    # C3
    l3 = []
    comp = t.componente.to_numpy()
    for (a, ref), cl in classes.items():
        for pur in ("vacancia", "proporcional"):
            lo, hi = iv[("adequado", "kinf" if pur == "vacancia" else "proporcional")]
            for corte in (0.3, 0.5, 0.7):
                pureza = t.pureza_min_media.to_numpy() if pur == "vacancia" else np.nan_to_num(iv["pureza_proporcional"])
                r3 = h3(t, estados(lo, hi, corte), cl, pureza, comp, rng)
                l3.append({"idade": a, "data_classe": ref.date().isoformat(), "pureza": pur, "corte": corte, **r3})
    c3 = pd.DataFrame(l3)
    c3.drop(columns=["ic95"]).assign(ic_inf=[x[0] for x in c3.ic95], ic_sup=[x[1] for x in c3.ic95]).to_csv(out / "c3_h3.csv", index=False)
    res["C3"] = resumo(c3, ["idade", "data_classe", "pureza", "corte"], "mantem")

    # C4: H4 with the pure-sector threshold at 0.80, 0.90 and 0.95, confirmatory part
    q = pc.merge(d_s, on="setor", how="left")
    o = d1.assign(o_s=pd.to_numeric(d1.V00001, errors="coerce"))[["CD_setor", "o_s"]]
    q = q.merge(o, left_on=q.setor.str[:15], right_on="CD_setor", how="left")
    q["d_s"] = np.maximum(q.d_s.fillna(q.dom), q.groupby("setor").dom.transform("sum"))
    fmin, _ = nu.pureza_vacancia(q.dom, q.d_s, q.o_s)
    rec = pd.read_csv(recorte, usecols=["cd_sipra", "d_cidade_km"])
    cf = t.merge(u[["cd_sipra", "sr_componente"]], on="cd_sipra").merge(rec, on="cd_sipra", how="left")
    l4 = []
    for limiar in (0.80, 0.90, 0.95):
        g = q.assign(puro_dom=q.dom * (fmin >= limiar)).groupby("cd_sipra")[["puro_dom", "dom"]].sum()
        p = cf[(cf.parte == "confirmatoria") & cf.cd_sipra.map(g.puro_dom / g.dom >= limiar).fillna(False).astype(bool)].reset_index(drop=True)
        M = np.column_stack([(p.agua_lo + p.agua_hi) / 2, p.energia, p.acesso])
        Z = np.column_stack([p.d_cidade_km.fillna(p.d_cidade_km.median()), pd.get_dummies(p.sr_componente, drop_first=True).to_numpy(float)])
        r4 = nu.correlacoes_parciais(M, Z)
        lo4, hi4 = nu.bootstrap_componentes(M, Z, p.componente.to_numpy(), 2000, rng, nivel=1 - 0.05 / 3)
        l4.append({"limiar": limiar, "projetos": len(p), "correlacoes": np.round(r4, 4).tolist(), "ic_inf": np.round(lo4, 4).tolist(),
                   "ic_sup": np.round(hi4, 4).tolist(), "mantem": bool(np.any((lo4 > 0) | (hi4 < 0)))})
    res["C4"] = {"por_limiar": l4, "fracao_mantem": float(np.mean([x["mantem"] for x in l4]))}
    Path(out / "sensibilidades.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:11])
