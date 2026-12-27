"""Article 3, scan of Section 1 for INCRA acts that mention emancipation and a settlement (desvio_vocabulario_emancipacao.md).

Counts the articles read and the acts kept by the scan, the acts kept that the broad extraction does not hold (same zip
and xml) and the kept acts by year. The reading of the kept acts is recorded in desvio_vocabulario_emancipacao.md.

Usage: python3 resumo_emancipacao.py EMANCIPACAO_DIR DOU_S01_AMPLO.parquet OUT.json
"""
import json
import sys
from pathlib import Path

import pandas as pd


def main(emancipacao, amplo, saida):
    emancipacao = Path(emancipacao)
    e = pd.read_parquet(emancipacao / "dou_s01_emancipacao.parquet", columns=["zip", "xml", "pub_date"])
    contagens = json.loads((emancipacao / "dou_s01_emancipacao_contagens.json").read_text(encoding="utf-8"))
    a = pd.read_parquet(amplo, columns=["zip", "xml"])
    na_ampla = e.merge(a.drop_duplicates(), on=["zip", "xml"], how="left", indicator=True)["_merge"].eq("both")
    ano = pd.to_datetime(e.pub_date, dayfirst=True).dt.year
    res = {"artigos_lidos": int(sum(c["xml_lidos"] for c in contagens)), "atos_mantidos": int(len(e)),
           "fora_da_extracao_ampla": int((~na_ampla).sum()), "por_ano": {int(k): int(v) for k, v in ano.value_counts().sort_index().items()}}
    Path(saida).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:4])
