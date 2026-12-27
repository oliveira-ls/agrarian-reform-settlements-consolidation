"""Gate 2 of Article 3: put a fresh broad extraction of the DOU in the row order of the extraction of 04/11/2026.

extrai_dou_amplo.py writes the kept acts in the order in which the parallel workers finish, so a new run can return
the same acts in another order. The row index of the extraction is the key shared by the agent census, the human
reading keys and H1 (linha_extracao and linha_parquet), so a fresh extraction is reordered by (zip, xml), which is
unique, to the order recorded in ordem_extracao.csv. The set of acts must be the same, or the script stops.

Usage: python3 ordena_extracao.py DOU_AMPLO.parquet ORDEM_EXTRACAO.csv OUT.parquet
"""
import sys

import pandas as pd


def main(extracao, ordem, out):
    x = pd.read_parquet(extracao)
    o = pd.read_csv(ordem, dtype={"zip": str, "xml": str})
    if x.duplicated(["zip", "xml"]).any():
        sys.exit("extraction has repeated (zip, xml) pairs")
    chave = pd.MultiIndex.from_frame(x[["zip", "xml"]])
    alvo = pd.MultiIndex.from_frame(o.sort_values("linha_parquet")[["zip", "xml"]])
    if len(chave) != len(alvo) or not chave.isin(alvo).all():
        sys.exit(f"extraction has {len(chave)} acts, {int((~chave.isin(alvo)).sum())} of them outside the recorded order of {len(alvo)}")
    x.set_index(chave).loc[alvo].reset_index(drop=True).to_parquet(out, index=False, compression="zstd")
    print(f"{len(x)} acts in the recorded order")


if __name__ == "__main__":
    main(*sys.argv[1:4])
