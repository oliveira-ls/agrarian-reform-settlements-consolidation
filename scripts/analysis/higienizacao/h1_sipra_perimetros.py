"""Gate 5 of Article 3 protocol 2.1, part 1: column-by-column quality checks of the SIPRA list and the INCRA perimeters.

Reports quality metrics only. No infrastructure variable is read, and no phase, class or deprivation figure is broken
down by regional office, so nothing here anticipates a result. Every metric feeds a written rule in
regras_higienizacao.md.

Usage: python3 h1_sipra_perimetros.py DADOS_BRUTOS OUT_DIR
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

AREA_CRS = "ESRI:102033"
CODIGO = re.compile(r"^[A-Z]{2}\d{7}$")
DATA_RELACAO = pd.Timestamp("2026-03-06")
FASES_DICIONARIO = {0, 1, 2, 3, 4, 5, 6}
CAMPOS = ["cd_sipra", "nome", "municipio", "area_ha", "familias", "capacidade", "fase", "tipo_ato", "numero_ato",
          "data_criacao", "forma_obtencao", "data_obtencao"]


def numero_br(s):
    s = str(s).strip()
    return float(s.replace(".", "").replace(",", ".")) if s else np.nan


def ler_sipra(path):
    linhas, sr = [], None
    for r in pq.read_table(path).to_pylist():
        t = r["texto"] or ""
        if t.startswith("Superintendência Regional:"):
            sr = t.split(";")[0].replace("Superintendência Regional:", "").strip()
            continue
        c = [x.strip() for x in t.split(";")]
        if c and CODIGO.match(c[0]):
            linhas.append(dict(zip(CAMPOS, c[:12]), sr=sr))
    s = pd.DataFrame(linhas)
    s["area_ha"] = s.area_ha.map(numero_br)
    for col in ("familias", "capacidade", "fase"):
        s[col] = pd.to_numeric(s[col], errors="coerce")
    for col in ("data_criacao", "data_obtencao"):
        s[col + "_dt"] = pd.to_datetime(s[col], format="%d/%m/%Y", errors="coerce")
    return s


def conta(mask):
    return int(mask.sum())


def main(brutos, saida):
    brutos, saida = Path(brutos), Path(saida)
    saida.mkdir(parents=True, exist_ok=True)
    s = ler_sipra(brutos / "incra_sipra" / "incra_relacao_projetos_assentamento_2026-03-06.parquet")
    o = {"sipra": {"linhas": len(s), "codigos_unicos": int(s.cd_sipra.nunique()), "codigos_repetidos": conta(s.cd_sipra.duplicated())}}
    q = o["sipra"]
    for col in ("data_criacao", "data_obtencao"):
        dt = s[col + "_dt"]
        q[col] = {"vazia": conta(s[col] == ""), "nao_interpretavel": conta((s[col] != "") & dt.isna()),
                  "depois_da_relacao": conta(dt > DATA_RELACAO), "antes_de_1900": conta(dt < pd.Timestamp("1900-01-01")),
                  "minimo": str(dt.min().date()), "maximo": str(dt.max().date())}
    q["obtencao_depois_da_criacao"] = conta(s.data_obtencao_dt > s.data_criacao_dt)
    q["obtencao_mais_de_5_anos_depois_da_criacao"] = conta(s.data_obtencao_dt > s.data_criacao_dt + pd.DateOffset(years=5))
    q["fase"] = {"vazia_ou_invalida": conta(s.fase.isna()), "valores": {str(k): v for k, v in sorted(Counter(s.fase.dropna().astype(int)).items())},
                 "fora_do_dicionario": conta(~s.fase.isin(FASES_DICIONARIO))}
    q["capacidade"] = {"vazia": conta(s.capacidade.isna()), "zero": conta(s.capacidade == 0)}
    q["familias"] = {"vazia": conta(s.familias.isna()), "zero": conta(s.familias == 0), "acima_da_capacidade": conta(s.familias > s.capacidade)}
    q["area_ha"] = {"vazia": conta(s.area_ha.isna()), "zero": conta(s.area_ha == 0)}
    q["municipio_vazio"] = conta(s.municipio == "")
    q["tipo_ato"] = {"valores": dict(Counter(s.tipo_ato).most_common()), "dicionario_usa_siglas": ["DEC", "POR", "RES", "RET", "OUT"]}
    q["forma_obtencao_valores"] = dict(Counter(s.forma_obtencao).most_common())
    q["superintendencia_vazia"] = conta(s.sr.isna())

    g = gpd.read_parquet(brutos / "incra_perimetros" / "Assentamento_Brasil.parquet")
    p = {"crs": str(g.crs), "poligonos": len(g), "codigos_unicos": int(g.cd_sipra.nunique()),
         "codigo_fora_do_padrao": conta(~g.cd_sipra.astype(str).str.match(CODIGO)),
         "invalidas": conta(~g.geometry.is_valid), "vazias": conta(g.geometry.is_empty | g.geometry.isna()),
         "tipos": dict(Counter(g.geometry.geom_type))}
    g["wkb"] = g.geometry.apply(lambda x: x.wkb if x is not None else b"")
    p["poligonos_identicos_repetidos"] = conta(g.duplicated(["cd_sipra", "wkb"]))
    por = g.drop_duplicates(["cd_sipra", "wkb"]).groupby("cd_sipra").size()
    p["codigos_com_mais_de_um_poligono_distinto"] = int((por > 1).sum())
    ga = g.drop_duplicates(["cd_sipra", "wkb"]).to_crs(AREA_CRS)
    inval = ~ga.geometry.is_valid
    area_antes = ga.geometry[inval].area
    ga["geometry"] = ga.geometry.make_valid()
    p["make_valid_variacao_relativa_area"] = [round(float(a), 6) for a in ((ga.geometry[inval].area - area_antes) / area_antes).tolist()]
    u = ga[~ga.geometry.is_empty].dissolve("cd_sipra").reset_index()
    u["area_ha"] = u.geometry.area / 1e4
    i, j = u.sindex.query(u.geometry, predicate="intersects")
    pares = [(a, b) for a, b in zip(i, j) if a < b]
    inter = np.array([u.geometry[a].intersection(u.geometry[b]).area / 1e4 for a, b in pares])
    menor = np.array([min(u.area_ha[a], u.area_ha[b]) for a, b in pares])
    rel = inter / np.where(menor > 0, menor, np.nan)
    envolvidos = lambda m: len({u.cd_sipra[x] for (a, b), k in zip(pares, m) if k for x in (a, b)})
    p["sobreposicao_entre_projetos"] = {"pares_que_se_tocam": len(pares), "pares_acima_de_1_ha": int((inter > 1).sum()),
                                        "pares_acima_de_10pct_do_menor": int((rel > .10).sum()), "pares_acima_de_50pct_do_menor": int((rel > .50).sum()),
                                        "projetos_em_pares_acima_de_10pct": envolvidos(rel > .10), "projetos_em_pares_acima_de_50pct": envolvidos(rel > .50)}
    cod_s, cod_p = set(s.cd_sipra), set(u.cd_sipra)
    p["perimetro_sem_projeto_no_sipra"] = sorted(cod_p - cod_s)
    p["projetos_sipra_sem_perimetro"] = len(cod_s - cod_p)
    m = u.merge(s[["cd_sipra", "area_ha"]].rename(columns={"area_ha": "area_sipra"}), on="cd_sipra")
    r = (m.area_ha / m.area_sipra).replace([np.inf, -np.inf], np.nan)
    p["razao_area_perimetro_sipra"] = {"n": int(r.notna().sum()), "mediana": round(float(r.median()), 3),
                                       "fora_de_0_5_a_2": conta((r < .5) | (r > 2)), "fora_de_0_8_a_1_25": conta((r < .8) | (r > 1.25))}
    o["perimetros"] = p
    (saida / "h1_sipra_perimetros.json").write_text(json.dumps(o, ensure_ascii=False, indent=1, default=str))
    print(json.dumps(o, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main(*sys.argv[1:3])
