"""Article 3: independent check of the access measure on a random sample of projects.

For each sampled project, the CNEFE private dwellings inside its cleaned perimeter are read again, and the distance
of each dwelling to every permanent road within 15 km of the perimeter is computed by brute force with shapely in the
project's UTM zone, without the functions of medidas.py. The shares farther than 4, 5 and 6 km are compared with the
saved table.

Usage: python3 confere_acesso.py MEDIDAS.parquet PERIMETROS.parquet CNEFE_DIR VIAS_DIR N OUT.json
"""
import json
import os
import sys
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import STRtree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from medidas import epsg_utm


def main(medidas, perimetros, cnefe, vias_dir, n, out):
    r = pd.read_parquet(medidas)
    amostra = r.sample(int(n), random_state=20261124)
    per = gpd.read_parquet(perimetros)
    per = per[per.cd_sipra.isin(amostra.cd_sipra)].reset_index(drop=True)
    tmp = Path(out).with_suffix(".per.parquet")
    per.to_parquet(tmp)
    c = duckdb.connect()
    c.execute(f"INSTALL spatial; LOAD spatial; SET threads={os.environ.get('DUCKDB_THREADS', 16)}")
    c.execute(f"CREATE TABLE per AS SELECT cd_sipra, geometry AS g FROM read_parquet('{tmp}')")
    partes = [c.execute(f"""SELECT per.cd_sipra, TRY_CAST(LONGITUDE AS DOUBLE) lon, TRY_CAST(LATITUDE AS DOUBLE) lat FROM read_parquet('{a}') d
                            JOIN per ON ST_Intersects(per.g, ST_Point(TRY_CAST(LONGITUDE AS DOUBLE), TRY_CAST(LATITUDE AS DOUBLE)))
                            WHERE COD_ESPECIE = '1'""").df() for a in sorted(Path(cnefe).glob("[0-9][0-9]_*.parquet"))]
    d = pd.concat(partes, ignore_index=True)
    snv = gpd.read_parquet(Path(vias_dir) / "snv_permanente.parquet")
    osm = gpd.read_parquet(Path(vias_dir) / "osm_permanente.parquet").to_crs(snv.crs)
    vias = pd.concat([snv[snv.principal].geometry, osm.geometry], ignore_index=True)
    vias = gpd.GeoSeries(vias, crs=snv.crs)
    linhas = []
    for p in per.itertuples():
        pt = p.geometry.representative_point()
        epsg = epsg_utm(pt.x, pt.y)
        g = gpd.GeoSeries([p.geometry], crs=per.crs).to_crs(epsg).iloc[0]
        dd = d[d.cd_sipra == p.cd_sipra]
        pts = gpd.GeoSeries(gpd.points_from_xy(dd.lon, dd.lat), crs=4674).to_crs(epsg)
        perto = vias.cx[p.geometry.bounds[0] - 0.2:p.geometry.bounds[2] + 0.2, p.geometry.bounds[1] - 0.2:p.geometry.bounds[3] + 0.2].to_crs(epsg)
        perto = perto[perto.distance(g) <= 15_000]
        if len(perto):
            arv = STRtree(perto.to_numpy())
            dist = np.array([perto.iloc[arv.nearest(q)].distance(q) for q in pts]) / 1000
        else:
            dist = np.full(len(pts), np.inf)
        s = r.set_index("cd_sipra").loc[p.cd_sipra]
        linhas.append({"cd_sipra": p.cd_sipra, "dom": len(pts), "dif_4": float(np.mean(dist > 4) - s.acesso_hi),
                       "dif_5": float(np.mean(dist > 5) - s.acesso), "dif_6": float(np.mean(dist > 6) - s.acesso_lo)})
    t = pd.DataFrame(linhas)
    res = {"projetos": len(t), "max_diferenca_absoluta": float(t[["dif_4", "dif_5", "dif_6"]].abs().max().max()),
           "projetos_com_diferenca": int((t[["dif_4", "dif_5", "dif_6"]].abs() > 1e-9).any(axis=1).sum())}
    Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    print(t[(t[["dif_4", "dif_5", "dif_6"]].abs() > 1e-9).any(axis=1)].to_string())


if __name__ == "__main__":
    main(*sys.argv[1:7])
