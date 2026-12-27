"""Tests of medidas.py with synthetic data only: the gate 5 rules on hand-built consumer unit tables, and the spatial
counts and distances against brute force with shapely on random synthetic geometries in a metric CRS."""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import LineString, Point, Polygon

sys.path.insert(0, str(Path(__file__).resolve().parent))
import medidas as me

CRS = "EPSG:31983"


def test_regras_ucs():
    uc = pd.DataFrame({
        "DIST": [1, 1, 1, 1, 1, 1, 1, 1],
        "COD_ID": ["a", "a", "b", "b", "c", "d", "e", "f"],
        "OBJECTID": [5, 2, 1, 3, 4, 6, 7, 8],
        "PN_CON": ["p1", "p2", "p3", "p3", "p4", None, "p5", "p6"],
        "SIT_ATIV": ["AT", "AT", "DS", "AT", "DS", "AT", "AT", "AT"],
        "CLAS_SUB": ["RE1", "RE1", "RU1", "RU1", "RE1", "RE1", "CO1", None]})
    v, fora, sem = me.ucs_validas(uc)
    assert sorted(v.COD_ID) == ["a", "b"]
    assert v.set_index("COD_ID").loc["a", "OBJECTID"] == 2 and bool(v.set_index("COD_ID").loc["a", "marcada"])
    assert not bool(v.set_index("COD_ID").loc["b", "marcada"])
    assert fora == 1 and sem == 1


def test_regra_e2a():
    uc = pd.DataFrame({"DIST": [1, 1, 1, 2, 2], "COD_ID": ["a", "b", "c", "x", "y"], "OBJECTID": [1, 2, 3, 4, 5],
                       "PN_CON": ["p1", "p2", "p3", "q1", "q2"], "SIT_ATIV": ["DS", "DS", "AT", "AT", "DS"],
                       "CLAS_SUB": ["RE1", "RU1", "RE1", "RE1", "RE1"]})
    ign = me.distribuidoras_sem_situacao(uc)
    assert ign == frozenset({1})
    v, _, _ = me.ucs_validas(uc, ign)
    assert sorted(v.COD_ID) == ["a", "b", "c", "x"]


def _cena(rng, n_per=30, n_pts=3000):
    pers = []
    for i in range(n_per):
        x, y = rng.uniform(0, 50_000, 2)
        r = rng.uniform(300, 3000)
        ang = np.sort(rng.uniform(0, 2 * np.pi, 7))
        pers.append(Polygon([(x + r * np.cos(a), y + r * np.sin(a)) for a in ang]))
    per = gpd.GeoDataFrame({"cd_sipra": [f"P{i:03d}" for i in range(n_per)]}, geometry=pers, crs=CRS)
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(*rng.uniform(0, 50_000, (2, n_pts))), crs=CRS)
    return per, pts


def test_contagem_contra_forca_bruta():
    per, pts = _cena(np.random.default_rng(1))
    c = me.conta_na_faixa(pts, per)
    for b in me.FAIXAS:
        bruto = [int(sum(g.distance(p) <= b for p in pts.geometry)) for g in per.geometry]
        assert list(c[f"u_{b}"]) == bruto


def test_distancia_contra_forca_bruta():
    rng = np.random.default_rng(2)
    vias = gpd.GeoDataFrame(geometry=[LineString(rng.uniform(0, 50_000, (3, 2))) for _ in range(25)], crs=CRS)
    dom = gpd.GeoDataFrame({"cd_sipra": ["X"] * 500}, geometry=gpd.points_from_xy(*rng.uniform(0, 50_000, (2, 500))), crs=CRS)
    d = me.distancia_via(dom, vias, teto_m=8000)
    bruto = np.array([min(v.distance(p) for v in vias.geometry) for p in dom.geometry])
    bruto = np.where(bruto <= 8000, bruto, np.nan)
    assert np.allclose(d.to_numpy(), bruto, equal_nan=True, atol=1e-6)


def test_carencias():
    dom = pd.DataFrame({"cd_sipra": ["A", "B"], "dom": [10, 4]})
    cont = pd.DataFrame({"cd_sipra": ["A", "B"], "u_0": [5, 0], "u_100": [7, 1], "u_500": [12, 2]})
    e = me.carencia_energia(dom, cont).set_index("cd_sipra")
    assert np.allclose(e.loc["A", ["energia_lo", "energia", "energia_hi"]].astype(float), [0.0, 0.3, 0.5])
    assert np.allclose(e.loc["B", ["energia_lo", "energia", "energia_hi"]].astype(float), [0.5, 0.75, 1.0])
    a = me.carencia_acesso(["A"] * 4 + ["B"] * 2, np.array([1000, 4500, 5500, np.nan, 7000, np.nan])).set_index("cd_sipra")
    assert np.allclose(a.loc["A", ["acesso_lo", "acesso", "acesso_hi"]].astype(float), [0.25, 0.5, 0.75])
    assert bool(a.loc["B", "lacuna_mapa"]) and not bool(a.loc["A", "lacuna_mapa"])


def test_epsg_utm():
    assert me.epsg_utm(-47.9, -15.8) == 31983 and me.epsg_utm(-60.7, 2.8) == 31974


def test_distancia_com_indice_repetido():
    rng = np.random.default_rng(4)
    vias = gpd.GeoDataFrame(geometry=[LineString(rng.uniform(0, 50_000, (3, 2))) for _ in range(20)], crs=CRS)
    pts = rng.uniform(0, 50_000, (2, 300))
    dom = gpd.GeoDataFrame({"cd_sipra": ["X"] * 300}, geometry=gpd.points_from_xy(*pts), crs=CRS, index=list(range(150)) * 2)
    d = me.distancia_via(dom, vias, teto_m=60_000)
    bruto = np.array([min(v.distance(p) for v in vias.geometry) for p in dom.geometry])
    assert np.allclose(d.to_numpy(), bruto, atol=1e-6)
