"""Measurement of energy and access of Article 3, protocol 2.1, section 6, with the gate 5 rules.

Energy. Consumer units of the BDGD (low and medium voltage) are filtered by rules E1 to E8: residential (RE*) or rural
(RU*) class, any system, one unit per code and distributor with the active record (AT) prevailing, the smallest
OBJECTID when more than one active record has different connection points (flagged), units without connection point
left out and counted apart. The unit is placed at its connection point (PONNOT). For each project, U_b is the number of
units whose point is inside the perimeter or within b metres of it, for b in 0, 100 and 500, and the deprivation share
is max(0, D - U_b) / D, with D the CNEFE private dwellings inside the perimeter. The point value uses 100 m and the
interval goes from the 500 m share (lower) to the 0 m share (upper).

Access. For each CNEFE private dwelling inside the perimeter, the distance to the nearest permanent road (union of the
SNV and OpenStreetMap layers of prepara_vias.py). The deprivation share is the fraction farther than 5 km, the
interval goes from the fraction farther than 6 km to the fraction farther than 4 km, and a project whose dwellings
are all farther than 5 km from any mapped road is flagged as a possible map gap.

Distances are computed in the SIRGAS 2000 UTM zone of each project (EPSG 31954 + zone north of the equator, 31960 +
zone south), so a metre is a metre within the scale of a project.
"""
import numpy as np
import pandas as pd
import geopandas as gpd

FAIXAS = (0, 100, 500)
CORTES_KM = (4, 5, 6)


def epsg_utm(lon, lat):
    zona = int(np.floor((lon + 180) / 6) + 1)
    return (31954 if lat >= 0 else 31960) + zona


def distribuidoras_sem_situacao(uc, limite=0.5):
    """Rule E2a (05/11/2026): distributors in which fewer than `limite` of the units are AT. In them the situation
    field does not separate active from disconnected units, and it is not used."""
    taxa = (uc.SIT_ATIV == "AT").groupby(uc.DIST).mean()
    return frozenset(taxa[taxa < limite].index)


def ucs_validas(uc, ignora=frozenset()):
    """Rules E1 to E8 on a table with DIST, COD_ID, OBJECTID, PN_CON, SIT_ATIV and CLAS_SUB. Returns one row per unit
    and distributor that counts (active, residential or rural, with connection point), with the column marcada for
    units with more than one active record at different points, and the number of active units left out without a
    connection point. In the distributors of `ignora` (rule E2a) every record counts as active."""
    u = uc[uc.CLAS_SUB.fillna("").str.match(r"^(RE|RU)")]
    at = u[(u.SIT_ATIV == "AT") | u.DIST.isin(ignora)]
    pontos = at.groupby(["DIST", "COD_ID"]).PN_CON.nunique(dropna=True)
    sem_ponto = at.PN_CON.isna() | (at.PN_CON.astype(str).str.strip() == "")
    escolhida = at.sort_values("OBJECTID").drop_duplicates(["DIST", "COD_ID"])
    escolhida = escolhida.assign(marcada=escolhida.set_index(["DIST", "COD_ID"]).index.map(pontos).to_numpy() > 1)
    fora = escolhida.PN_CON.isna() | (escolhida.PN_CON.astype(str).str.strip() == "")
    return escolhida[~fora].reset_index(drop=True), int(fora.sum()), int(sem_ponto.sum())


def localiza(ucs, ponnot):
    """Place each unit at its connection point: join on distributor and point code, one point per code."""
    p = ponnot.drop_duplicates(["DIST", "COD_ID"])[["DIST", "COD_ID", "geometry"]].rename(columns={"COD_ID": "PN_CON"})
    g = ucs.merge(p, on=["DIST", "PN_CON"], how="inner")
    return gpd.GeoDataFrame(g, geometry="geometry", crs=ponnot.crs)


def conta_na_faixa(pontos, perimetros, faixas=FAIXAS):
    """Number of points inside each perimeter or within b metres of it, for each b. Both layers in a metric CRS.
    A point near two perimeters counts for both (rule P5)."""
    out = pd.DataFrame({"cd_sipra": perimetros.cd_sipra.to_numpy()})
    for b in faixas:
        area = perimetros[["cd_sipra", "geometry"]].copy()
        if b > 0:
            area["geometry"] = area.geometry.buffer(b)
        j = gpd.sjoin(pontos[["geometry"]], area, predicate="intersects", how="inner")
        out[f"u_{b}"] = out.cd_sipra.map(j.groupby("cd_sipra").size()).fillna(0).astype(int).to_numpy()
    return out


def carencia_energia(dom, contagem):
    """Deprivation share of energy by project from D (dwellings) and U_b: point at 100 m, interval [500 m, 0 m]."""
    t = contagem.merge(dom, on="cd_sipra")
    f = lambda b: np.clip((t.dom - t[f"u_{b}"]) / t.dom.where(t.dom > 0), 0, 1)
    return t.assign(energia_lo=f(500), energia=f(100), energia_hi=f(0))


def distancia_via(domicilios, vias, teto_m=10_000):
    """Distance in metres from each dwelling to the nearest road, NaN beyond teto_m. Both layers in a metric CRS."""
    # positional index, so repeated labels in the input (dwellings stacked by state) cannot swap distances
    d = domicilios[["cd_sipra", "geometry"]].reset_index(drop=True)
    j = gpd.sjoin_nearest(d, vias[["geometry"]].reset_index(drop=True), how="left", max_distance=teto_m, distance_col="dist")
    return pd.Series(j.groupby(level=0).dist.min().reindex(d.index).to_numpy(), index=domicilios.index)


def carencia_acesso(cd_sipra, dist_m):
    """Deprivation share of access by project: farther than 5 km, interval [6 km, 4 km], and the map gap flag."""
    d = pd.DataFrame({"cd_sipra": cd_sipra, "km": dist_m / 1000}).fillna({"km": np.inf})
    g = d.groupby("cd_sipra").km
    return pd.DataFrame({"acesso_lo": g.apply(lambda x: float((x > 6).mean())), "acesso": g.apply(lambda x: float((x > 5).mean())),
                         "acesso_hi": g.apply(lambda x: float((x > 4).mean())), "lacuna_mapa": g.min() > 5}).reset_index()
