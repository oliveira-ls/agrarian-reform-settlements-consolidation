"""Gate 2 of Article 3: Krippendorff's alpha (nominal) for the human reading of the DOU acts.

Variables: the main answer (is it about the consolidation of a named project?) on every act with two or more answers,
and effect and form on the acts that two or more readers marked Sim. Alpha is computed among the four readers and,
as a second view, with the agent census as a fifth coder. Units with a single value add nothing to alpha, so the acts
read by one person enter only the view with the agent. The 95% interval resamples units (10,000 draws, seed SEMENTE);
when no unit disagrees, the exact one-sided 95% upper bound of the unit disagreement rate is reported as well.
The implementation is checked against the worked example of Krippendorff (2011), nominal alpha 0.743, and against the
`krippendorff` package.

Usage: python3 concordancia_krippendorff.py PLANILHA.xlsx LEITURA_DIR CENSO.jsonl OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from conferencia_leitura import EF, FO, LEITORES, Q, ler_planilha

SEMENTE, B = 20261123, 10_000


def alfa_nominal(dados):
    """dados: coders x units, None for missing. Krippendorff's alpha for nominal data from the coincidence matrix."""
    unidades = [[v for v in col if v is not None] for col in zip(*dados)]
    unidades = [u for u in unidades if len(u) >= 2]
    cats = sorted({v for u in unidades for v in u})
    ix = {c: k for k, c in enumerate(cats)}
    o = np.zeros((len(cats), len(cats)))
    for u in unidades:
        m = len(u)
        cont = np.bincount([ix[v] for v in u], minlength=len(cats)).astype(float)
        o += (np.outer(cont, cont) - np.diag(cont)) / (m - 1)
    n_c = o.sum(axis=1)
    n = n_c.sum()
    do = n - np.trace(o)
    de = (n * n - np.sum(n_c ** 2)) / (n - 1)
    return 1.0 if de == 0 else 1 - do / de, len(unidades)


def intervalo(dados, rng):
    cols = [c for c in zip(*dados) if sum(v is not None for v in c) >= 2]
    est = []
    for _ in range(B):
        amostra = [cols[i] for i in rng.integers(0, len(cols), len(cols))]
        a, _ = alfa_nominal([list(x) for x in zip(*amostra)])
        est.append(a)
    return [round(float(np.percentile(est, 2.5)), 3), round(float(np.percentile(est, 97.5)), 3)]


def checar():
    ex = [[1, 2, 3, 3, 2, 1, 4, 1, 2, None, None, None],
          [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, None, 3],
          [None, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, None],
          [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, None]]
    a, _ = alfa_nominal(ex)
    assert abs(a - 0.743) < 0.001, a
    import krippendorff
    ref = krippendorff.alpha(reliability_data=[[np.nan if v is None else v for v in r] for r in ex],
                             level_of_measurement="nominal")
    assert abs(a - ref) < 1e-9, (a, ref)


def matriz(h, col, ids, coders):
    t = h[h.ID.isin(ids)].pivot(index="ID", columns="leitor", values=col)
    t = t.reindex(columns=coders)
    return [[None if pd.isna(v) or v == "" else v for v in t[c]] for c in coders]


def medir(h, col, ids, coders, rng):
    d = matriz(h, col, ids, coders)
    a, n = alfa_nominal(d)
    unidades = [c for c in zip(*d) if sum(v is not None for v in c) >= 2]
    desacordo = sum(len({v for v in c if v is not None}) > 1 for c in unidades)
    out = {"alfa": round(a, 3), "unidades": n, "unidades_com_desacordo": desacordo, "ic95": intervalo(d, rng)}
    if desacordo == 0:
        out["limite_superior_95_taxa_desacordo"] = round(1 - 0.05 ** (1 / n), 3)
    return out


def pilotos(censo):
    """Pilot acts (agent census convention, Parquet row), excluded from every measure of the agent."""
    return set(pd.read_csv(Path(censo).parent / "piloto_lista.csv").linha_extracao)


def acordo(a, b):
    m = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    return round(float(np.mean([x == y for x, y in m])), 3), len(m)


def maquina_vs_humano(hh, ka, pil, rng, chave=None):
    """The agent against the human ceiling on the same acts, pilot acts left out. Common acts: alpha and agreement of
    every pair of readers (the ceiling) and of the agent with each reader. Single-reader acts: agent with the reader."""
    lp = dict(zip(ka.id_leitura, ka.linha_parquet))
    if chave is not None:
        lp = dict(zip(chave.id_leitura, chave.linha_parquet))
    fora = {i for i, l in lp.items() if l in pil}
    comuns = sorted(set(ka[ka.comum].id_leitura) - fora)
    unicos = sorted(set(hh[hh.leitor != "Agente"].groupby("ID").leitor.nunique().pipe(lambda s: s[s == 1]).index) - fora)
    out = {"atos_piloto_fora": sorted(fora & set(hh.ID))}
    for rot, col in (("resposta_principal", Q), ("efeito", EF), ("forma", FO)):
        base = hh if col == Q else hh[hh[Q] == "Sim"]
        d = dict(zip(LEITORES + ["Agente"], matriz(base, col, comuns, LEITORES + ["Agente"])))
        humanos = [(a, b) for k, a in enumerate(LEITORES) for b in LEITORES[k + 1:]]
        par = lambda a, b: {"alfa": round(alfa_nominal([d[a], d[b]])[0], 3), "acordo": acordo(d[a], d[b])[0],
                            "unidades": acordo(d[a], d[b])[1]}
        teto = [par(a, b) for a, b in humanos]
        agente = [par("Agente", l) for l in LEITORES]
        u = matriz(base, col, unicos, ["Agente"] + LEITORES)
        leitor_unico = [next((v for v in vals if v is not None), None) for vals in zip(*u[1:])]
        a_u, n_u = alfa_nominal([u[0], leitor_unico])
        out[rot] = {
            "comuns_humano_humano": {"alfa_medio": round(float(np.mean([p["alfa"] for p in teto])), 3),
                                     "acordo_medio": round(float(np.mean([p["acordo"] for p in teto])), 3),
                                     "unidades": teto[0]["unidades"]},
            "comuns_agente_humano": {"alfa_medio": round(float(np.mean([p["alfa"] for p in agente])), 3),
                                     "acordo_medio": round(float(np.mean([p["acordo"] for p in agente])), 3),
                                     "por_leitor": dict(zip(LEITORES, agente))},
            "leitor_unico_agente": {"alfa": round(a_u, 3), "acordo": acordo(u[0], leitor_unico)[0], "unidades": n_u,
                                    "ic95": intervalo([u[0], leitor_unico], rng)}}
    return out


def main(planilha, leitura_dir, censo, saida):
    checar()
    rng = np.random.default_rng(SEMENTE)
    h = ler_planilha(planilha)
    ka = pd.read_csv(Path(leitura_dir) / "chave_auditoria.csv")
    ke = pd.read_csv(Path(leitura_dir) / "chave_extras.csv")
    chave = pd.concat([ka[["id_leitura", "linha_parquet"]], ke[["id_leitura", "linha_parquet"]]])
    c = pd.DataFrame([json.loads(l) for l in open(censo, encoding="utf-8")]).rename(columns={"linha_extracao": "linha_parquet"})
    ag = chave.merge(c, on="linha_parquet").rename(columns={"id_leitura": "ID"})
    ag = ag.assign(leitor="Agente", **{Q: ag.decide_consolidacao.fillna(""),
                                       EF: ag.efeito.where(ag.decide_consolidacao == "Sim", ""),
                                       FO: ag.forma.where(ag.decide_consolidacao == "Sim", "")})
    hh = pd.concat([h, ag[["ID", "leitor", Q, EF, FO]]], ignore_index=True)
    todos = sorted(h.ID.unique())
    sim2 = h[h[Q] == "Sim"].groupby("ID").size()
    sim2 = sorted(sim2.index[sim2 >= 2])
    res = {"leitores": {}, "leitores_e_agente": {}}
    for nome, base, coders in (("leitores", h, LEITORES), ("leitores_e_agente", hh, LEITORES + ["Agente"])):
        res[nome]["resposta_principal"] = medir(base, Q, todos, coders, rng)
        for rot, col in (("efeito", EF), ("forma", FO)):
            res[nome][rot] = medir(base[base[Q] == "Sim"], col, sim2 if nome == "leitores" else todos, coders, rng)
    res["maquina_vs_humano"] = maquina_vs_humano(hh, ka, pilotos(censo), rng, chave)
    json.dump(res, open(saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
