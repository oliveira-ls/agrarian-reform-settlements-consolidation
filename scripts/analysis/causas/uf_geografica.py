#!/usr/bin/env python3
"""True state of the federation of each settlement project, from its geometry.

The SIPRA register and the INCRA perimeter layer put the first two characters of the project code in the field called
UF. For five regional superintendencies this is not a state: MB (Sul do Pará), SM (Santarém), AT (Altamira), MF (Médio
São Francisco) and DF (Distrito Federal e Entorno, which covers municipalities of Goiás and Minas Gerais). Here the state
is taken from the IBGE 2024 municipality that contains a point inside each perimeter (representative point, so it falls
inside the polygon even when the polygon is not convex). The state is the first two digits of the municipality code.

Writes cd_sipra, uf_codigo (the register field), uf, regiao and cd_mun for every project with a perimeter.
Usage: python uf_geografica.py PERIMETROS.parquet BR_MUNICIPIOS_2024.parquet OUT.csv
"""
import sys

import geopandas as gpd
import pandas as pd

UF_IBGE = {"11": "RO", "12": "AC", "13": "AM", "14": "RR", "15": "PA", "16": "AP", "17": "TO", "21": "MA", "22": "PI", "23": "CE",
           "24": "RN", "25": "PB", "26": "PE", "27": "AL", "28": "SE", "29": "BA", "31": "MG", "32": "ES", "33": "RJ", "35": "SP",
           "41": "PR", "42": "SC", "43": "RS", "50": "MS", "51": "MT", "52": "GO", "53": "DF"}
REGIAO = {"1": "N", "2": "NE", "3": "SE", "4": "S", "5": "CO"}


def main(perimetros, municipios, out):
    p = gpd.read_parquet(perimetros, columns=["cd_sipra", "uf", "geometry"]).drop_duplicates("cd_sipra")
    m = gpd.read_parquet(municipios)
    col = next(c for c in m.columns if c.upper().startswith("CD_MUN"))
    m = m[[col, "geometry"]].rename(columns={col: "cd_mun"}).to_crs(p.crs)
    pts = p.copy()
    pts["geometry"] = p.geometry.make_valid().representative_point()
    j = gpd.sjoin(pts, m, how="left", predicate="within").drop_duplicates("cd_sipra")
    faltam = j.cd_mun.isna()
    if faltam.any():
        near = gpd.sjoin_nearest(pts[pts.cd_sipra.isin(j[faltam].cd_sipra)], m, how="left").drop_duplicates("cd_sipra")
        j.loc[faltam, "cd_mun"] = j.loc[faltam, "cd_sipra"].map(near.set_index("cd_sipra").cd_mun)
    j["cd_mun"] = j.cd_mun.astype(str).str[:7]
    o = pd.DataFrame({"cd_sipra": j.cd_sipra, "uf_codigo": j.uf_left if "uf_left" in j else j.uf, "cd_mun": j.cd_mun,
                      "uf": j.cd_mun.str[:2].map(UF_IBGE), "regiao": j.cd_mun.str[:1].map(REGIAO)})
    o.to_csv(out, index=False)
    print(len(o), "projetos,", int(faltam.sum()), "pelo municipio mais proximo,", int(o.uf.isna().sum()), "sem UF")
    print(pd.crosstab(o.uf_codigo, o.uf).loc[lambda t: t.index.isin(["MB", "SM", "AT", "MF", "DF"])].T.loc[lambda t: t.sum(axis=1) > 0])


if __name__ == "__main__":
    main(*sys.argv[1:4])
