"""Gate 5 of Article 3 protocol 2.1, part 3: quality checks of the ANEEL BDGD consumer units, the SNV and the DOU broad
extraction. Quality metrics only: code distributions, repeated codes, missing connection points, surface classes by
length and repeated acts. No unit is matched to any perimeter and no distance is computed.

Usage: python3 h3_bdgd_vias_dou.py DADOS_BRUTOS DOU_AMPLO.parquet OUT_DIR TMP_DIR
DOU_AMPLO.parquet may be '-', which skips the DOU checks (the broad DOU extraction belongs to gate 2).
"""
import json
import os
import sys
from pathlib import Path

import duckdb
import pandas as pd


def main(brutos, dou, out, tmp):
    out = Path(out)
    c = duckdb.connect()
    for s in (f"SET threads={os.environ.get('DUCKDB_THREADS', 22)}", f"SET memory_limit='{os.environ.get('DUCKDB_MEMORY', '30GB')}'", f"SET temp_directory='{tmp}'", "INSTALL spatial", "LOAD spatial"):
        c.execute(s)
    u = f"read_parquet('{brutos}/aneel_bdgd/UCBT_tab_parte*.parquet')"
    m = f"read_parquet('{brutos}/aneel_bdgd/UCMT_tab.parquet')"
    q = lambda sql: [list(r) for r in c.execute(sql).fetchall()]
    o = {"bdgd_baixa_tensao": {col: q(f"SELECT {col}, count(*) FROM {u} GROUP BY 1 ORDER BY 2 DESC")
                               for col in ("SIT_ATIV", "TIP_SIST", "SEMRED", "CLAS_SUB")}}
    c.execute(f"""CREATE TABLE rep AS SELECT bdgd_arquivo, COD_ID, count(*) k, count(DISTINCT PN_CON) pn, count(DISTINCT SIT_ATIV) sit
                  FROM {u} GROUP BY 1, 2 HAVING k > 1""")
    o["bdgd_baixa_tensao"]["codigo_repetido"] = dict(zip(["codigos", "linhas", "max_por_codigo"], q("SELECT count(*), sum(k), max(k) FROM rep")[0]))
    o["bdgd_baixa_tensao"]["codigo_repetido"]["situacao_diferente"] = q("SELECT count(*) FROM rep WHERE sit > 1")[0][0]
    o["bdgd_baixa_tensao"]["codigo_repetido"]["ponto_diferente"] = q("SELECT count(*) FROM rep WHERE pn > 1")[0][0]
    o["bdgd_baixa_tensao"]["ponto_de_conexao_vazio"] = q(f"SELECT count(*) FROM {u} WHERE PN_CON IS NULL OR trim(PN_CON) = ''")[0][0]
    o["bdgd_media_tensao_classe"] = q(f"SELECT CLAS_SUB, count(*) FROM {m} GROUP BY 1 ORDER BY 2 DESC")
    s = f"read_parquet('{brutos}/dnit_snv/snv_202607A.parquet')"
    o["snv"] = {"trechos": q(f"SELECT count(*) FROM {s}")[0][0], "sem_geometria": q(f"SELECT count(*) FROM {s} WHERE geometry IS NULL")[0][0],
                "km_por_superficie_federal": q(f"SELECT ds_sup_fed, round(sum(TRY_CAST(vl_extensa AS DOUBLE)), 1) FROM {s} GROUP BY 1 ORDER BY 2 DESC"),
                "km_em_obra": q(f"SELECT ds_obra, ds_sup_fed, round(sum(TRY_CAST(vl_extensa AS DOUBLE)), 1) FROM {s} WHERE ds_obra IS NOT NULL GROUP BY 1, 2 ORDER BY 3 DESC")}
    if dou != "-":
        d = pd.read_parquet(dou)
        ident = d[d.identifica.str.strip() != ""]
        o["dou_amplo"] = {"atos": len(d), "sem_orgao": int((d.art_category.str.strip() == "").sum()), "sem_identificacao": int((d.identifica.str.strip() == "").sum()),
                          "repetidos_mesmo_orgao_identificacao_texto": int(ident.duplicated(["art_category", "identifica", "texto"]).sum())}
    (out / "h3_bdgd_vias_dou.json").write_text(json.dumps(o, ensure_ascii=False, indent=1, default=str))
    print(json.dumps({k: v for k, v in o.items() if k != "bdgd_baixa_tensao"}, ensure_ascii=False, indent=1, default=str))
    print(json.dumps(o["bdgd_baixa_tensao"]["codigo_repetido"]))


if __name__ == "__main__":
    main(*sys.argv[1:5])
