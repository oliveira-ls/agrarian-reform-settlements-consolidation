"""Article 3: state of water, energy and access per project of the universe, with the water intervals of every vacancy
variant, the map gap flag of access and the prior-free field sample size of section 9 where water is undetermined.

Inputs are published outputs of the analysis: the register of projects (SIPRA relation), the table of item intervals
and states per project (tabela_projeto_k.parquet) and the state of each project taken from its perimeter geometry
(uf_geografica.csv). The register field called UF is the code prefix, which for five superintendencies is not a state
of the federation, so the state comes from the geometry. Every project of the universe has a public perimeter.
Nothing is recomputed from microdata. Projects are ordered by state, name and code.

Usage: python3 estados_por_projeto.py SIPRA.csv TABELA_K.parquet UF_GEOGRAFICA.csv OUT.json
"""
import json
import sys
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.stats import hypergeom

CONTRATO_VERSAO = "0.1.0"
DATA_REFERENCIA = pd.Timestamp(2026, 11, 3)
CORTE_2017 = pd.Timestamp(2017, 6, 1)
ESTADOS = {0: "atendido", 1: "nao_determinado", 2: "nao_atendido"}
VARIANTES_AGUA = {"pre_registrada": "kinf", "k0.72": "k0.72", "k1": "k1.0", "k1.48": "k1.48", "k2.58": "k2.58"}
PADRAO_AGUA = "k1.48"
MARGEM = {"agua": 0.0, "energia": 0.10, "acesso": 0.10}
ALFA, PODER = 0.05, 0.9
DELTAS = {"d01": 0.1, "d02": 0.2, "d03": 0.3}
FASES = {
    "00": "Em obtenção",
    "01": "Pré-projeto de assentamento",
    "02": "Assentamento em criação",
    "03": "Assentamento criado",
    "04": "Assentamento em instalação",
    "05": "Assentamento em estruturação",
    "06": "Assentamento em consolidação",
    "07": "Assentamento consolidado: mais da metade das famílias com título definitivo",
    "10": "Fase 10, sem definição publicada",
}


@lru_cache(maxsize=None)
def n_sem_priori(N, delta):
    """Smallest number of plots drawn without replacement out of N for which the exact one-sided hypergeometric test
    of K = floor(N / 2) at 5% decides the state with power of at least 0.9 when the true share is 0.5 + delta, or None
    when no n up to N reaches it."""
    k0, k1 = N // 2, int(np.ceil((0.5 + delta) * N))
    if k1 > N or N < 2:
        return None
    for n in range(1, N + 1):
        y = np.arange(n + 1)
        crit = y[hypergeom.sf(y - 1, N, k0, n) <= ALFA]
        if len(crit) and hypergeom.sf(crit[0] - 1, N, k1, n) >= PODER:
            return n
    return None


def _nome(x):
    return "Sem nome no cadastro" if pd.isna(x) or not str(x).strip() else str(x).strip()


def _fracao(x):
    return None if pd.isna(x) else round(float(x), 6)


def _variante(lo, hi, estado):
    return {"lo": _fracao(lo), "hi": _fracao(hi), "estado": ESTADOS[int(estado)]}


def unidades(cad, tab, ufgeo):
    t = tab.merge(cad, on="cd_sipra", how="left", validate="1:1", indicator=True)
    if (t._merge != "both").any():
        raise ValueError(f"{int((t._merge != 'both').sum())} projetos da tabela sem linha no cadastro")
    geo = dict(zip(ufgeo.cd_sipra, ufgeo.uf))
    sem_uf = sorted(set(t.cd_sipra) - set(geo))
    if sem_uf:
        raise ValueError(f"{len(sem_uf)} projetos sem UF pela geometria: {sem_uf[:10]}")
    dc = pd.to_datetime(t.data_criacao, dayfirst=True)
    prazo = dc + pd.DateOffset(years=15)
    classe = np.where(prazo <= CORTE_2017, "vencido_ate_2017", np.where(prazo <= DATA_REFERENCIA, "vencido_depois_2017", "antes_do_prazo"))
    t["fase2"] = t.fase.astype(str).str.zfill(2)
    out = []
    for i, g in enumerate(t.to_dict(orient="records")):
        agua = {"ponto": None, "variante_padrao": PADRAO_AGUA, "margem": MARGEM["agua"],
                "variantes": {k: _variante(g[f"agua_lo_{s}"], g[f"agua_hi_{s}"], g[f"estado_agua_{s}"]) for k, s in VARIANTES_AGUA.items()},
                "amostra": None}
        if agua["variantes"][PADRAO_AGUA]["estado"] == "nao_determinado":
            agua["amostra"] = {k: n_sem_priori(int(g["capacidade"]), d) for k, d in DELTAS.items()}
        energia = {"ponto": _fracao(g["energia"]), "variante_padrao": "principal", "margem": MARGEM["energia"],
                   "variantes": {"principal": _variante(g["energia_lo"], g["energia_hi"], g["estado_energia"])}}
        acesso = {"ponto": _fracao(g["acesso"]), "variante_padrao": "principal", "margem": MARGEM["acesso"],
                  "variantes": {"principal": _variante(g["acesso_lo"], g["acesso_hi"], g["estado_acesso"])},
                  "lacuna_mapa": None if pd.isna(g["lacuna_mapa"]) else bool(g["lacuna_mapa"])}
        out.append({
            "id": g["cd_sipra"], "nome": _nome(g["nome"]), "uf": geo[g["cd_sipra"]], "municipio": str(g["municipio"]).strip(),
            "superintendencia": str(g["sr"]).strip(), "data_criacao": dc.iloc[i].date().isoformat(),
            "prazo_legal": prazo.iloc[i].date().isoformat(), "classe_legal": str(classe[i]),
            "fase": g["fase2"], "fase_rotulo": FASES.get(g["fase2"], f"Fase {g['fase2']}, sem definição publicada"),
            "capacidade": int(g["capacidade"]), "domicilios": int(g["dom"]), "pureza_minima": _fracao(g["pureza_min_media"]),
            "itens": {"agua": agua, "energia": energia, "acesso": acesso}, "ato_publicado": None,
        })
    out.sort(key=lambda x: (x["uf"], x["nome"], x["id"]))
    return out


def main(sipra, tabela, uf_geografica, saida):
    cad = pd.read_csv(sipra, dtype={"cd_sipra": str, "fase": str, "uf": str, "prefixo": str})
    ufgeo = pd.read_csv(uf_geografica, usecols=["cd_sipra", "uf"], dtype=str)
    unid = unidades(cad, pd.read_parquet(tabela), ufgeo)
    with open(saida, "w", encoding="utf-8") as f:
        f.write(json.dumps({"contrato_versao": CONTRATO_VERSAO, "unidades": unid}, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(unid)} projetos")


if __name__ == "__main__":
    main(*sys.argv[1:5])
