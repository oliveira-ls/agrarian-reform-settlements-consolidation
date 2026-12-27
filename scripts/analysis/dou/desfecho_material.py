"""Exploratory comparison of material outcomes between projects with and without a linked consolidation act.

Plan registered in exploratoria_desfecho_material.md before any computation. Units: projects past the deadline by
1 June 2017. Treatment: linked consolidation act (deviation links, registered links as sensitivity). Outcome: at least
one item not provided, water under the pre-registered rule and access with map gaps undetermined. Adjusted association
by DoWhy backdoor linear regression with the refutations of causas/estima.py, and a stratified permutation test of
independence when the adjusted interval contains zero.

Usage: python3 desfecho_material.py ligacoes DOU_DIR VEREDICTOS.csv LIGACOES.json   (system Python, link sets)
       python desfecho_material.py LIGACOES.json UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv OUT.json   (causalAI venv)
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
for _c in (AQUI.parent / "causas", AQUI.parents[1] / "causas"):  # front repository and local layout
    if _c.is_dir():
        sys.path.insert(0, str(_c))
try:
    from estima import dados, dummies, estimar  # noqa: E402
except ImportError:  # link sets are computed with the system Python, without DoWhy
    dados = dummies = estimar = None

SEMENTE, B = 20261128, 10_000


def wilson(k, n, z=1.959964):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


def newcombe(k1, n1, k2, n2):
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    p1, p2 = k1 / n1, k2 / n2
    d = p1 - p2
    return d, d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2), d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)


def ligados_calcular(dou, veredictos):
    import recuperacao_desvio as rd
    est = pd.read_parquet(f"{dou}/estreita/regra_estreita.parquet")
    lig = pd.read_parquet(f"{dou}/estreita/ligacoes.parquet")
    ok = lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(rd.SUSPEITAS)][["linha_parquet", "cd_sipra", "efeito"]]
    v = pd.read_csv(veredictos, dtype={"cd_sipra": str})
    efeito = est.set_index("linha_parquet").efeito
    novos = v[v.veredicto == "Ligar"].assign(efeito=lambda x: efeito.loc[x.linha_parquet].values)[["linha_parquet", "cd_sipra", "efeito"]]
    cons = lambda x: set(x[x.efeito == "consolidacao"].cd_sipra)
    return cons(ok), cons(pd.concat([ok, novos]))


def ligados(arquivo):
    j = json.load(open(arquivo, encoding="utf-8"))
    return set(j["registrado"]), set(j["desvio"])


def permutacao(df, t, y, estratos, rng):
    obs = df.groupby(t)[y].mean().diff().iloc[-1]
    grupos = [g.index.to_numpy() for _, g in df.groupby(estratos)]
    tv, yv = df[t].to_numpy().copy(), df[y].to_numpy()
    cont = 0
    for _ in range(B):
        for ix in grupos:
            tv[ix] = rng.permutation(tv[ix])
        d = yv[tv == 1].mean() - yv[tv == 0].mean()
        cont += abs(d) >= abs(obs) - 1e-12
    return float(obs), (cont + 1) / (B + 1)


def main(ligacoes, unidades, cadastro, perimetros, recorte, out):
    rng = np.random.default_rng(SEMENTE)
    u = json.load(open(unidades, encoding="utf-8"))["unidades"]
    reg_agua = {x["id"]: x["itens"]["agua"]["variantes"]["pre_registrada"]["estado"] == "nao_atendido" for x in u}
    d = dados(unidades, cadastro, perimetros, recorte)
    d = d[d.classe == "vencido_ate_2017"].copy().reset_index(drop=True)
    d["agua_reg_na"] = d.cd_sipra.map(reg_agua)
    d["falta_principal"] = (d.agua_reg_na | d.energia_na | (d.acesso_na & ~d.lacuna)).astype(float)
    d["falta_lacuna"] = (d.agua_reg_na | d.energia_na | d.acesso_na).astype(float)
    d["falta_vacancia"] = (d.agua_na | d.energia_na | (d.acesso_na & ~d.lacuna)).astype(float)
    for c in ("agua_reg_na", "energia_na"):
        d[c + "_f"] = d[c].astype(float)
    d["acesso_na_f"] = (d.acesso_na & ~d.lacuna).astype(float)
    reg_set, desv_set = ligados(ligacoes)
    d["ato_desvio"] = d.cd_sipra.isin(desv_set).astype(float)
    d["ato_registrado"] = d.cd_sipra.isin(reg_set).astype(float)
    regd = dummies(d, "regiao", "reg")
    base = pd.concat([d, regd], axis=1)
    lugar = ["ano_criacao", "log_tamanho"] + list(regd.columns)

    res = {"projetos": int(len(d)), "com_ato_desvio": int(d.ato_desvio.sum()), "com_ato_registrado": int(d.ato_registrado.sum()), "bruto": {}, "ajustado": []}
    for t in ("ato_desvio", "ato_registrado"):
        for y in ("falta_principal", "falta_lacuna", "falta_vacancia", "agua_reg_na_f", "energia_na_f", "acesso_na_f"):
            a, b = d[d[t] == 1][y], d[d[t] == 0][y]
            diff, lo, hi = newcombe(int(a.sum()), len(a), int(b.sum()), len(b))
            res["bruto"][f"{t}|{y}"] = {"com_ato": [int(a.sum()), len(a)], "sem_ato": [int(b.sum()), len(b)],
                                        "diferenca": round(diff, 4), "newcombe95": [round(lo, 4), round(hi, 4)]}
    res["ajustado"].append(estimar(base, "ato_desvio", "falta_principal", lugar, "ato (desvio) e falta de ao menos um item"))
    res["ajustado"].append(estimar(base, "ato_registrado", "falta_principal", lugar, "ato (regra registrada) e falta de ao menos um item"))
    res["ajustado"].append(estimar(base, "ato_desvio", "falta_principal", lugar + ["d_cidade_km"], "ato (desvio), com a distância à cidade"))
    res["ajustado"].append(estimar(base, "ato_desvio", "falta_lacuna", lugar, "ato (desvio), lacuna do mapa como não atendido"))
    for y in ("agua_reg_na_f", "energia_na_f", "acesso_na_f"):
        res["ajustado"].append(estimar(base, "ato_desvio", y, lugar, f"ato (desvio), só {y.split('_')[0]}"))
    principal = res["ajustado"][0]
    if principal["ic95"] and principal["ic95"][0] * principal["ic95"][1] <= 0:
        p = base[["ato_desvio", "falta_principal", "ano_criacao", "regiao"]].dropna().reset_index(drop=True)
        p["decada"] = (p.ano_criacao // 10) * 10
        obs, pv = permutacao(p, "ato_desvio", "falta_principal", ["decada", "regiao"], rng)
        res["independencia_permutacao"] = {"diferenca_observada": round(obs, 4), "p_valor": round(pv, 4), "sorteios": B,
                                           "estratos": "década de criação e região"}
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in res.items() if k != "ajustado"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "ligacoes":
        r, dv = ligados_calcular(sys.argv[2], sys.argv[3])
        Path(sys.argv[4]).write_text(json.dumps({"registrado": sorted(r), "desvio": sorted(dv)}), encoding="utf-8")
    else:
        main(*sys.argv[1:7])
