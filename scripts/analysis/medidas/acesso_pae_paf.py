"""Article 3: agro-extractive (PAE) and forest (PAF) settlement projects in the access measure.

The access item counts roads only, so a project whose access is by river reads as not provided. This script counts
the PAE and PAF projects of the universe, how many lie in the North, how many have access not provided and how many
of those are flagged as a possible gap of the road map. The modality is the prefix of the project name in the SIPRA
list, since the list has no modality field. A project without a name counts as "sem nome". The region is the one of the geographic state of each project.

Usage: python3 acesso_pae_paf.py TABELA_PROJETO.parquet SIPRA_PROJETOS.csv UF_GEOGRAFICA.csv OUT.json
"""
import json
import sys

import pandas as pd

MODALIDADES = ("PAE", "PAF")
NAO_ATENDIDO = 2  # item state code of medidas.py: 0 provided, 1 undetermined, 2 not provided


def main(tabela, sipra, uf_geo, out):
    t = pd.read_parquet(tabela, columns=["cd_sipra", "estado_acesso", "lacuna_mapa"])
    nome = pd.read_csv(sipra, usecols=["cd_sipra", "nome"], dtype=str)
    reg = pd.read_csv(uf_geo, usecols=["cd_sipra", "regiao"], dtype=str)
    t = t.merge(nome, on="cd_sipra", how="left", validate="1:1").merge(reg, on="cd_sipra", how="left", validate="1:1")
    t["modalidade"] = t.nome.str.split().str[0].fillna("sem nome")
    m = t.modalidade.isin(MODALIDADES)
    nao = t.estado_acesso.eq(NAO_ATENDIDO)
    lac = t.lacuna_mapa.fillna(False).astype(bool)
    r = {
        "regra": "modalidade pelo prefixo do nome do projeto no SIPRA (PAE ou PAF), regiao pela UF geografica",
        "universo": int(len(t)),
        "pae_paf": int(m.sum()),
        "pae_paf_norte": int((m & t.regiao.eq("N")).sum()),
        "nao_atendidos": int(nao.sum()),
        "nao_atendidos_lacuna_mapa": int((nao & lac).sum()),
        "pae_paf_nao_atendidos": int((m & nao).sum()),
        "pae_paf_nao_atendidos_lacuna_mapa": int((m & nao & lac).sum()),
        "por_modalidade_nao_atendidos": {k: int(v) for k, v in t[nao].modalidade.value_counts().items()},
    }
    with open(out, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(json.dumps({k: v for k, v in r.items() if k != "por_modalidade_nao_atendidos"}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:5])
