#!/usr/bin/env python3
"""Fidelity test of the GeoOne/incra-brasil mirror against the official INCRA settlement file.

The mirror 'assentamentos' layer (FlatGeobuf tiles) and the official Assentamento_Brasil file (lossless Parquet
copy of the INCRA download) are compared as multisets of rows: the 14 attributes as text, and the geometry as
normalized 2D MultiPolygon WKB. For every project code whose rows differ, the differing columns and the Hausdorff
distance between the geometries are reported. Output carries only project codes, counts and distances.

Usage: python fidelidade_espelho_sigef.py MIRROR_LAYER_DIR OFFICIAL.parquet OUT.json
"""
import collections
import json
import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import pyogrio
import shapely
from shapely.geometry import MultiPolygon, Polygon


def multi(g):
    if g is None or g.is_empty:
        return None
    g = MultiPolygon([g]) if isinstance(g, Polygon) else g
    return shapely.normalize(shapely.force_2d(g)).wkb_hex


def texto(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def chave(df, cols):
    return df[cols].apply(lambda r: "|".join(texto(v) for v in r), axis=1) + "|" + df.geometry.map(multi)


def main(espelho, oficial, saida):
    m = gpd.GeoDataFrame(pd.concat([pyogrio.read_dataframe(p) for p in sorted(Path(espelho).rglob("*.fgb"))],
                                   ignore_index=True), crs="EPSG:4674")
    o_all = gpd.read_parquet(oficial)
    o = o_all[o_all.geometry.notna() & ~o_all.geometry.is_empty]
    cols = [c for c in m.columns if c != "geometry"]
    assert cols == [c for c in o.columns if c != "geometry"]
    km, ko = chave(m, cols), chave(o, cols)
    cm, co = collections.Counter(km), collections.Counter(ko)
    dm, do = m[~km.isin(set(ko))], o[~ko.isin(set(km))]
    projetos = []
    for cod in sorted(set(dm.cd_sipra) | set(do.cd_sipra)):
        a, b = dm[dm.cd_sipra == cod], do[do.cd_sipra == cod]
        if len(a) and len(b):
            ra, rb = a.iloc[0], b.iloc[0]
            projetos.append({"cd_sipra": cod, "tipo": "difere",
                             "colunas": [c for c in cols if texto(ra[c]) != texto(rb[c])],
                             "geometria_difere": multi(ra.geometry) != multi(rb.geometry),
                             "hausdorff_graus": float(ra.geometry.hausdorff_distance(rb.geometry))})
        else:
            projetos.append({"cd_sipra": cod, "tipo": "so_espelho" if len(a) else "so_oficial"})
    datas = {n: str(pd.to_datetime(d.data_de_cr, dayfirst=True, errors="coerce").max().date()) for n, d in [("espelho", m), ("oficial", o)]}
    res = {"linhas_espelho": len(m), "linhas_oficial": len(o_all), "oficial_sem_geometria": len(o_all) - len(o),
           "identicas_atributos_e_geometria": sum((cm & co).values()), "so_espelho": sum((cm - co).values()),
           "so_oficial": sum((co - cm).values()), "projetos_divergentes": projetos, "data_criacao_maxima": datas}
    Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "projetos_divergentes"}, ensure_ascii=False))
    for p in projetos:
        print(p)


if __name__ == "__main__":
    main(*sys.argv[1:4])
