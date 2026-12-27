"""Unit tests of nucleo21 against the text of protocol 2.1 (sections 6, 7 and 9). Run with pytest."""
import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nucleo21 as nu


def test_limites_puro_e_vazio():
    lo, hi = nu.limites_mistura([0.3, 0.3], [1.0, 0.0])
    assert np.allclose([lo[0], hi[0]], [0.3, 0.3]) and np.allclose([lo[1], hi[1]], [0.0, 1.0])


def test_limites_contem_verdade():
    rng = np.random.default_rng(1)
    f, c, v = rng.uniform(0.01, 1, 5000), rng.uniform(0, 1, 5000), rng.uniform(0, 1, 5000)
    lo, hi = nu.limites_mistura(f * c + (1 - f) * v, f)
    assert np.all((lo <= c + 1e-12) & (c <= hi + 1e-12))


def test_pureza_vacancia():
    f_min, f_max = nu.pureza_vacancia([50, 50, 50], [100, 100, 100], [100, 80, np.nan])
    assert np.allclose(f_min, [0.5, 0.375, 0.5]) and np.allclose(f_max, [0.5, 0.625, 0.5])


def test_pureza_vacancia_k():
    # tract with 100 CNEFE dwellings, 70 occupied (30 vacant), project with 40 dwellings
    inf = nu.pureza_vacancia_k([40], [100], [70], np.inf)[0]
    assert np.isclose(inf, (40 - 30) / 70)
    # k = 1: same rate as the rest, v_p = 40 * 30 / 100 = 12
    assert np.isclose(nu.pureza_vacancia_k([40], [100], [70], 1.0)[0], (40 - 12) / 70)
    # project equal to the whole tract: no restriction
    assert np.isclose(nu.pureza_vacancia_k([100], [100], [70], 1.0)[0], 70 / 70)
    # larger k never gives a larger minimum purity
    f = [nu.pureza_vacancia_k([40], [100], [70], k)[0] for k in (0.5, 1, 1.5, 3, np.inf)]
    assert all(a >= b - 1e-12 for a, b in zip(f, f[1:]))


def test_uniao_igual_ao_f_min():
    rng = np.random.default_rng(2)
    p, f_min = rng.uniform(0, 1, 300), rng.uniform(0, 0.5, 300)
    f_max = f_min + rng.uniform(0, 0.5, 300)
    proj = rng.integers(0, 50, 300)
    lo, hi = nu.intervalo_projeto(proj, p, np.ones(300), f_min, f_max, 50)
    lo1, hi1 = nu.intervalo_projeto(proj, p, np.ones(300), f_min, f_min, 50)
    assert np.allclose(lo, lo1, equal_nan=True) and np.allclose(hi, hi1, equal_nan=True)


def test_estados_e_margem():
    e = nu.estados([0.6, 0.1, 0.1, 0.3], [0.9, 0.45, 0.35, 0.7], margem=0.10)
    assert list(e) == [2, 1, 0, 1]


def test_m0():
    assert nu.m0([[2, 0, 1], [0, 0, 0]]) == (1 / 6, 2 / 6)


def test_medidas_sem_incerteza():
    assert nu.medidas_binomial(0.6, 0.9, 10) == (0.0, 0.0) or nu.medidas_binomial(0.6, 0.9, 10)[0] < 1e-12
    assert nu.medidas_binomial(0.2, 0.2, 10) == (0.0, 0.0)


def test_medidas_nao_negativas_e_crescentes():
    a = [sum(nu.medidas_binomial(0.3, 0.8, n)) for n in (5, 10, 20, 40)]
    assert all(x >= -1e-12 for x in a) and all(b >= a_ - 1e-12 for a_, b in zip(a, a[1:]))


def test_mochila_forca_bruta():
    rng = np.random.default_rng(3)
    val = np.c_[np.zeros(6), rng.uniform(0, 1, (6, 3))]
    cus = np.c_[np.zeros(6, int), rng.integers(1, 8, (6, 3))]
    melhor = max(sum(val[i, j] for i, j in enumerate(s)) for s in itertools.product(range(4), repeat=6)
                 if sum(cus[i, j] for i, j in enumerate(s)) <= 15)
    assert abs(nu.mochila(val, cus, 15)[0] - melhor) < 1e-12
