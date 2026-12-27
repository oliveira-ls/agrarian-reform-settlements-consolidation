#!/usr/bin/env python3
"""Data audit before any causal estimation: how much of each variable is signal and how much is filling, heaping,
impossible values or measurement that the article itself flags as uncertain.

Checks, per variable: missing and impossible values, default filling (obtaining date equal to creation date, round
dates), heaping, the share of projects whose outcome rests on an uncertain measure (water undetermined, access with a
map gap, electricity in the flagged distributor), and how the outcome and the treatment vary by region and by period.
Writes one JSON of aggregates.

Usage: python auditoria_sinal.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv OUT.json
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estima import dados  # noqa: E402


def q(s, ps=(5, 25, 50, 75, 95)):
    s = pd.Series(s).dropna()
    return [round(float(x), 3) for x in np.percentile(s, ps)] if len(s) else None


def main(unidades, cadastro, perimetros, recorte, out):
    d = dados(unidades, cadastro, perimetros, recorte)
    u = json.load(open(unidades, encoding="utf-8"))["unidades"]
    larg_agua = pd.Series({x["id"]: x["itens"]["agua"]["variantes"]["k1.48"]["hi"] - x["itens"]["agua"]["variantes"]["k1.48"]["lo"] for x in u})
    d["largura_agua"] = d.cd_sipra.map(larg_agua)
    obt = pd.to_datetime(d.data_obten, dayfirst=True, errors="coerce")
    cri = pd.to_datetime(d.data_criacao)
    r = {}
    t = d.tempo_entrada
    r["tempo_entrada"] = {
        "sem_data_obtencao": int(obt.isna().sum()),
        "negativo": int((t < 0).sum()),
        "exatamente_zero_dias": int((t == 0).sum()),
        "ate_30_dias": int(((t >= 0) & (t <= 30 / 365.25)).sum()),
        "obtencao_em_1_de_janeiro": int(((obt.dt.month == 1) & (obt.dt.day == 1)).sum()),
        "acima_de_20_anos": int((t > 20).sum()),
        "quantis_anos": q(t[t >= 0]),
        "mediana_por_forma": d.assign(t=t).groupby(d.merge(pd.read_parquet(perimetros, columns=["cd_sipra", "forma_obte"]).drop_duplicates("cd_sipra"), on="cd_sipra", how="left").forma_obte.values).t.median().round(2).dropna().sort_values().to_dict(),
        "mediana_por_decada_de_criacao": d.assign(t=t, dec=(cri.dt.year // 10 * 10)).groupby("dec").t.median().round(2).to_dict(),
    }
    a = pd.to_numeric(d.area_hecta.astype(str).str.replace(",", "."), errors="coerce")
    ac = pd.to_numeric(d.area_calc_.astype(str).str.replace(",", "."), errors="coerce")
    razao = ac / a.replace(0, np.nan)
    r["divergencia_area"] = {"sem_area": int((a.isna() | ac.isna()).sum()), "area_declarada_igual_calculada": int((a == ac).sum()),
                             "razao_quantis": q(razao), "acima_de_10pct": int((razao.sub(1).abs() > 0.10).sum()),
                             "acima_de_50pct": int((razao.sub(1).abs() > 0.50).sum()), "fator_dez_ou_mais": int(((razao > 9) | (razao < 0.11)).sum())}
    r["resultados"] = {
        "infra_nao_atendida_sem_lacuna": round(float(d.infra_na.mean()), 4),
        "infra_nao_atendida_com_lacuna": round(float(d.infra_na_lacuna.mean()), 4),
        "acesso_nao_atendido_que_e_lacuna": round(float((d.acesso_na & d.lacuna).sum() / max(1, d.acesso_na.sum())), 4),
        "agua_largura_quantis": q(d.largura_agua),
        "agua_intervalo_0_a_1": int((d.largura_agua >= 0.999).sum()),
        "registro_fora_entre_vencidos": round(float(d.loc[d.classe != "antes_do_prazo", "registro_fora"].mean()), 4),
        "infra_nao_atendida_por_regiao": d.groupby("regiao").infra_na.mean().round(3).to_dict(),
        "agua_nao_atendida_por_regiao": d.groupby("regiao").agua_na.mean().round(3).to_dict(),
        "tempo_entrada_mediano_por_regiao": d[d.tempo_entrada >= 0].groupby("regiao").tempo_entrada.median().round(2).to_dict(),
    }
    Path(out).write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(json.dumps(r, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:6])
