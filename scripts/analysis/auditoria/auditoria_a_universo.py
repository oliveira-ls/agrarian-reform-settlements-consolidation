"""Data audit of Article 3, part A: universe of analysis (INCRA perimeters and SIPRA project list).

Measures coverage, completeness and consistency only. No deprivation score or ranking is computed here,
so that the protocol thresholds are fixed before any outcome is seen.

Usage: python3 auditoria_a_universo.py DADOS_BRUTOS OUT_DIR
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

AREA_CRS = "ESRI:102033"  # South America Albers Equal Area
CODIGO = re.compile(r"^[A-Z]{2}\d{7}$")


def numero_br(s):
    s = str(s).strip()
    return float(s.replace(".", "").replace(",", ".")) if s else np.nan


def ler_sipra(path):
    """Project rows of the SIPRA report 0227, with the regional office taken from the section headers."""
    linhas, sr = [], None
    for r in pq.read_table(path).to_pylist():
        t = r["texto"] or ""
        if t.startswith("Superintendência Regional:"):
            sr = t.split(";")[0].replace("Superintendência Regional:", "").strip()
            continue
        c = [x.strip() for x in t.split(";")]
        if c and CODIGO.match(c[0]):
            linhas.append({"cd_sipra": c[0], "nome": c[1], "municipio": c[2], "area_ha": numero_br(c[3]),
                           "col5": int(c[4] or 0), "col6": int(c[5] or 0), "fase": int(c[6] or -1),
                           "tipo_ato": c[7], "data_criacao": c[9], "forma_obtencao": c[10], "sr": sr})
    return pd.DataFrame(linhas)


def perfil(df, coluna, cobertos):
    """Share of projects with perimeter within each category of `coluna`."""
    t = df.groupby(coluna).agg(projetos=("cd_sipra", "size"), com_perimetro=("cd_sipra", lambda s: s.isin(cobertos).sum()))
    t["cobertura"] = (t.com_perimetro / t.projetos).round(4)
    return t.sort_values("projetos", ascending=False)


def main(brutos, saida):
    brutos, saida = Path(brutos), Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    sip = ler_sipra(brutos / "incra_sipra" / "incra_relacao_projetos_assentamento_2026-03-06.parquet")
    g = gpd.read_parquet(brutos / "incra_perimetros" / "Assentamento_Brasil.parquet")
    out = {"sipra_projetos": len(sip), "sipra_codigos_unicos": int(sip.cd_sipra.nunique()),
           "perimetros_poligonos": len(g), "perimetros_codigos_unicos": int(g.cd_sipra.nunique())}

    # which SIPRA column is the capacity: the one that matches the perimeter layer field `capacidade`
    m = g.drop_duplicates("cd_sipra").merge(sip, on="cd_sipra")
    out["coluna_capacidade"] = {"col5_igual_capacidade": float((m.col5 == m.capacidade).mean()),
                                "col6_igual_capacidade": float((m.col6 == m.capacidade).mean()),
                                "col5_igual_num_famili": float((m.col5 == m.num_famili).mean()),
                                "col6_igual_num_famili": float((m.col6 == m.num_famili).mean())}
    cap_col = "col5" if out["coluna_capacidade"]["col5_igual_capacidade"] > out["coluna_capacidade"]["col6_igual_capacidade"] else "col6"
    fam_col = "col6" if cap_col == "col5" else "col5"
    sip = sip.rename(columns={cap_col: "capacidade", fam_col: "familias"})
    # the header of the report names column 5 the capacity and column 6 the settled families, whereas the layer field
    # `capacidade` matches column 6; the tables of this audit keep the names given by the layer, and the totals and the
    # coverage below are named by the report header, which is how the article reads them
    rotulo = {cap_col: "capacidade", fam_col: "familias"}
    out["colunas_do_relatorio"] = {
        "coluna5": f"capacidade no cabecalho do relatorio, chamada {rotulo['col5']} nas tabelas desta auditoria",
        "coluna6": f"familias assentadas no cabecalho do relatorio, chamada {rotulo['col6']} nas tabelas desta auditoria"}
    col5 = sip.capacidade if cap_col == "col5" else sip.familias
    col6 = sip.familias if cap_col == "col5" else sip.capacidade
    out["sipra_totais"] = {"coluna5_capacidade_do_relatorio": int(col5.sum()),
                           "coluna6_familias_do_relatorio": int(col6.sum()),
                           "area_ha": round(float(sip.area_ha.sum()), 1)}
    out["sipra_familias_acima_capacidade"] = int((sip.familias > sip.capacidade).sum())
    out["sipra_capacidade_zero"] = int((sip.capacidade == 0).sum())

    # geometry quality
    g["valida"] = g.geometry.is_valid
    g["vazia"] = g.geometry.is_empty | g.geometry.isna()
    ga = g.to_crs(AREA_CRS)
    g["area_geom_ha"] = ga.geometry.area / 1e4
    por_codigo = g.groupby("cd_sipra").size()
    out["geometria"] = {"invalidas": int((~g.valida).sum()), "vazias": int(g.vazia.sum()),
                        "codigos_com_mais_de_um_poligono": int((por_codigo > 1).sum()),
                        "poligonos_nesses_codigos": int(por_codigo[por_codigo > 1].sum()),
                        "tipos": dict(Counter(g.geometry.geom_type))}
    # identical duplicates
    g["wkb"] = g.geometry.apply(lambda x: x.wkb if x is not None else b"")
    out["geometria"]["poligonos_identicos_repetidos"] = int(g.duplicated(["cd_sipra", "wkb"]).sum())

    # overlaps between different projects
    gv = ga.copy()
    gv["geometry"] = gv.geometry.make_valid()
    gv = gv.reset_index(drop=True)
    i, j = gv.sindex.query(gv.geometry, predicate="intersects")
    pares = [(a, b) for a, b in zip(i, j) if a < b and gv.cd_sipra[a] != gv.cd_sipra[b]]
    inter = np.array([gv.geometry[a].intersection(gv.geometry[b]).area / 1e4 for a, b in pares])
    menor = np.array([min(gv.geometry[a].area, gv.geometry[b].area) / 1e4 for a, b in pares])
    rel = inter / np.where(menor > 0, menor, np.nan)
    out["sobreposicao"] = {"pares_que_se_tocam": len(pares),
                           "pares_com_mais_de_1_ha": int((inter > 1).sum()),
                           "pares_com_mais_de_10pct_do_menor": int((rel > 0.10).sum()),
                           "pares_com_mais_de_50pct_do_menor": int((rel > 0.50).sum())}

    # area consistency, per project (sum of polygons) against the SIPRA area
    ag = g.groupby("cd_sipra").area_geom_ha.sum().rename("area_geom_ha")
    c = sip.set_index("cd_sipra").join(ag, how="inner")
    razao = (c.area_geom_ha / c.area_ha).replace([np.inf, -np.inf], np.nan).dropna()
    out["area_geom_sobre_sipra"] = {"n": int(razao.size), "mediana": round(float(razao.median()), 3),
                                    "p05": round(float(razao.quantile(0.05)), 3), "p95": round(float(razao.quantile(0.95)), 3),
                                    "fora_de_0_5_a_2": int(((razao < 0.5) | (razao > 2)).sum())}

    # coverage of the SIPRA list by the perimeters and the profile of who is left out
    cob = set(g.cd_sipra)
    out["cobertura"] = {"sipra_com_perimetro": int(sip.cd_sipra.isin(cob).sum()),
                        "perimetro_sem_sipra": sorted(cob - set(sip.cd_sipra))[:50],
                        "n_perimetro_sem_sipra": len(cob - set(sip.cd_sipra))}
    sip["uf"] = sip.cd_sipra.str[:2]
    sip["prefixo"] = sip.nome.str.split().str[0]
    sip["ano_criacao"] = pd.to_datetime(sip.data_criacao, format="%d/%m/%Y", errors="coerce").dt.year
    sip["faixa_ano"] = pd.cut(sip.ano_criacao, [0, 1994, 2002, 2010, 2018, 2030],
                              labels=["até 1994", "1995 a 2002", "2003 a 2010", "2011 a 2018", "2019 em diante"])
    sip["faixa_capacidade"] = pd.cut(sip.capacidade, [-1, 20, 50, 100, 300, 10**7],
                                     labels=["até 20", "21 a 50", "51 a 100", "101 a 300", "mais de 300"])
    tabelas = {}
    for col in ("uf", "fase", "prefixo", "forma_obtencao", "faixa_ano", "faixa_capacidade"):
        t = perfil(sip, col, cob)
        tabelas[col] = t
        t.to_csv(saida / f"a_cobertura_por_{col}.csv")
    cobertos = sip[sip.cd_sipra.isin(cob)]
    fora = sip[~sip.cd_sipra.isin(cob)]
    coberto = sip.cd_sipra.isin(cob)
    out["fora_vs_coberto"] = {
        "capacidade_do_relatorio_coberta": int(col5[coberto].sum()), "capacidade_do_relatorio_fora": int(col5[~coberto].sum()),
        "share_capacidade_do_relatorio_coberta": round(float(col5[coberto].sum() / col5.sum()), 4),
        "capacidade_mediana": {"coberto": float(cobertos.capacidade.median()), "fora": float(fora.capacidade.median())},
        "area_mediana_ha": {"coberto": float(cobertos.area_ha.median()), "fora": float(fora.area_ha.median())},
        "prefixos_fora_top": dict(Counter(fora.prefixo).most_common(8))}
    sip.drop(columns=["faixa_ano", "faixa_capacidade"]).to_csv(saida / "a_sipra_projetos.csv", index=False)
    json.dump(out, open(saida / "a_universo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    for col in ("uf", "fase", "prefixo", "faixa_ano", "faixa_capacidade"):
        print(f"\n{col}\n", tabelas[col].head(12).to_string())


if __name__ == "__main__":
    main(*sys.argv[1:3])
