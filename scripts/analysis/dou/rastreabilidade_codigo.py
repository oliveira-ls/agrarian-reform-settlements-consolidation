"""How many project mentions in the acts kept by the narrow rule cite the register code, by publication period.

Reads the links of every project mention (ligacoes.parquet, written by ligacao.py, outside the repository because it
holds passages of the acts) and the publication date of each act in the ordered broad extraction, and writes only
counts: mentions and mentions with a register code, up to 2004 and after 2004.

Usage: python3 rastreabilidade_codigo.py LIGACOES_PARQUET EXTRACAO_PARQUET SAIDA_JSON
"""
import json
import sys

import pyarrow.parquet as pq


def main(ligacoes, extracao, saida):
    lig = pq.read_table(ligacoes, columns=["linha_parquet", "codigo_citado"]).to_pylist()
    datas = pq.read_table(extracao, columns=["pub_date"]).column("pub_date").to_pylist()
    res = {}
    for nome, cond in (("ate_2004", lambda a: a <= 2004), ("depois_2004", lambda a: a > 2004)):
        sel = [l for l in lig if cond(int(datas[l["linha_parquet"]][-4:]))]
        res[nome] = {"mencoes": len(sel), "mencoes_com_codigo": sum(1 for l in sel if l["codigo_citado"]),
                     "atos": len({l["linha_parquet"] for l in sel})}
    json.dump(res, open(saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
