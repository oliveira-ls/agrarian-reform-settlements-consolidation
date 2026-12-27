"""Exact upper bound of the false negatives of the model reading, from the two blind audits (auditoria_falso_negativo.md).

For a population of N acts with n read by a person and x false negatives found, the exact one-sided 95% upper bound of
the number K of false negatives in the population is the largest K whose hypergeometric probability of x or fewer in
the sample is at least 0.05. The first audit is a simple random sample of 60 acts, bounded alone. The two audits
together are read by stratum (origin x period, as drawn by planilha_falso_negativo_confirmatoria.py), with no false
negative in any stratum: the bound is the largest total K for which the split of K among strata that is least likely to
be seen still leaves a probability of at least 0.05 of finding none. That probability is the product over strata of
C(N_h - K_h, n_h) / C(N_h, n_h), whose logarithm is concave in K_h, so the worst split is built by adding false
negatives one at a time to the stratum where the probability falls least. A false negative is a reader verdict of "Sim" (the act decides the consolidation or emancipation of a
named project).

Usage: python3 limite_falso_negativo.py POPULACAO_CSV CHAVE1_CSV VEREDICTOS1_CSV CHAVE2_CSV VEREDICTOS2_CSV SAIDA_JSON
"""
import csv
import json
import sys
from collections import Counter
from math import comb

NIVEL = 0.05


def prob_ate(x, N, K, n):
    """P(X <= x) for X hypergeometric: n draws without replacement from N items, K of them marked."""
    return sum(comb(K, i) * comb(N - K, n - i) for i in range(0, min(x, K, n) + 1)) / comb(N, n)


def limite(N, n, x):
    K = x
    while K < N and prob_ate(x, N, K + 1, n) >= NIVEL:
        K += 1
    return K


def limite_pior_divisao(estratos):
    """Largest total K whose least detectable split among strata (N_h, n_h) keeps P(no false negative) >= NIVEL."""
    k = [0] * len(estratos)
    prob, total = 1.0, 0
    while True:
        # probability factor of adding one more false negative to stratum h: (N_h - n_h - k_h) / (N_h - k_h)
        fatores = [(N - n - kh) / (N - kh) if kh < N - n else 0.0 for (N, n), kh in zip(estratos, k)]
        h = max(range(len(estratos)), key=lambda i: fatores[i])
        if prob * fatores[h] < NIVEL:
            return total
        prob *= fatores[h]
        k[h] += 1
        total += 1


def ler(chave, veredictos):
    vered = {r["id_amostra"]: r["veredicto_leitor"].strip() for r in csv.DictReader(open(veredictos, encoding="utf-8"))}
    return {int(r["linha_extracao"]): vered[r["id_amostra"]] for r in csv.DictReader(open(chave, encoding="utf-8"))}


def main(pop_csv, chave1, vered1, chave2, vered2, saida):
    pop = {int(r["linha_extracao"]): (r["estrato_orgao"], r["estrato_periodo"])
           for r in csv.DictReader(open(pop_csv, encoding="utf-8"))}
    a1, a2 = ler(chave1, vered1), ler(chave2, vered2)
    lidos = {**a1, **a2}
    if set(lidos) - set(pop) or set(a1) & set(a2):
        raise SystemExit("amostra fora da populacao ou ato repetido entre as amostras")
    N = len(pop)
    fn1 = sum(v == "Sim" for v in a1.values())
    estratos = {}
    tam = Counter(pop.values())
    for k in sorted(tam):
        n_h = sum(1 for i in lidos if pop[i] == k)
        x_h = sum(1 for i, v in lidos.items() if pop[i] == k and v == "Sim")
        estratos[f"{k[0]} {k[1]}"] = {"populacao": tam[k], "lidos": n_h, "falsos_negativos": x_h}
    fn = sum(e["falsos_negativos"] for e in estratos.values())
    if fn:
        raise SystemExit("falso negativo encontrado: o ato entra no conjunto de atos e o limite e refeito pelo registro")
    total = limite_pior_divisao([(e["populacao"], e["lidos"]) for e in estratos.values()])
    out = {
        "populacao": N,
        "primeira_amostra": {"lidos": len(a1), "falsos_negativos": fn1, "limite_95": limite(N, len(a1), fn1),
                             "fracao_limite": round(limite(N, len(a1), fn1) / N, 4)},
        "duas_amostras": {"lidos": len(lidos), "falsos_negativos": fn, "limite_95_pior_divisao": total, "fracao_limite": round(total / N, 4),
                          "limite_95_como_aleatoria_simples": limite(N, len(lidos), fn)},
        "estratos": estratos,
        "nivel": NIVEL,
    }
    with open(saida, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("populacao", "primeira_amostra", "duas_amostras")}, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:7])
