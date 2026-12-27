"""Article 3, protocol 2.1, section 6 (access): road layers of permanent traffic, before any distance is computed.

SNV (rule V2 of gate 5): surface PAV or DUP, or works of duplication or paving (EOD, EOP), in the main layer, and the
implanted road (IMP) in a sensitivity layer. OpenStreetMap (rules V3 and V4): classes motorway, trunk, primary,
secondary and tertiary with their links, kept by class, with a flag for tertiary ways without a surface tag (gate 3
sensitivity). Both layers are written in SIRGAS 2000 and in the equal-area projection used for distances.

Usage: python3 prepara_vias.py DADOS_BRUTOS OUT_DIR
"""
import re
import sys
import time
from pathlib import Path

import geopandas as gpd
import pyogrio

CLASSES = ("motorway", "trunk", "primary", "secondary", "tertiary",
           "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link")
SUPERFICIE = re.compile(r'"surface"=>"([^"]*)"')
PERMANENTE_SNV = {"PAV", "DUP"}
OBRA_PERMANENTE = {"EOD", "EOP"}


def main(brutos, out):
    brutos, out = Path(brutos), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    snv = gpd.read_parquet(brutos / "dnit_snv" / "snv_202607A.parquet")
    snv["principal"] = snv.ds_sup_fed.isin(PERMANENTE_SNV) | snv.ds_obra.isin(OBRA_PERMANENTE)
    snv["sensibilidade_implantada"] = snv.principal | (snv.ds_sup_fed == "IMP")
    snv[snv.sensibilidade_implantada][["id_trecho_", "ds_sup_fed", "ds_obra", "principal", "geometry"]].to_parquet(out / "snv_permanente.parquet")
    print(f"snv: {int(snv.principal.sum())} trechos na regra principal, {int(snv.sensibilidade_implantada.sum())} com a implantada", flush=True)
    t0 = time.time()
    sql = "SELECT osm_id, highway, other_tags FROM lines WHERE highway IN ({})".format(",".join(f"'{c}'" for c in CLASSES))
    g = pyogrio.read_dataframe(brutos / "osm" / "brazil-latest.osm.pbf", sql=sql)
    g["surface"] = g.other_tags.fillna("").str.extract(SUPERFICIE, expand=False)
    g["tertiary_sem_superficie"] = g.highway.str.startswith("tertiary") & g.surface.isna()
    g.drop(columns="other_tags").to_parquet(out / "osm_permanente.parquet")
    print(f"osm: {len(g)} vias em {time.time() - t0:.0f} s, {int(g.tertiary_sem_superficie.sum())} tertiary sem superficie", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
