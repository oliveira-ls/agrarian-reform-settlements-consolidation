"""Tests of nucleo.py against brute force on small cases. Run: python3 -m pytest -q test_nucleo.py"""
import numpy as np
import pytest

import nucleo as nu

RNG = np.random.default_rng(20261103)


def amostra_pesos(l, u, cortes=(), n=20000):
    """Feasible weights by rejection from the uniform simplex."""
    w = RNG.dirichlet(np.ones(3), n)
    ok = ((w >= l - 1e-12) & (w <= u + 1e-12)).all(1)
    for a, b in cortes:
        ok &= w[:, a] >= w[:, b]
    return w[ok]


def intervalos(n, largura=0.3):
    lo = RNG.random((n, 3)) * (1 - largura)
    hi = lo + RNG.random((n, 3)) * largura
    return lo, hi


# ---------- section 6

def test_mistura_contem_verdade():
    q, r, f = RNG.random(5000), RNG.random(5000), RNG.uniform(0.01, 1, 5000)
    lo, hi = nu.intervalo_mistura(f * q + (1 - f) * r, f)
    assert ((lo <= q + 1e-12) & (q <= hi + 1e-12)).all()


def test_mistura_casos_limite():
    lo, hi = nu.intervalo_mistura(np.array([0.3, 0.3]), np.array([1.0, 1e-9]))
    assert lo[0] == pytest.approx(0.3) and hi[0] == pytest.approx(0.3)
    assert lo[1] == pytest.approx(0.0) and hi[1] == pytest.approx(1.0)


def test_mistura_e_justa():
    """Both ends are attainable: q = lo with r = 1 or the cap, q = hi with r = 0 or the floor."""
    p, f = RNG.random(2000), RNG.uniform(0.05, 1, 2000)
    lo, hi = nu.intervalo_mistura(p, f)
    r_lo, r_hi = (p - f * lo) / (1 - f), (p - f * hi) / (1 - f)
    assert ((r_lo >= -1e-9) & (r_lo <= 1 + 1e-9) & (r_hi >= -1e-9) & (r_hi <= 1 + 1e-9)).all()


def test_agrega():
    v = nu.agrega(np.array([0.2, 0.6, 1.0]), np.array([1.0, 3.0, 2.0]), np.array([0, 0, 1]), 2)
    assert v == pytest.approx([0.5, 1.0])


# ---------- section 8

def test_pesos_somam_um():
    X = RNG.random((300, 3))
    for w in (nu.pesos_iguais(), nu.pesos_critic(X), nu.pesos_ahp_gaussiano(X)):
        assert w.sum() == pytest.approx(1) and (w >= 0).all()


def test_critic_formula_direta():
    X = RNG.random((50, 3))
    Z = (X - X.min(0)) / (X.max(0) - X.min(0))
    r = np.corrcoef(Z.T)
    c = np.array([Z[:, k].std() * sum(1 - r[k, j] for j in range(3)) for k in range(3)])
    assert nu.pesos_critic(X) == pytest.approx(c / c.sum())


@pytest.mark.parametrize("cortes", [(), ((0, 1),), ((2, 0),), ((0, 1), (1, 2))])
def test_vertices_cobrem_conjunto(cortes):
    M = RNG.dirichlet(np.ones(3), 3)
    l, u = M.min(0), M.max(0)
    V = nu.vertices(l, u, cortes)
    W = amostra_pesos(l, u, cortes)
    if not len(W):
        return
    assert len(V)
    assert (V.sum(1) == pytest.approx(1)) and ((V >= l - 1e-9) & (V <= u + 1e-9)).all()
    for _ in range(20):
        c = RNG.normal(size=3)
        assert (W @ c).max() <= (V @ c).max() + 1e-9
        assert (W @ c).max() >= (V @ c).max() - 0.05


def test_vertices_ponto_unico():
    w = np.array([0.5, 0.3, 0.2])
    assert nu.vertices(w, w) == pytest.approx(w[None, :])


# ---------- section 9

@pytest.mark.parametrize("semente", range(5))
def test_classificacao_contra_forca_bruta(semente):
    rng = np.random.default_rng(semente)
    n, K = 14, 3
    lo = rng.random((n, 3)) * 0.7
    hi = lo + rng.random((n, 3)) * 0.3
    M = rng.dirichlet(np.ones(3), 3)
    l, u = M.min(0), M.max(0)
    V = nu.vertices(l, u)
    st = nu.classificar(lo, hi, V, K)
    W = amostra_pesos(l, u, n=4000)[:300]
    for w in W:
        for _ in range(20):
            x = lo + rng.random((n, 3)) * (hi - lo)
            s = x @ w
            top = set(np.argsort(-s)[:K])
            for i in range(n):
                if st[i] == 1:
                    assert i in top
                if st[i] == -1:
                    assert i not in top


def test_classificacao_exata_nos_vertices():
    """'can beat' at the vertices is exactly the maximum over the weight set."""
    n = 10
    lo, hi = intervalos(n)
    M = RNG.dirichlet(np.ones(3), 3)
    V = nu.vertices(M.min(0), M.max(0))
    W = amostra_pesos(M.min(0), M.max(0))
    for j in range(n):
        for i in range(n):
            d_v = (V @ (hi[j] - lo[i])).max()
            d_w = (W @ (hi[j] - lo[i])).max()
            assert d_w <= d_v + 1e-12 and d_w >= d_v - 0.05


def test_pontos_sem_indecisao_com_pesos_fixos():
    mid = RNG.random((40, 3))
    st = nu.classificar(mid, mid, np.array([1 / 3] * 3), 8)
    assert (st != 0).all() and (st == 1).sum() == 8


def test_origem_categorias():
    lo, hi = intervalos(60)
    mid = (lo + hi) / 2
    conj = nu.conjunto_pesos(mid)
    g = np.repeat([0, 1], 30)
    o = nu.origem(lo, hi, mid, conj, g)
    ind = o["completo"] == 0
    assert (o["categoria"][ind] != "").all() and (o["categoria"][~ind] == "").all()
    # fixing weights or data can only shrink the indecision
    assert not ((o["completo"] != 0) & (o["pesos_fixos"] == 0)).any()
    assert not ((o["completo"] != 0) & (o["dados_fixos"] == 0)).any()


def test_juizo_nao_aumenta_indecisao():
    mid = RNG.random((120, 3)) ** 2
    conj = nu.conjunto_pesos(mid)
    g = np.repeat([0, 1, 2], 40)
    base, lista = nu.valor_juizos(mid, conj, g)
    assert all(x["indecididos_mediana"] <= base + 1e-12 for x in lista if x["indecididos_mediana"] is not None)
    trilha = nu.um_juizo_por_vez(mid, conj, g)
    meds = [base] + [t["indecididos_mediana"] for t in trilha]
    assert all(b <= a + 1e-12 for a, b in zip(meds, meds[1:]))


# ---------- section 11

def status_1d(a, b, K):
    return nu.classificar(np.c_[a, a, a], np.c_[b, b, b], np.array([1 / 3] * 3), K)


@pytest.mark.parametrize("semente", range(6))
def test_grupo1d_igual_classificacao(semente):
    rng = np.random.default_rng(semente)
    a = rng.random(30)
    b = a + rng.random(30) * 0.4
    b[:5] = a[:5]
    gr = nu.Grupo1D(a, b, 6)
    assert (gr.status == status_1d(a, b, 6)).all()


@pytest.mark.parametrize("semente", range(6))
def test_pior_caso_contra_forca_bruta(semente):
    rng = np.random.default_rng(semente)
    n, K = 18, 4
    a = rng.random(n)
    b = a + rng.random(n) * 0.5
    gr = nu.Grupo1D(a, b, K)
    base = gr.status == 0
    for i in range(n):
        if b[i] - a[i] <= 1e-12:
            continue
        grade = np.unique(np.concatenate([np.linspace(a[i], b[i], 400), [x for x in np.r_[a, b] if a[i] <= x <= b[i]]]))
        forca = []
        for s in grade:
            a2, b2 = a.copy(), b.copy()
            a2[i] = b2[i] = s
            st = status_1d(a2, b2, K)
            assert not ((~base) & (st == 0)).any()
            forca.append(int((base & (st != 0)).sum()))
            assert gr.resolvidos(i, np.array([s]))[0] == forca[-1]
        assert gr.pior_caso(i)[0] == min(forca)


def test_vistorias_respeitam_teto_e_reduzem():
    n = 120
    a = RNG.random(n)
    b = a + RNG.random(n) * 0.3
    g = np.repeat([0, 1, 2], 40)
    custo = RNG.integers(5, 60, n).astype(float)
    verdade = a + RNG.random(n) * (b - a)
    for regra in ("valor", "metodologica"):
        for obs in (None, verdade):
            r = nu.vistorias(a, b, g, custo, 400, regra=regra, observado=obs, criterio="pior" if obs is None else "esperado")
            assert r["formularios"] <= 400 and r["indecididos_fim"] <= r["indecididos_inicio"]
            assert len(set(r["ordem"])) == len(r["ordem"])


def test_regra_contagem_tamanho_e_semente():
    mid = RNG.random((90, 3))
    g = np.repeat([0, 1, 2], 30)
    d1, d2 = nu.regra_contagem(mid, g), nu.regra_contagem(mid, g)
    assert (d1 == d2).all() and all(d1[g == k].sum() == 6 for k in range(3))


@pytest.mark.parametrize("semente", range(4))
def test_esperado_contra_media_numerica(semente):
    rng = np.random.default_rng(100 + semente)
    n, K = 20, 4
    a = rng.random(n)
    b = a + rng.random(n) * 0.5
    gr = nu.Grupo1D(a, b, K)
    for i in range(n):
        if b[i] - a[i] <= 1e-12:
            continue
        s = a[i] + (np.arange(20000) + 0.5) / 20000 * (b[i] - a[i])
        assert gr.esperado(i) == pytest.approx(gr.resolvidos(i, s).mean(), abs=2e-3)
        assert gr.esperado(i) >= gr.pior_caso(i)[0] - 1e-12


def test_esperado_exige_observados():
    with pytest.raises(ValueError):
        nu.vistorias(np.zeros(3), np.ones(3), np.zeros(3, int), np.ones(3), 2)


def test_medidas_h2_h3():
    st = np.array([1, -1, 0, -1])
    assert nu.medida_h3(st, np.array([True, True, False, True])) == pytest.approx(2 / 3)
    assert nu.margem_h2({"indecididos_inicio": 20, "indecididos_fim": 10}, {"indecididos_inicio": 20, "indecididos_fim": 15}) == pytest.approx(0.25)
