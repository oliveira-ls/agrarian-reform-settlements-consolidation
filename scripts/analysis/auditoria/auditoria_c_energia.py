"""Data audit of Article 3, part C: feasibility of measuring electricity at settlement level with the BDGD.

Measures only whether low-voltage consumer units can be located: link of each unit to a network point
with coordinates, by distributor and area, coverage of the municipalities with settlements and spatial
consistency of the located points. No ratio of consumer units to households per settlement is computed,
because that ratio is the deprivation indicator itself and must wait for the protocol.

Usage: python3 auditoria_c_energia.py DADOS_BRUTOS DADOS_PROCESSADOS OUT_DIR TMP_DIR
"""
import json
import os
import sys
from pathlib import Path

import duckdb


def main(brutos, processados, saida, tmp):
    b = Path(brutos) / "aneel_bdgd"
    saida = Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    c = duckdb.connect()
    for s in (f"SET threads={os.environ.get('DUCKDB_THREADS', 20)}", f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY', '28GB')}'", f"SET temp_directory='{tmp}'",
              "SET enable_progress_bar=false", "SET preserve_insertion_order=false"):
        c.execute(s)
    c.execute("INSTALL spatial; LOAD spatial;")
    q = lambda s: c.execute(s).fetchall()
    out = {}

    c.execute(f"""CREATE TABLE uc AS SELECT DIST, PN_CON, MUN, ARE_LOC, CLAS_SUB, SIT_ATIV, SEMRED, bdgd_arquivo
                  FROM read_parquet('{b}/UCBT_tab_parte0*.parquet')""")
    c.execute(f"""CREATE TABLE pn AS SELECT DIST, COD_ID, MUN AS MUN_PN, Shape FROM read_parquet('{b}/PONNOT.parquet')""")
    out["ucbt_total"], out["ponnot_total"] = q("SELECT count(*) FROM uc")[0][0], q("SELECT count(*) FROM pn")[0][0]
    out["ponnot_sem_geometria"] = q("SELECT count(*) FROM pn WHERE Shape IS NULL")[0][0]
    out["ponnot_cod_id_repetido_na_distribuidora"] = q(
        "SELECT count(*) FROM (SELECT DIST, COD_ID FROM pn GROUP BY 1, 2 HAVING count(*) > 1)")[0][0]

    # link UC -> network point with coordinates, deduplicating points by (DIST, COD_ID)
    c.execute("""CREATE TABLE pn1 AS SELECT DIST, COD_ID, any_value(MUN_PN) AS MUN_PN, any_value(Shape) AS Shape
                 FROM pn WHERE Shape IS NOT NULL GROUP BY 1, 2""")
    c.execute("""CREATE TABLE lig AS SELECT uc.*, pn1.Shape IS NOT NULL AS localizada, pn1.MUN_PN, pn1.Shape
                 FROM uc LEFT JOIN pn1 ON uc.DIST = pn1.DIST AND uc.PN_CON = pn1.COD_ID""")
    out["ligacao_por_area"] = [dict(zip(("area", "ucs", "localizadas", "ativas", "ativas_localizadas"), r)) for r in q(
        """SELECT ARE_LOC, count(*), sum(localizada::INT), sum((SIT_ATIV = 'AT')::INT),
                  sum((SIT_ATIV = 'AT' AND localizada)::INT) FROM lig GROUP BY 1 ORDER BY 2 DESC""")]
    dist = c.execute("""SELECT DIST, any_value(bdgd_arquivo) AS arquivo, count(*) AS ucs,
                               sum((ARE_LOC = 'NU')::INT) AS ucs_rurais,
                               avg(localizada::INT) AS taxa_localizada,
                               avg(CASE WHEN ARE_LOC = 'NU' THEN localizada::INT END) AS taxa_localizada_rural
                        FROM lig GROUP BY 1 ORDER BY ucs DESC""").df()
    dist.to_csv(saida / "c_ligacao_por_distribuidora.csv", index=False)
    r = dist[dist.ucs_rurais > 0].taxa_localizada_rural
    out["distribuidoras"] = {"n": len(dist), "com_ucs_rurais": int((dist.ucs_rurais > 0).sum()),
                             "taxa_rural_mediana": round(float(r.median()), 4),
                             "taxa_rural_abaixo_de_90pct": int((r < 0.9).sum()),
                             "taxa_rural_abaixo_de_50pct": int((r < 0.5).sum()),
                             "ucs_rurais_em_distribuidoras_abaixo_de_90pct": int(dist[dist.taxa_localizada_rural < 0.9].ucs_rurais.sum())}
    out["semred_por_area"] = [dict(zip(("area", "semred", "ucs"), r)) for r in q(
        "SELECT ARE_LOC, SEMRED, count(*) FROM uc GROUP BY 1, 2 ORDER BY 1, 2")]

    # coverage of the municipalities with settlements by rural consumer units in the BDGD
    c.execute(f"CREATE TABLE ma AS SELECT lpad(cd_mun::VARCHAR, 7, '0') AS cd_mun, origem FROM read_csv_auto('{processados}/municipios_com_assentamento.csv')")
    out["municipios_com_assentamento"] = q("SELECT count(*) FROM ma")[0][0]
    out["municipios_com_ucs_rurais_localizadas"] = q(
        """SELECT count(*) FROM ma WHERE cd_mun IN (SELECT DISTINCT MUN FROM lig WHERE ARE_LOC = 'NU' AND localizada)""")[0][0]
    out["municipios_sem_nenhuma_uc"] = [r[0] for r in q(
        "SELECT cd_mun FROM ma WHERE cd_mun NOT IN (SELECT DISTINCT MUN FROM uc) ORDER BY 1")]

    # spatial consistency: located rural points against the municipality the record declares, among 200,000 units drawn
    # from all units by a seeded hash of the link key, which gives the same sample whatever the number of threads
    c.execute(f"""CREATE TABLE mun AS SELECT CD_MUN, geometry FROM read_parquet('{brutos}/ibge_malha_municipal_2024/BR_Municipios_2024.parquet')""")
    c.execute("""CREATE TABLE amostra AS SELECT MUN, Shape FROM (
                     SELECT * FROM lig ORDER BY hash(DIST, PN_CON, MUN, ARE_LOC, Shape::VARCHAR, 20261020),
                                                DIST, PN_CON, MUN, ARE_LOC, Shape::VARCHAR LIMIT 200000)
                 WHERE ARE_LOC = 'NU' AND localizada""")
    res = q("""SELECT count(*),
                      sum(ST_Within(a.Shape, m.geometry)::INT),
                      sum((ST_Distance(a.Shape, m.geometry) < 0.01)::INT)
               FROM amostra a JOIN mun m ON a.MUN = m.CD_MUN""")[0]
    out["consistencia_espacial_amostra_rural"] = {"pontos_com_municipio_valido": res[0], "dentro_do_municipio": res[1],
                                                  "a_menos_de_0_01_grau": res[2],
                                                  "share_dentro": round(res[1] / res[0], 4) if res[0] else None}
    out["referencia_dos_arquivos"] = [dict(zip(("ano", "distribuidoras"), r)) for r in q(
        """SELECT regexp_extract(arquivo, '(20[0-9]{2})', 1) AS ano, count(*) FROM
           (SELECT DISTINCT DIST, any_value(bdgd_arquivo) OVER (PARTITION BY DIST) AS arquivo FROM uc) GROUP BY 1 ORDER BY 1""")]
    json.dump(out, open(saida / "c_energia.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(out, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:5])
