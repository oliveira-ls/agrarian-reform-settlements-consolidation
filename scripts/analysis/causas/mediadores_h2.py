#!/usr/bin/env python3
"""Estimates for the mediators of the area divergence hypothesis (H2), as fixed before running
(analise/causas_busca_completa.md, section 3.5).

First link (area divergence -> mediator): for each mediator (certification of the perimeter, titling, measured lots),
reference date (legal deadline, 2026-10-27) and treatment (divergence above 10%, absolute log area ratio), the five
adjustment forms of busca_completa.py and the formal sensitivity bounds of robustez_formal.py, with the same
classification rules. Primary family: deadline date, binary treatment, three mediators, with Holm on form 3.
Sensitivity: binary certification of the perimeter (share of at least 0.5). Second link (mediator -> registration out
of time): form 3 only, adjusted for the divergence and the place conditions, reported without classification.

Usage: python mediadores_h2.py UNIDADES.json CADASTRO.csv PERIMETROS.parquet RECORTE.csv MEDIADORES.csv OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from busca_completa import base, design, estima_caso, holm, ols  # noqa: E402
from robustez_formal import avalia  # noqa: E402

PLANO = "4fb351e195e6ba45bc5e9774bc53ed1dfd6fd7f3560f93009253b18f51261699"
MEDIADORES = ["cert_perimetro", "titulacao", "lotes_medidos"]
LUGAR = ["ano_criacao", "log_tamanho"]


def main(unidades, cadastro, perimetros, recorte, mediadores, saida):
    d = base(unidades, cadastro, perimetros, recorte)
    m = pd.read_csv(mediadores, dtype={"cd_sipra": str})
    resumo_med = json.load(open(Path(mediadores).with_suffix(".resumo.json"), encoding="utf-8"))
    primeira = pd.Timestamp(resumo_med["primeira_certificacao"])
    cols = [c for c in m.columns if c.startswith(tuple(MEDIADORES))]
    d = d.merge(m[["cd_sipra", "prazo_legal"] + cols], on="cd_sipra", how="left")
    for ref in ("prazo", "2026"):
        d[f"cert_perimetro_bin_{ref}"] = (d[f"cert_perimetro_{ref}"] >= 0.5).astype(float).where(d[f"cert_perimetro_{ref}"].notna())
    venc = d.classe != "antes_do_prazo"
    amostras = {"prazo": venc & (pd.to_datetime(d.prazo_legal) > primeira), "2026": venc}

    casos = []
    for ref in ("prazo", "2026"):
        for t, esc in (("divergencia_area", 1.0), ("log_razao_area", None)):
            for med in MEDIADORES:
                casos.append((f"H2m_{ref}", t, f"{med}_{ref}", amostras[ref], LUGAR, "uf", esc))
    sens = [(f"H2m_{ref}_sens", "divergencia_area", f"cert_perimetro_bin_{ref}", amostras[ref], LUGAR, "uf", 1.0)
            for ref in ("prazo", "2026")]

    res = []
    for caso in casos + sens:
        o = estima_caso(d, *caso)
        f = avalia(d, caso, o)
        o["classe_regra_antiga"], o["classe"] = o["classe"], f["classe"]
        o["limites_formais"] = f["referencias"]
        o["familia_principal"] = caso[0] == "H2m_prazo" and caso[1] == "divergencia_area"
        o["sinal_previsto"] = bool(o["f3_ef_ano_uf"]["efeito"] < 0)
        res.append(o)
        print(caso[0], caso[1], caso[2], o["n"], round(o["f3_ef_ano_uf"]["efeito"], 4), o["classe"], flush=True)

    princ = [o for o in res if o["familia_principal"]]
    rej = holm(princ)
    for i, o in enumerate(princ):
        o["holm_rejeita_f3"] = rej[i]

    segundo = []
    s0 = d[amostras["prazo"].fillna(False).values]
    for med in MEDIADORES:
        y = f"{med}_prazo"
        s = s0[[y, "registro_fora", "divergencia_area", "ano_criacao", "log_tamanho", "regiao", "uf", "sr"]].dropna().reset_index(drop=True)
        s = s[s.groupby("uf").uf.transform("size") >= 2].reset_index(drop=True)
        X = design(s, y, LUGAR + ["divergencia_area"], "uf", True)
        r = ols(s.registro_fora.to_numpy(float), X, "cluster", s.uf.to_numpy())
        b, se = float(r.params[y]), float(r.bse[y])
        segundo.append({"mediador": y, "n": len(s), "consolidados": int((s.registro_fora == 0).sum()),
                        "efeito_f3": b, "ic95": [b - 1.96 * se, b + 1.96 * se], "p": float(r.pvalues[y])})

    resumo = {"plano_sha256": PLANO, "primeira_certificacao": str(primeira.date()),
              "n_amostra_prazo": int(amostras["prazo"].sum()), "n_amostra_2026": int(amostras["2026"].sum()),
              "familia_principal": [{"mediador": o["resultado"], "n": o["n"], "efeito_f3": o["f3_ef_ano_uf"]["efeito"],
                                     "ic95_f3": o["f3_ef_ano_uf"]["ic95"], "media": o["media_resultado"], "classe": o["classe"],
                                     "holm": o["holm_rejeita_f3"], "sinal_previsto": o["sinal_previsto"]} for o in princ],
              "classes": pd.Series([o["classe"].split(":")[0] for o in res if not o["hipotese"].endswith("sens")]).value_counts().to_dict()}
    Path(saida).write_text(json.dumps({"resumo": resumo, "estimativas": res, "segundo_elo": segundo},
                                      ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(json.dumps(resumo, ensure_ascii=False, indent=1, default=float))
    print(json.dumps(segundo, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:7])
