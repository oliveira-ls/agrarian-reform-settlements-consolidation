"""Tests of agua.py with hand-built tracts: exact data, one confidential cell, several confidential cells and missing totals."""
import itertools
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agua as ag

BASE = dict.fromkeys(ag.AGUA, 0)


def test_sem_sigilo():
    c = {**BASE, "V00111": 70, "V00115": 20, "V00116": 10}
    assert ag.faixa_setor(100, c) == (0.2, 0.3)


def test_um_x_recuperado():
    c = {**BASE, "V00111": 70, "V00115": None, "V00116": 10}
    assert ag.faixa_setor(100, c) == (0.2, 0.3)


def test_varios_x_contra_enumeracao():
    c = {**BASE, "V00111": 90, "V00112": None, "V00115": None, "V00116": None, "V00117": None}
    total = 96
    x = [k for k, v in c.items() if v is None]
    los, his = [], []
    for vals in itertools.product((1, 2), repeat=len(x)):
        if sum(vals) != total - 90:
            continue
        d = dict(zip(x, vals))
        los.append((d["V00115"] + d["V00117"]) / total)
        his.append((d["V00115"] + d["V00117"] + d["V00116"]) / total)
    assert ag.faixa_setor(total, c) == (min(los), max(his))


def test_total_ausente():
    assert ag.faixa_setor(None, BASE) == (0.0, 1.0) and ag.faixa_setor(0, BASE) == (0.0, 1.0)
