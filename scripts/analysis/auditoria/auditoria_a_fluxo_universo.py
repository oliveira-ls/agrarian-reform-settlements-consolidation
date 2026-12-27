"""Data audit of Article 3, part A: exclusion flow of the universe and coverage of the perimeter layer in the federal
agrarian reform modalities.

Applies, in the order of the code, the cuts of universo() in amostra/divisao_amostra.py (same constants) and counts the
projects that leave at each one, then checks that the final set equals the projects of the exploratory and
confirmatory split. Coverage is the share of projects of the public list with a perimeter in the layer, over the
federal agrarian reform modalities (prefix as written in the list, the convention of a_cobertura_por_prefixo.csv, and
also with the two projects written "PA." counted as PA, as universo() does) and over the quilombola modalities.

Usage: python3 auditoria_a_fluxo_universo.py SIPRA_PROJETOS.csv POR_ASSENTAMENTO.csv DIVISAO.csv OUT.json
"""
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "amostra"))
from divisao_amostra import FEDERAL_RA, SEM_LEGENDA, SO_PRONAF  # noqa: E402

# quilombola modalities of the list: titled territory (TQ), territory under recognition (RTQ, RTRQ) and the generic
# label QUILOMBOLA; PAQ is a federal settlement modality and stays in FEDERAL_RA
QUILOMBOLA = ["RTQ", "RTRQ", "TQ", "QUILOMBOLA"]


def cobertura(d):
    return {"projetos": int(len(d)), "com_perimetro": int(d.perimetro.sum()),
            "cobertura": round(float(d.perimetro.mean()), 4) if len(d) else None}


def main(sipra, por_ass, divisao, out):
    s = pd.read_csv(sipra, usecols=["cd_sipra", "prefixo", "forma_obtencao"])
    b = pd.read_csv(por_ass, usecols=["cd_sipra", "dom"])
    s["perimetro"] = s.cd_sipra.isin(set(b.cd_sipra))
    res = {"cobertura_modalidades_federais": cobertura(s[s.prefixo.isin(FEDERAL_RA)])}
    s["prefixo"] = s.prefixo.replace({"PA.": "PA"})
    res["cobertura_modalidades_federais_com_pa_ponto"] = cobertura(s[s.prefixo.isin(FEDERAL_RA)])
    res["cobertura_quilombola"] = {p: cobertura(s[s.prefixo == p]) for p in QUILOMBOLA}
    u = s.merge(b, on="cd_sipra")
    passos = [("lista", s), ("com_perimetro", u)]
    u = u[u.prefixo.isin(FEDERAL_RA) | u.cd_sipra.isin(SEM_LEGENDA)]
    passos.append(("modalidade_federal", u))
    u = u[u.forma_obtencao != "Reconhecimento"]
    passos.append(("obtencao_sem_reconhecimento", u))
    u = u[u.dom >= 10]
    passos.append(("ao_menos_10_domicilios", u))
    u = u[~u.cd_sipra.isin(SO_PRONAF)]
    passos.append(("universo", u))
    fluxo, ant = {}, None
    for nome, d in passos:
        n = int(d.cd_sipra.nunique())
        fluxo[nome] = {"projetos": n, "saem": None if ant is None else ant - n}
        ant = n
    res["fluxo"] = fluxo
    res["igual_a_divisao_amostra"] = set(u.cd_sipra) == set(pd.read_csv(divisao, usecols=["cd_sipra"]).cd_sipra)
    json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
