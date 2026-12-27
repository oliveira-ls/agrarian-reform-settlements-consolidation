"""Article 3, protocol 2.1, section 6: energy and access by project on the real data, with the functions of medidas.py.

Steps: cleaned perimeters of the universe (gate 5 rules P1 to P4), CNEFE private dwellings inside each perimeter
(rule P5: a dwelling in a common area counts for each project), consumer units of the BDGD whose connection point is
within 500 m of a perimeter (all records of those unit codes are read before rules E1 to E8 are applied), roads of
prepara_vias.py, and the counts and distances in the UTM zone of each project. Writes one row per project with the
main measures and the sensitivity columns (implanted SNV road, tertiary without surface out, BDGD only of 31/12/2025,
flagged units out).

Usage: python3 executa_medidas.py DADOS_BRUTOS DIVISAO.csv VIAS_DIR OUT.parquet TMP_DIR
"""
import os
import sys
from pathlib import Path

import duckdb
import geopandas as gpd
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import medidas as me

GRAU_500M = 0.006


def perimetros(brutos, universo):
    g = gpd.read_parquet(Path(brutos) / "incra_perimetros" / "Assentamento_Brasil.parquet")
    g = g[g.cd_sipra.isin(universo) & g.geometry.notna() & ~g.geometry.is_empty].copy()
    g = g.assign(wkb=g.geometry.apply(lambda x: x.wkb)).drop_duplicates(["cd_sipra", "wkb"])
    g["geometry"] = g.geometry.make_valid()
    u = g[["cd_sipra", "geometry"]].dissolve("cd_sipra").reset_index()
    c = u.geometry.representative_point()
    return u.assign(epsg=[me.epsg_utm(p.x, p.y) for p in c])


def conecta(tmp):
    c = duckdb.connect()
    for s in (f"SET threads={os.environ.get('DUCKDB_THREADS', 22)}", f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY', '30GB')}'", f"SET temp_directory='{tmp}'", "SET enable_progress_bar=false",
              "SET preserve_insertion_order=false", "INSTALL spatial", "LOAD spatial"):
        c.execute(s)
    return c


def domicilios(c, brutos, per_path):
    c.execute(f"CREATE OR REPLACE TABLE per AS SELECT cd_sipra, geometry AS g FROM read_parquet('{per_path}')")
    partes = []
    for arq in sorted((Path(brutos) / "ibge_cnefe2022").glob("[0-9][0-9]_*.parquet")):
        partes.append(c.execute(f"""SELECT per.cd_sipra, TRY_CAST(LONGITUDE AS DOUBLE) AS lon, TRY_CAST(LATITUDE AS DOUBLE) AS lat
            FROM read_parquet('{arq}') d JOIN per ON ST_Intersects(per.g, ST_Point(TRY_CAST(LONGITUDE AS DOUBLE), TRY_CAST(LATITUDE AS DOUBLE)))
            WHERE COD_ESPECIE = '1'""").df())
    d = pd.concat(partes, ignore_index=True)
    return gpd.GeoDataFrame(d[["cd_sipra"]], geometry=gpd.points_from_xy(d.lon, d.lat), crs="EPSG:4674")


def unidades(c, brutos):
    b = Path(brutos) / "aneel_bdgd"
    c.execute(f"""CREATE OR REPLACE TABLE caixa AS SELECT ST_Buffer(ST_Envelope(g), {GRAU_500M}) AS g FROM per""")
    c.execute(f"""CREATE OR REPLACE TABLE pn AS SELECT DISTINCT p.DIST, p.COD_ID, p.Shape FROM read_parquet('{b}/PONNOT.parquet') p
                  JOIN caixa ON ST_Intersects(caixa.g, p.Shape)""")
    cols = "OBJECTID, DIST, COD_ID, PN_CON, SIT_ATIV, CLAS_SUB, bdgd_arquivo"
    fontes = f"SELECT {cols} FROM read_parquet('{b}/UCBT_tab_parte*.parquet') UNION ALL SELECT {cols} FROM read_parquet('{b}/UCMT_tab.parquet')"
    c.execute(f"CREATE OR REPLACE TABLE ucall AS {fontes}")
    uc = c.execute("""SELECT u.* FROM ucall u JOIN (SELECT DISTINCT u2.DIST, u2.COD_ID FROM ucall u2 JOIN pn ON u2.DIST = pn.DIST AND u2.PN_CON = pn.COD_ID) k
                      ON u.DIST = k.DIST AND u.COD_ID = k.COD_ID""").df()
    pn = c.execute("SELECT DIST, COD_ID, ST_AsWKB(Shape) AS Shape FROM pn").df()
    pn = gpd.GeoDataFrame(pn[["DIST", "COD_ID"]], geometry=gpd.GeoSeries.from_wkb(pn.Shape.map(bytes)), crs="EPSG:4674")
    # rule E2a: the share of AT units is measured over the whole distributor, not only near the perimeters
    ignora = frozenset(r[0] for r in c.execute("SELECT DIST FROM ucall GROUP BY DIST HAVING avg((SIT_ATIV = 'AT')::INT) < 0.5").fetchall())
    return uc, pn, ignora


def main(brutos, divisao, vias_dir, out, tmp):
    u = pd.read_csv(divisao)
    per = perimetros(brutos, set(u.cd_sipra))
    per_path = Path(tmp) / "perimetros_universo.parquet"
    per.drop(columns="epsg").to_parquet(per_path)
    c = conecta(tmp)
    dom = domicilios(c, brutos, per_path)
    uc, pn, ignora = unidades(c, brutos)
    print(f"distribuidoras sem uso da situacao (regra E2a): {sorted(ignora)}", flush=True)
    validas, sem_ponto, _ = me.ucs_validas(uc, ignora)
    pts = me.localiza(validas, pn)
    pts["v2025"] = pts.bdgd_arquivo.str.contains("_2025-12-31_")
    snv = gpd.read_parquet(Path(vias_dir) / "snv_permanente.parquet")
    osm = gpd.read_parquet(Path(vias_dir) / "osm_permanente.parquet")
    linhas = []
    for epsg, pz in per.groupby("epsg"):
        pz = pz.to_crs(epsg)
        dz = dom[dom.cd_sipra.isin(pz.cd_sipra)].to_crs(epsg)
        caixa = pz.total_bounds + np.array([-12_000, -12_000, 12_000, 12_000])
        uz = pts.to_crs(epsg).cx[caixa[0]:caixa[2], caixa[1]:caixa[3]]
        res = pz[["cd_sipra"]].merge(dz.groupby("cd_sipra").size().rename("dom").reset_index(), how="left").fillna({"dom": 0})
        for nome, sub in (("", uz), ("_v2025", uz[uz.v2025]), ("_sem_marcadas", uz[~uz.marcada])):
            res = res.merge(me.conta_na_faixa(sub, pz).add_suffix(nome).rename(columns={f"cd_sipra{nome}": "cd_sipra"}), on="cd_sipra")
        vz = {k: v.to_crs(epsg).cx[caixa[0]:caixa[2], caixa[1]:caixa[3]] for k, v in (("snv", snv), ("osm", osm))}
        camadas = {"": pd.concat([vz["snv"][vz["snv"].principal], vz["osm"]]),
                   "_com_implantada": pd.concat([vz["snv"], vz["osm"]]),
                   "_sem_tertiary_sem_superficie": pd.concat([vz["snv"][vz["snv"].principal], vz["osm"][~vz["osm"].tertiary_sem_superficie]])}
        for nome, vias in camadas.items():
            vias = gpd.GeoDataFrame(geometry=vias.geometry.to_numpy(), crs=epsg)
            a = me.carencia_acesso(dz.cd_sipra.to_numpy(), me.distancia_via(dz, vias).to_numpy()) if len(vias) else None
            if a is not None:
                res = res.merge(a.add_suffix(nome).rename(columns={f"cd_sipra{nome}": "cd_sipra"}), on="cd_sipra", how="left")
        linhas.append(res.assign(epsg=epsg))
        print(f"EPSG {epsg}: {len(pz)} projetos", flush=True)
    r = pd.concat(linhas)
    for nome in ("", "_v2025", "_sem_marcadas"):
        e = me.carencia_energia(r[["cd_sipra", "dom"]], r[["cd_sipra"] + [f"u_{b}{nome}" for b in me.FAIXAS]].rename(columns=lambda x: x.replace(nome, "") if nome else x))
        r = r.merge(e[["cd_sipra", "energia_lo", "energia", "energia_hi"]].add_suffix(nome).rename(columns={f"cd_sipra{nome}": "cd_sipra"}), on="cd_sipra")
    r.to_parquet(out, index=False)
    print(f"projetos: {len(r)} | unidades válidas localizadas: {len(pts)} | sem ponto: {sem_ponto} | marcadas: {int(pts.marcada.sum())}")


if __name__ == "__main__":
    main(*sys.argv[1:6])
