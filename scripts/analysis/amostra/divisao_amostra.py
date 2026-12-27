"""Article 3, protocol 2.1, section 10: exploratory and confirmatory split of the universe.

Builds the graph of universe projects in which two projects are joined when they share a 2022 census tract with CNEFE
private dwellings inside both perimeters, takes its connected components, gives each component the Superintendencia of
most of its projects (ties by name) and draws 30% of the components of each Superintendencia to the exploratory part,
with seed SEMENTE. Only structure is used: no deprivation variable is read. Writes one row per project with component,
Superintendencia and part, and prints the components that hold more than 5% of the projects of a Superintendencia,
which section 10 reports apart.

Usage: python3 divisao_amostra.py SIPRA_PROJETOS.csv POR_ASSENTAMENTO.csv PARTES_DIR OUT.csv
"""
import glob
import sys

import numpy as np
import pandas as pd

SEMENTE, FRACAO = 20261112, 0.30
FEDERAL_RA = {"PA", "PAC", "PAD", "PAE", "PAF", "PAR", "PC", "PCA", "PDAS", "PDS", "PIC", "PAQ"}
SEM_LEGENDA = {"BA0250000", "MS0025000"}
SO_PRONAF = {"MG0229000"}


def universo(sipra, por_ass):
    s = pd.read_csv(sipra, usecols=["cd_sipra", "prefixo", "forma_obtencao", "sr"])
    s["prefixo"] = s.prefixo.replace({"PA.": "PA"})
    b = pd.read_csv(por_ass, usecols=["cd_sipra", "dom"])
    u = s.merge(b, on="cd_sipra")
    u = u[(u.prefixo.isin(FEDERAL_RA) | u.cd_sipra.isin(SEM_LEGENDA)) & (u.forma_obtencao != "Reconhecimento") & (u.dom >= 10)]
    return u[~u.cd_sipra.isin(SO_PRONAF)][["cd_sipra", "sr"]]


def componentes(nos, arestas):
    pai = {n: n for n in nos}

    def raiz(x):
        while pai[x] != x:
            pai[x] = pai[pai[x]]
            x = pai[x]
        return x

    for a, b in arestas:
        ra, rb = raiz(a), raiz(b)
        if ra != rb:
            pai[max(ra, rb)] = min(ra, rb)
    return {n: raiz(n) for n in nos}


def main(sipra, por_ass, partes_dir, out):
    u = universo(sipra, por_ass)
    p = pd.concat([pd.read_parquet(f, columns=["cd_sipra", "setor", "dom"]) for f in sorted(glob.glob(f"{partes_dir}/*_assent_setor.parquet"))])
    p = p[(p.dom > 0) & p.cd_sipra.isin(set(u.cd_sipra))].drop_duplicates(["cd_sipra", "setor"])
    arestas = p.merge(p, on="setor").query("cd_sipra_x < cd_sipra_y")[["cd_sipra_x", "cd_sipra_y"]].drop_duplicates()
    comp = componentes(sorted(u.cd_sipra), arestas.itertuples(index=False))
    u["componente"] = u.cd_sipra.map(comp)
    sr_comp = u.groupby("componente").sr.agg(lambda x: sorted(x.value_counts()[lambda v: v == v.max()].index)[0])
    u["sr_componente"] = u.componente.map(sr_comp)
    rng = np.random.default_rng(SEMENTE)
    explo = set()
    for sr, cs in sr_comp.groupby(sr_comp).groups.items():
        cs = sorted(cs)
        explo |= set(rng.choice(cs, int(round(FRACAO * len(cs))), replace=False))
    u["parte"] = np.where(u.componente.isin(explo), "exploratoria", "confirmatoria")
    u.to_csv(out, index=False)
    tam = u.groupby("componente").size()
    print(f"projetos: {len(u)} | componentes: {len(tam)} | isolados: {int((tam == 1).sum())} | maior componente: {int(tam.max())}")
    print(u.groupby("parte").agg(projetos=("cd_sipra", "size"), componentes=("componente", "nunique")).to_string())
    n_sr = u.groupby("sr_componente").size()
    grandes = u.groupby(["sr_componente", "componente"]).size().reset_index(name="n")
    grandes = grandes[grandes.n > 0.05 * grandes.sr_componente.map(n_sr)]
    print(f"componentes com mais de 5% dos projetos da Superintendência: {len(grandes)}")
    print(grandes.assign(fracao=lambda g: (g.n / g.sr_componente.map(n_sr)).round(3)).to_string(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:5])
