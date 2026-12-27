"""Article 3, protocol 2.1, section 9: how much a field survey would cost to decide the water state.

For each project with the water state undetermined (main rule), the expected information gain (EIG, bits) and the
expected value of sample information with misaddressing loss (EVSI) of drawing n lots, n in 0, 5, 10, 20 or 40 (capped
at the families, i.e. the SIPRA capacity), with the uniform prior on the identified interval (the auxiliary model did
not pass its usage criterion) and binomial or hypergeometric likelihood (nucleo21). The cost is one form per lot plus a
fixed cost per visited project of 0 (main), 10 or 30 forms. The exact multiple-choice knapsack chooses one option per
project to maximize the sum EIG + EVSI under each ceiling (500, 1,000, 2,000 and 4,393 forms). Also reported, for each
ceiling, the expected number of projects whose state becomes decided, with decided meaning posterior probability of
majority deprivation of at least 0.9 or at most 0.1 (the threshold of the feasibility test of 03/11/2026), by legal
class and by Superintendencia.

Usage: python3 curvas_custo.py TABELA.parquet DIVISAO.csv SIPRA.csv OUT_DIR
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import betainc, betaln, gammaln
from scipy.stats import hypergeom

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portao7"))
import nucleo21 as nu

OPCOES, TETOS, FIXOS, LIMIAR = (0, 5, 10, 20, 40), (500, 1000, 2000, 4393), (0, 10, 30), 0.9


def decidido(lo, hi, n, N):
    """Expected probability that the posterior majority probability ends at least LIMIAR or at most 1 - LIMIAR."""
    if n == 0 or hi - lo <= 1e-12:
        return 0.0
    n = min(n, int(N)) if N else n
    if N and n > 0.1 * N:
        k0, k1 = int(np.ceil(lo * N - 1e-9)), int(np.floor(hi * N + 1e-9))
        if k1 < k0:
            return 0.0
        K = np.arange(k0, k1 + 1)
        y = np.arange(n + 1)
        L = hypergeom.pmf(y[:, None], int(N), K[None, :], n)
        py = L.mean(axis=1)
        post = np.where(py > 0, L[:, K >= 0.5 * N].sum(axis=1) / len(K) / np.where(py > 0, py, 1), 0)
    else:
        y = np.arange(n + 1)
        a, b = y + 1.0, n - y + 1.0
        i_lo, i_hi, i_m = betainc(a, b, lo), betainc(a, b, hi), betainc(a, b, min(max(lo, 0.5), hi))
        massa = i_hi - i_lo
        py = np.exp(gammaln(n + 1) - gammaln(y + 1) - gammaln(n - y + 1) + betaln(a, b)) * massa / (hi - lo)
        post = np.where(massa > 0, (i_hi - i_m) / np.where(massa > 0, massa, 1), 0) if hi > 0.5 else np.zeros(n + 1)
    return float(np.sum(py * ((post >= LIMIAR) | (post <= 1 - LIMIAR))))


def main(tabela, divisao, sipra, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t = pd.read_parquet(tabela).merge(pd.read_csv(divisao)[["cd_sipra", "sr"]], on="cd_sipra")
    t = t.merge(pd.read_csv(sipra, usecols=["cd_sipra", "capacidade", "data_criacao"]), on="cd_sipra")
    dc = pd.to_datetime(t.data_criacao, dayfirst=True) + pd.DateOffset(years=15)
    t["classe"] = np.where(dc <= pd.Timestamp(2017, 6, 1), "vencido_ate_2017", np.where(dc <= pd.Timestamp(2026, 11, 3), "vencido_depois_2017", "antes_do_prazo"))
    nd = t[t.estado_agua == 1].reset_index(drop=True)
    val, dec = np.zeros((len(nd), len(OPCOES))), np.zeros((len(nd), len(OPCOES)))
    eig, evsi = np.zeros_like(val), np.zeros_like(val)
    for i, r in enumerate(nd.itertuples()):
        for j, n in enumerate(OPCOES):
            e, v = nu.medidas(r.agua_lo, r.agua_hi, n, r.capacidade)
            eig[i, j], evsi[i, j], val[i, j] = e, v, e + v
            dec[i, j] = decidido(r.agua_lo, r.agua_hi, n, r.capacidade)
    p0 = np.where(nd.agua_hi <= 0.5, 0.0, (nd.agua_hi - np.maximum(nd.agua_lo, 0.5)) / np.maximum(nd.agua_hi - nd.agua_lo, 1e-12))
    res = {"projetos_nao_determinados": len(nd), "entropia_total_bits": float(nu._h2(p0).sum()),
           "risco_total": float(np.minimum(p0, 1 - p0).sum()), "curvas": []}
    lotes = np.minimum(np.array(OPCOES)[None, :], nd.capacidade.to_numpy()[:, None])
    por_grupo = []
    for fixo in FIXOS:
        custos = np.where(lotes > 0, lotes + fixo, 0)
        for teto in TETOS:
            _, sel = nu.mochila(val, custos, teto)
            k = np.arange(len(nd))
            linha = {"custo_fixo": fixo, "teto": teto, "eig_bits": float(eig[k, sel].sum()), "evsi": float(evsi[k, sel].sum()),
                     "projetos_visitados": int((sel > 0).sum()), "formularios": int(custos[k, sel].sum()), "decididos_esperados": float(dec[k, sel].sum())}
            res["curvas"].append(linha)
            if fixo == 0:
                g = nd.assign(eig=eig[k, sel], evsi=evsi[k, sel], dec=dec[k, sel], visitado=sel > 0)
                for chave in ("classe", "sr"):
                    a = g.groupby(chave).agg(projetos_nd=("cd_sipra", "size"), visitados=("visitado", "sum"), eig=("eig", "sum"),
                                             evsi=("evsi", "sum"), decididos=("dec", "sum")).reset_index().rename(columns={chave: "grupo"})
                    por_grupo.append(a.assign(teto=teto, dimensao=chave))
    pd.concat(por_grupo).round(3).to_csv(out / "curvas_por_grupo.csv", index=False)
    (out / "curvas_custo.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
