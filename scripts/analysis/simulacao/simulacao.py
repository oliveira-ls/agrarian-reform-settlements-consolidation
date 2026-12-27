"""Simulation study of section 13 of the Article 3 protocol: the procedure of sections 6 to 11 on artificial settlements
built on the real structure (settlements, Superintendencies, capacities, sector pieces and sector purity from the
structure audit), with drawn indicators. No deprivation variable of the real data is read.

Scenarios: 'concentrada', where one latent factor drives the three dimensions and settlements fall in a clearly
deprived and a clearly served group, and 'espalhada', with independent dimensions spread around the middle. The method
should report much less indecision in the first. Every replicate also checks that the intervals contain the truth and
that no safe settlement contradicts the true ranking.

Usage: python3 simulacao.py AUDIT_OUTPUT_DIR OUT_JSON [REPLICAS] [SORTEIOS]
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

import nucleo as nu

MODALIDADES = {"PA", "PAE", "PDS", "RESEX", "RDS", "FLONA", "FLOE", "PAF", "PIC", "PAC"}
MIN_DOM, TETO, FRACAO, SIGMA_FORA, LARG_ENDERECO = 10, 4393, 0.20, 0.15, 0.05
CENARIOS = ("concentrada", "espalhada")


def estrutura(saida):
    s = Path(saida)
    a = pd.read_csv(s / "a_sipra_projetos.csv", usecols=["cd_sipra", "prefixo", "forma_obtencao", "sr", "capacidade"])
    b = pd.read_csv(s / "b_por_assentamento_malha.csv", usecols=["cd_sipra", "dom"])
    u = b.merge(a, on="cd_sipra")
    u = u[u.prefixo.isin(MODALIDADES) & (u.forma_obtencao != "Reconhecimento") & (u.dom >= MIN_DOM)].reset_index(drop=True)
    # rows sorted by project and tract, so the seeded draws do not depend on the row order of the files
    partes = pd.concat(pd.read_parquet(p, columns=["cd_sipra", "setor", "dom"]) for p in sorted((s / "b_partes_malha").glob("*_assent_setor.parquet"))).sort_values(["cd_sipra", "setor"], kind="stable", ignore_index=True)
    partes = partes[partes.cd_sipra.isin(u.cd_sipra) & (partes.dom > 0)]
    pur = pd.read_parquet(s / "b_por_setor_malha.parquet", columns=["setor", "pureza"])
    partes = partes.merge(pur, on="setor", how="left")
    partes["pureza"] = partes.pureza.fillna(1.0).clip(1e-6, 1.0)
    pos = pd.Series(np.arange(len(u)), index=u.cd_sipra)
    setores = pd.Series(np.arange(partes.setor.nunique()), index=partes.setor.unique())
    return {"assent": pos[partes.cd_sipra].to_numpy(), "setor": setores[partes.setor].to_numpy(),
            "dom": partes.dom.to_numpy(float), "pureza_setor": partes.groupby("setor").pureza.first()[setores.index].to_numpy(),
            "grupos": pd.factorize(u.sr)[0], "custo": u.capacidade.to_numpy(float), "n": len(u), "n_setores": len(setores)}


def verdades(cenario, n, rng):
    if cenario == "concentrada":
        grupo = rng.random(n) < 0.2
        base = np.where(grupo, rng.beta(6, 2, n), rng.beta(1.5, 6, n))
        return np.clip(base[:, None] + rng.normal(0, 0.08, (n, 3)), 0, 1)
    return rng.beta(2, 2, (n, 3))


def gera(E, cenario, rng):
    n, ns = E["n"], E["n_setores"]
    t = verdades(cenario, n, rng)
    # water: sector-level mixing. Inside households of a sector share the mean of their settlements' truth.
    q = nu.agrega(t[E["assent"], 0], E["dom"], E["setor"], ns)
    r = np.clip(q + rng.normal(0, SIGMA_FORA, ns), 0, 1)
    f = E["pureza_setor"]
    p = f * q + (1 - f) * r
    slo, shi = nu.intervalo_mistura(p, f)
    pedaco = E["setor"]
    agua = [nu.agrega(v[pedaco], E["dom"], E["assent"], n) for v in (slo, shi, p, q)]
    lo, hi, mid, verdade = (np.empty((n, 3)) for _ in range(4))
    lo[:, 0], hi[:, 0], mid[:, 0], verdade[:, 0] = agua
    # energy and access: address-level, interval from the distance bands around the measured value
    for k in (1, 2):
        verdade[:, k] = t[:, k]
        lo[:, k] = np.clip(t[:, k] - rng.random(n) * LARG_ENDERECO, 0, 1)
        hi[:, k] = np.clip(t[:, k] + rng.random(n) * LARG_ENDERECO, 0, 1)
        mid[:, k] = t[:, k]
    return lo, hi, mid, verdade


def confere_seguros(status, verdade, V, grupos, K_por, rng, n_pesos=40):
    """Violations of the safe statuses under the truth, at the vertices and at random weights of the set."""
    W = np.vstack([V, (rng.dirichlet(np.ones(len(V)), n_pesos) @ V)])
    erros = 0
    for g, K in K_por.items():
        m = np.flatnonzero(grupos == g)
        for w in W:
            top = np.zeros(len(m), bool)
            top[np.argsort(-(verdade[m] @ w), kind="stable")[:K]] = True
            erros += int(((status[m] == 1) & ~top).sum() + ((status[m] == -1) & top).sum())
    return erros


def replica(args):
    saida, cenario, semente, sorteios = args
    E = estrutura(saida)
    rng = np.random.default_rng(semente)
    lo, hi, mid, verdade = gera(E, cenario, rng)
    g = E["grupos"]
    K_por = {k: nu.tamanho_conjunto(int((g == k).sum()), FRACAO) for k in np.unique(g)}
    conj = nu.conjunto_pesos(mid)
    o = nu.origem(lo, hi, mid, conj, g, FRACAO)
    base_h1, juizos = nu.valor_juizos(mid, conj, g, FRACAO)
    trilha = nu.um_juizo_por_vez(mid, conj, g, FRACAO)
    corte_met = nu.corte_metodologico(conj)
    Vmet = nu.vertices(conj["l"], conj["u"], [corte_met])
    h1_met = nu.fracao_indecidida(nu.classificar_grupos(mid, mid, Vmet, g, FRACAO), g)[0]
    c0 = conj["centro"]
    a, b, cm, sv = lo @ c0, hi @ c0, mid @ c0, verdade @ c0
    h2_base = nu.fracao_indecidida(o["pesos_fixos"], g)[0]
    resultados = {}
    for nome, obs in [("verdade", sv)] + [(f"sorteio{d}", nu.sorteia_observados(a, b, semente * 100 + d)) for d in range(sorteios)]:
        rv = nu.vistorias(a, b, g, E["custo"], TETO, FRACAO, "valor", obs, cm)
        rm = nu.vistorias(a, b, g, E["custo"], TETO, FRACAO, "metodologica", obs, cm)
        resultados[nome] = {"margem_h2": nu.margem_h2(rv, rm),
                            "h2_valor": nu.fracao_indecidida(rv["status"], g)[0],
                            "h2_metodologica": nu.fracao_indecidida(rm["status"], g)[0],
                            "vistorias_valor": len(rv["ordem"]), "vistorias_metodologica": len(rm["ordem"]),
                            "formularios_valor": rv["formularios"], "parou_sem_ganho": rv["parou_sem_ganho"],
                            "erros_seguros": confere_seguros(rv["status"], verdade, c0[None, :], g, K_por, rng, 0)}
    pior = nu.vistorias(a, b, g, E["custo"], TETO, FRACAO, "valor", None, cm, criterio="pior")
    contagem = nu.regra_contagem(mid, g, FRACAO)
    sorteios_r = [v for k, v in resultados.items() if k != "verdade"]
    return {
        "cenario": cenario, "semente": semente, "n": E["n"],
        "verdade_no_intervalo": bool(((lo <= verdade + 1e-9) & (verdade <= hi + 1e-9)).all()),
        "erros_seguros": confere_seguros(o["completo"], verdade, conj["vertices"], g, K_por, rng),
        "pesos": {k: v.round(4).tolist() for k, v in conj["vetores"].items()},
        "indecididos_completo": nu.fracao_indecidida(o["completo"], g)[0],
        "categorias": {c: int((o["categoria"] == c).sum()) for c in ("normativa", "informacional", "qualquer_uma", "conjunta")},
        "h1_base": base_h1, "h1_melhor_juizo": juizos[0]["indecididos_mediana"], "h1_corte": list(juizos[0]["corte"]),
        "h1_metodologico": h1_met, "h1_um_por_vez": [t["indecididos_mediana"] for t in trilha],
        "h2_base": h2_base, "h2_verdade": resultados["verdade"],
        "h2_sorteios_media": {k: float(np.mean([r[k] for r in sorteios_r])) for k in ("margem_h2", "h2_valor", "h2_metodologica", "vistorias_valor")},
        "h2_pior_caso": {"vistorias": len(pior["ordem"]), "formularios": pior["formularios"], "parou_sem_ganho": pior["parou_sem_ganho"],
                         "h2": nu.fracao_indecidida(pior["status"], g)[0]},
        "h3": nu.medida_h3(o["completo"], contagem),
    }


def main(saida, out, replicas=10, sorteios=5):
    tarefas = [(saida, c, 1000 * (i + 1) + j, int(sorteios)) for i, c in enumerate(CENARIOS) for j in range(int(replicas))]
    with ProcessPoolExecutor() as ex:
        res = list(ex.map(replica, tarefas))
    resumo = {}
    for c in CENARIOS:
        rs = [r for r in res if r["cenario"] == c]
        med = lambda f: float(np.median([f(r) for r in rs]))
        resumo[c] = {"replicas": len(rs), "verdade_sempre_no_intervalo": all(r["verdade_no_intervalo"] for r in rs),
                     "erros_seguros_total": sum(r["erros_seguros"] + r["h2_verdade"]["erros_seguros"] for r in rs),
                     "indecididos_completo": med(lambda r: r["indecididos_completo"]),
                     "h1_base": med(lambda r: r["h1_base"]), "h1_melhor_juizo": med(lambda r: r["h1_melhor_juizo"]),
                     "h1_metodologico": med(lambda r: r["h1_metodologico"]),
                     "h2_base": med(lambda r: r["h2_base"]), "h2_valor_verdade": med(lambda r: r["h2_verdade"]["h2_valor"]),
                     "h2_met_verdade": med(lambda r: r["h2_verdade"]["h2_metodologica"]),
                     "margem_h2_verdade": med(lambda r: r["h2_verdade"]["margem_h2"]),
                     "margem_h2_sorteios": med(lambda r: r["h2_sorteios_media"]["margem_h2"]),
                     "vistorias_valor": med(lambda r: r["h2_verdade"]["vistorias_valor"]),
                     "pior_caso_vistorias": med(lambda r: r["h2_pior_caso"]["vistorias"]),
                     "h3": med(lambda r: r["h3"])}
    json.dump({"resumo": resumo, "replicas": res}, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(resumo, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
