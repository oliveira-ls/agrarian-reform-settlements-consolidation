#!/usr/bin/env python3
"""Diagnostic after the fact, not in the plan (articles/artigo_03_tipologia_indice_modelagem/analise/causas_busca_completa.md):
does the linear OLS association of entry time with electricity deprivation survive flexible adjustment? Same sample
as hte_energia.py, OLS with HC1 errors under four adjustment forms.

Usage: python diag_energia_forma.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv
"""
import sys
import numpy as np
import pandas as pd
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from hte_energia import amostra
from curva_especificacoes import ols
s, X, W = amostra(*sys.argv[1:5])
y, t = s.energia_ponto.to_numpy(float), s.tempo_entrada.to_numpy(float)
reg = pd.get_dummies(s.regiao, drop_first=True).astype(float)
def run(nome, cols):
    b, se = ols(y, t, np.column_stack(cols))
    print(f"{nome:55s} {b*100:+.3f} pp/ano  IC [{(b-1.96*se)*100:+.3f}, {(b+1.96*se)*100:+.3f}]")
base = [s.ano_criacao.to_numpy(float), s.log_tamanho.to_numpy(float), *reg.T.to_numpy()]
run("linear: ano, log capacidade, regiao", base)
run("linear + log distancia", base + [s.log_dist.to_numpy(float)])
ano_fe = pd.get_dummies(s.ano_criacao.astype(int), drop_first=True).astype(float).T.to_numpy()
run("efeito fixo de ano de criacao + log capacidade + regiao", [s.log_tamanho.to_numpy(float), *reg.T.to_numpy(), *ano_fe])
uf_fe = pd.get_dummies(s.uf, drop_first=True).astype(float).T.to_numpy()
run("efeito fixo de ano + UF + log capacidade + log distancia", [s.log_tamanho.to_numpy(float), s.log_dist.to_numpy(float), *ano_fe, *uf_fe])
