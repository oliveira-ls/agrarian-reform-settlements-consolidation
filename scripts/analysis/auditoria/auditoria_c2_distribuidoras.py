"""Data audit of Article 3, part C2: inventory of the distributors in the BDGD versions used. Counts the distributors
of the BASE table by the final date of their latest version and lists those that publish no low-voltage consumer table
(UCBT), with whether they publish the medium-voltage one (UCMT). Reads only the distributor code column of the
consumer tables.

Usage: python3 auditoria_c2_distribuidoras.py DADOS_BRUTOS OUT.json
"""
import json
import sys
from pathlib import Path

import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq


def codigos(arquivos):
    return {str(x) for a in arquivos for x in pc.unique(pq.read_table(a, columns=["DIST"]).column(0)).to_pylist()}


def main(brutos, out):
    b = Path(brutos) / "aneel_bdgd"
    base = pd.read_parquet(b / "BASE.parquet", columns=["DIST", "DAT_FNL", "bdgd_arquivo"]).assign(DIST=lambda d: d.DIST.astype(str))
    ucbt, ucmt = codigos(sorted(b.glob("UCBT_tab_parte*.parquet"))), codigos([b / "UCMT_tab.parquet"])
    sem_ucbt = base[~base.DIST.isin(ucbt)]
    res = {"distribuidoras": int(base.DIST.nunique()),
           "por_data_final": {k: int(v) for k, v in base.DAT_FNL.value_counts().sort_index().items()},
           "com_ucbt": int(base.DIST.isin(ucbt).sum()),
           "sem_ucbt": [{"dist": r.DIST, "arquivo": r.bdgd_arquivo, "publica_ucmt": r.DIST in ucmt} for r in sem_ucbt.itertuples()]}
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:3])
