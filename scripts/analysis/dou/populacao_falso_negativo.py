"""Population of the false-negative audit of the model reading, with the stratum of each act, without any act text.

The population is the set of acts after 2004 that only the model read and that it did not mark as a consolidation
decision, the same rule as planilha_falso_negativo.py and planilha_falso_negativo_confirmatoria.py. Each act gets its
row in the ordered broad extraction (linha_extracao), the publication date and the stratum of the confirmatory sample:
origin (INCRA category or not) and period (2005-2012, 2013-2020, 2021-2026). The output lets limite_falso_negativo.py
compute the bound without the 25 GB of the Official Gazette.

Usage: python3 populacao_falso_negativo.py DOU_DIR SAIDA_CSV
"""
import csv
import json
import sys

import pyarrow.parquet as pq


def periodo(ano):
    return "2005-2012" if ano <= 2012 else ("2013-2020" if ano <= 2020 else "2021-2026")


def main(dou, saida):
    cen = [json.loads(l) for l in open(f"{dou}/agente/censo_qwen.jsonl", encoding="utf-8")]
    hum = set()
    for f in ("chave_leitura", "chave_auditoria", "chave_extras", "chave_leitores"):
        for r in csv.DictReader(open(f"{dou}/leitura/{f}.csv", encoding="utf-8")):
            if r.get("linha_extracao"):
                hum.add(int(r["linha_extracao"]))
    t = pq.read_table(f"{dou}/dou_s01_amplo.parquet", columns=["pub_date", "orgao_incra"]).to_pylist()
    pop = sorted((c for c in cen if c.get("decide_consolidacao") != "Sim" and c["linha_extracao"] not in hum
                  and int(c["pub_date"][-4:]) >= 2005), key=lambda c: c["linha_extracao"])
    with open(saida, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["linha_extracao", "pub_date", "estrato_orgao", "estrato_periodo"])
        for c in pop:
            i = c["linha_extracao"]
            w.writerow([i, t[i]["pub_date"], "INCRA" if t[i]["orgao_incra"] else "outro orgao", periodo(int(c["pub_date"][-4:]))])
    print(f"{len(pop)} atos na populacao da auditoria", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
