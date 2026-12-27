"""Article 3: project-tract pieces with the cleaned perimeters (gate 5 rules P1 to P5) and the 2022 tract mesh (rule N4).

Each CNEFE private dwelling (species 1, rule N2) inside a cleaned perimeter of the universe gets the tract of the final
2022 mesh that contains it. A dwelling on the border between two tracts (contained by more than one polygon) has no
tract and is counted apart. A dwelling in the common area of two perimeters counts for each (rule P5). Writes the
pieces (cd_sipra, setor, dom) and prints the count of border dwellings.

Usage: python3 pecas_limpas.py DADOS_BRUTOS PERIMETROS_UNIVERSO.parquet OUT.parquet TMP_DIR
"""
import os
import sys
from pathlib import Path

import duckdb


def main(brutos, per, out, tmp):
    c = duckdb.connect()
    for s in (f"SET threads={os.environ.get('DUCKDB_THREADS', 22)}", f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY', '30GB')}'", f"SET temp_directory='{tmp}'", "SET enable_progress_bar=false",
              "SET preserve_insertion_order=false", "INSTALL spatial", "LOAD spatial"):
        c.execute(s)
    c.execute(f"CREATE TABLE per AS SELECT cd_sipra, geometry AS g FROM read_parquet('{per}')")
    malha = Path(brutos) / "ibge_malha_setores_2022" / "BR_setores_CD2022.parquet"
    tipos = dict(c.execute(f"SELECT column_name, column_type FROM (DESCRIBE SELECT * FROM read_parquet('{malha}'))").fetchall())
    geo = "geometry" if "geometry" in tipos else [x for x in tipos if x.lower() in ("geom", "shape")][0]
    g = f"ST_GeomFromWKB({geo})" if tipos[geo] == "BLOB" else geo
    c.execute(f"CREATE TABLE malha AS SELECT CD_SETOR AS setor, {g} AS g FROM read_parquet('{malha}')")
    c.execute("CREATE TABLE pts (cd_sipra VARCHAR, id UBIGINT, p GEOMETRY)")
    for arq in sorted((Path(brutos) / "ibge_cnefe2022").glob("[0-9][0-9]_*.parquet")):
        c.execute(f"""INSERT INTO pts SELECT per.cd_sipra, hash(d.COD_UNICO_ENDERECO), ST_Point(TRY_CAST(d.LONGITUDE AS DOUBLE), TRY_CAST(d.LATITUDE AS DOUBLE))
                      FROM read_parquet('{arq}') d JOIN per ON ST_Intersects(per.g, ST_Point(TRY_CAST(d.LONGITUDE AS DOUBLE), TRY_CAST(d.LATITUDE AS DOUBLE)))
                      WHERE d.COD_ESPECIE = '1'""")
    c.execute("CREATE TABLE j AS SELECT pts.cd_sipra, pts.id, malha.setor FROM pts JOIN malha ON ST_Intersects(malha.g, pts.p)")
    c.execute("CREATE TABLE k AS SELECT cd_sipra, id, count(*) AS n, any_value(setor) AS setor FROM j GROUP BY 1, 2")
    tot = c.execute("SELECT count(*) FROM pts").fetchone()[0]
    borda = c.execute("SELECT count(*) FROM k WHERE n > 1").fetchone()[0]
    sem = c.execute("SELECT count(*) FROM pts WHERE (cd_sipra, id) NOT IN (SELECT cd_sipra, id FROM k)").fetchone()[0]
    c.execute(f"COPY (SELECT cd_sipra, setor, count(*) AS dom FROM k WHERE n = 1 GROUP BY 1, 2) TO '{out}' (FORMAT parquet)")
    print(f"domicilios em perimetros: {tot} | na divisa entre setores: {borda} | fora de qualquer setor: {sem}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
