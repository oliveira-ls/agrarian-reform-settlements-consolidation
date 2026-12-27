"""Gate 2 of Article 3: precision of the act-to-project links by name and municipality (ligacao.md, "Desvio").

The creation date stated in the act is compared with the SIPRA record of the linked project with two of the three
parts (day, month, year) equal, since four of five date disagreements among the code links keep two parts and differ
in one, a typing error in the act or in the register. Code links are the reference, because the SIPRA code identifies
a single project. A wrong link agrees on the date only by chance, so the precision of the name links is
(p_nome - c) / (p_codigo - c), with p the share of links whose date agrees and c the chance that two projects of the
same state share two of three date parts, measured in SIPRA itself with 20,000 random pairs per state, over the projects
of the universe in the 27 federation units (the SIPRA field uf also carries regional office codes such as MB or SM,
which are left out). Both the corrected
precision and the one without the correction, p_nome / p_codigo, get a 95% bootstrap interval that resamples the links
of each method.
The exact date is the sensitivity, corrected by the chance of an exact date match. Writes the verification table
with the column criacao_perto and a JSON summary.

Usage: python3 precisao_ligacao.py VERIFICACAO.parquet SIPRA_PROJETOS.csv ESTADOS.json OUT.parquet OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verifica_ligacao import CRIACAO, MESES, chave

PARES, BOOT, SEMENTE = 20_000, 10_000, 20261104
UFS = set("AC AL AM AP BA CE DF ES GO MA MG MS MT PA PB PE PI PR RJ RN RO RR RS SC SE SP TO".split())


def data_ato(contexto):
    c = CRIACAO.search(chave(contexto))
    if c and c.group(2) in MESES:
        return int(c.group(1)), MESES[c.group(2)], int(c.group(3))
    return None


def partes(s):
    d, m, a = s.split("/")
    return int(d), int(m), int(a)


def perto(x, y):
    return sum(i == j for i, j in zip(x, y)) >= 2


def acaso(sip, rng):
    por_uf = {}
    for uf, g in sip.groupby("uf"):
        datas = np.array([partes(s) for s in g.data_criacao])
        if len(datas) < 2:
            continue
        i, j = rng.integers(0, len(datas), (2, PARES))
        ok = i != j
        iguais = (datas[i[ok]] == datas[j[ok]]).sum(axis=1)
        por_uf[uf] = (float((iguais >= 2).mean()), float((iguais == 3).mean()))
    return por_uf


def precisao(v, col, c, rng):
    cod, nom = (v[v.metodo == m][col].dropna().astype(bool).to_numpy() for m in ("codigo", "nome_municipio"))
    p_cod, p_nom = cod.mean(), nom.mean()
    # resampling the 0/1 agreement of the links of each method draws each share from Binomial(n, p_hat) / n, the
    # parametric bootstrap of the two shares; the corrected ratio keeps c at its measured value
    pares = np.array([(rng.choice(nom, len(nom)).mean(), rng.choice(cod, len(cod)).mean()) for _ in range(BOOT)])
    ic = lambda x: [round(float(np.percentile(x, 2.5)), 4), round(min(1.0, float(np.percentile(x, 97.5))), 4)]  # noqa: E731
    return {"codigo": [int(cod.sum()), len(cod)], "nome_municipio": [int(nom.sum()), len(nom)],
            "precisao_corrigida": round((p_nom - c) / (p_cod - c), 4), "precisao_sem_correcao": round(p_nom / p_cod, 4),
            "ic95_bootstrap_sem_correcao": ic(pares[:, 0] / np.maximum(pares[:, 1], 1e-9)),
            "ic95_bootstrap_corrigida": ic((pares[:, 0] - c) / np.maximum(pares[:, 1] - c, 1e-9))}


def main(verificacao, sipra, estados, out, saida):
    rng = np.random.default_rng(SEMENTE)
    v = pd.read_parquet(verificacao)
    sip = pd.read_csv(sipra, usecols=["cd_sipra", "uf", "data_criacao"]).dropna()
    reg = sip.set_index("cd_sipra").data_criacao
    v["criacao_perto"] = [None if (d := data_ato(x.contexto)) is None or x.cd_sipra not in reg.index else perto(d, partes(reg[x.cd_sipra]))
                          for x in v.itertuples()]
    v.to_parquet(out, index=False)
    universo = {u["id"] for u in json.load(open(estados, encoding="utf-8"))["unidades"]}
    por_uf = acaso(sip[sip.cd_sipra.isin(universo) & sip.uf.isin(UFS)], rng)
    c2, c3 = (float(np.mean([t[k] for t in por_uf.values()])) for k in (0, 1))
    uf_max = max(por_uf, key=lambda u: por_uf[u][0])
    res = {"acaso": {"duas_partes_media_por_uf": round(c2, 4), "duas_partes_maximo": [uf_max, round(por_uf[uf_max][0], 4)],
                     "data_exata_media_por_uf": round(c3, 4), "pares_por_uf": PARES},
           "data_duas_partes": precisao(v, "criacao_perto", c2, rng), "data_exata": precisao(v, "criacao", c3, rng),
           # acts (not links) of the narrow rule that cite the register code, and acts with at least one link
           "atos_com_codigo_citado": int(v.loc[v.codigo_citado.notna(), "linha_parquet"].nunique()),
           "atos_ligados": int(v.linha_parquet.nunique()),
           # agreement of each attribute stated in the act with the register, [agree, compared], by link method
           "concordancia_por_atributo": {m: {a: [int(x.sum()), len(x)] for a in ("area", "capacidade", "criacao", "criacao_perto")
                                             for x in [g[a].dropna().astype(bool)]}
                                         for m, g in v.groupby("metodo")}}
    json.dump(res, open(saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:6])
