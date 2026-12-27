"""Gate 2 of Article 3: check of the finished human reading against the plan registered on 04/11/2026
(desvio_leitura_agente.md, sections "Censo e auditoria" and "Leitores").

1. Agreement among the four readers on the 50 common acts: pairwise agreement and Cohen kappa, Fleiss kappa and
   Gwet AC1 for several raters, on the answer to "is it about the consolidation of a named project?".
2. Acts the article coordinator must resolve: common acts where the readers differ on that answer, or agree on Sim but
   differ on effect or form, and every Dúvida answer. Written to a review spreadsheet with a decision column.
3. Provisional error of the agent census against the human answer on the audit acts (the 3 pilot acts excluded),
   weighted by the inverse inclusion probability: precision and recall of Sim. Common acts count only where the
   human answer is already settled (all readers agree); the others wait for the coordinator.
4. Agent against the single reader on the acts without literal anchor (descriptive).

Usage: python3 conferencia_leitura.py PLANILHA.xlsx LEITURA_DIR CENSO.jsonl PILOTO_LISTA.csv OUT_DIR REVISAO.xlsx
"""
import itertools
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

LEITORES = ["Leitor 1", "Leitor 2", "Leitor 3", "Leitor 4"]  # readers by code; sheet names of the answers
Q, EF, FO, PR, OB, TX, ID_ = ("É sobre consolidação de projeto nomeado?", "Efeito", "Forma do ato", "Projetos nomeados",
                              "Observação", 'Texto do ato (completo, ou os trechos com "consolid" quando o ato é longo)',
                              "Identificação e ementa")
CATS = ["Sim", "Não", "Dúvida"]


def ler_planilha(path):
    out = []
    for leitor in LEITORES:
        d = pd.read_excel(path, sheet_name=leitor, dtype=str)
        d = d[d.ID.notna()].copy()
        d["leitor"] = leitor
        for c in (Q, EF, FO, PR, OB):
            d[c] = d[c].fillna("").str.strip()
        out.append(d)
    return pd.concat(out, ignore_index=True)


def cohen(a, b):
    a, b = np.asarray(a), np.asarray(b)
    po = np.mean(a == b)
    pe = sum(np.mean(a == k) * np.mean(b == k) for k in CATS)
    return po, (po - pe) / (1 - pe) if pe < 1 else float("nan")


def fleiss_gwet(matriz):
    """matriz: items x categories counts, same number of raters per item. Returns (Fleiss kappa, Gwet AC1)."""
    m = np.asarray(matriz, dtype=float)
    r = m.sum(axis=1)[0]
    pa = np.mean(((m * (m - 1)).sum(axis=1)) / (r * (r - 1)))
    pk = m.sum(axis=0) / m.sum()
    pe_f = np.sum(pk ** 2)
    q = m.shape[1]
    pe_g = np.sum(pk * (1 - pk)) / (q - 1)
    return (pa - pe_f) / (1 - pe_f), (pa - pe_g) / (1 - pe_g), pa


def main(planilha, leitura_dir, censo, piloto, out, revisao):
    leitura_dir, out = Path(leitura_dir), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    h = ler_planilha(planilha)
    ka = pd.read_csv(leitura_dir / "chave_auditoria.csv")
    ke = pd.read_csv(leitura_dir / "chave_extras.csv")
    chave = pd.concat([ka[["id_leitura", "linha_parquet", "comum", "auditoria", "peso_auditoria", "estrato"]],
                       ke[["id_leitura", "linha_parquet"]].assign(comum=False, auditoria=False, extra=True)],
                      ignore_index=True)
    chave["extra"] = chave.get("extra", False)
    chave["extra"] = chave.extra.eq(True)
    c = pd.DataFrame([json.loads(l) for l in open(censo, encoding="utf-8")]).rename(columns={"linha_extracao": "linha_parquet"})
    pil = set(pd.read_csv(piloto).linha_extracao)
    h = h.merge(chave, left_on="ID", right_on="id_leitura", how="left", validate="m:1")
    if h.linha_parquet.isna().any():
        raise ValueError(f"atos da planilha sem chave: {sorted(h[h.linha_parquet.isna()].ID)[:10]}")
    h = h.merge(c[["linha_parquet", "decide_consolidacao", "efeito", "forma", "projetos", "trecho_decisivo", "ancorado"]],
                on="linha_parquet", how="left")

    res = {"respostas": int(len(h)), "atos": int(h.ID.nunique()),
           "em_branco": {l: int((h[h.leitor == l][Q] == "").sum()) for l in LEITORES},
           "por_leitor": {l: h[h.leitor == l][Q].value_counts().to_dict() for l in LEITORES}}

    # 1. agreement on the common acts
    com = h[h.comum].pivot(index="ID", columns="leitor", values=Q)[LEITORES]
    res["comuns"] = int(len(com))
    res["por_leitor_comuns"] = {l: com[l].value_counts().to_dict() for l in LEITORES}
    res["par_a_par"] = {f"{a}-{b}": dict(zip(("concordancia", "kappa_cohen"), (round(x, 3) for x in cohen(com[a], com[b]))))
                        for a, b in itertools.combinations(LEITORES, 2)}
    mat = np.array([[sum(v == k for v in row) for k in CATS] for row in com.values])
    fk, ac1, pa = fleiss_gwet(mat)
    res["varios_avaliadores"] = {"concordancia_observada": round(pa, 3), "kappa_fleiss": round(fk, 3), "ac1_gwet": round(ac1, 3),
                                 "atos_unanimes": int((mat.max(axis=1) == 4).sum())}

    # 2. acts for the coordinator
    unan = com.nunique(axis=1) == 1
    sim_unan = com.index[unan & (com.iloc[:, 0] == "Sim")]
    ef = h[h.ID.isin(sim_unan)].groupby("ID").agg(ef=(EF, "nunique"), fo=(FO, "nunique"))
    motivo = {}
    for i in com.index[~unan]:
        motivo[i] = "leitores divergem na resposta principal"
    for i in ef.index[(ef.ef > 1) | (ef.fo > 1)]:
        motivo.setdefault(i, "todos Sim, mas divergem no efeito ou na forma")
    for i in h[h[Q] == "Dúvida"].ID:
        motivo[i] = motivo.get(i, "resposta Dúvida") if i in motivo else "resposta Dúvida"
    res["para_o_coordenador"] = {"atos": len(motivo), "por_motivo": pd.Series(motivo).value_counts().to_dict()}
    revisar(h, motivo, revisao)

    # 3. provisional agent error on the audit acts
    final = {}
    for i, g in h[h.auditoria].groupby("ID"):
        if i in motivo:
            continue
        final[i] = g[Q].iloc[0]
    a = h[h.auditoria].drop_duplicates("ID").set_index("ID")
    a = a[~a.linha_parquet.isin(pil)]
    a["humano"] = a.index.map(final)
    pend = a.humano.isna()
    v = a[~pend]
    w = v.peso_auditoria.astype(float)
    ag, hu = v.decide_consolidacao.eq("Sim"), v.humano.eq("Sim")
    res["agente_auditoria_provisorio"] = {
        "atos_auditoria_sem_piloto": int(len(a)), "com_resposta_humana_final": int(len(v)), "pendentes_coordenador": int(pend.sum()),
        "acordo_simples": round(float(np.mean(v.decide_consolidacao == v.humano)), 3),
        "precisao_ponderada": round(float(w[ag & hu].sum() / w[ag].sum()), 3) if ag.any() else None,
        "revocacao_ponderada": round(float(w[ag & hu].sum() / w[hu].sum()), 3) if hu.any() else None,
        "sim_agente_nao_humano": sorted(v.index[ag & ~hu]), "sim_humano_nao_agente": sorted(v.index[~ag & hu])}

    # 4. acts without anchor, single reader
    x = h[h.extra]
    res["sem_ancora"] = {"atos": int(len(x)), "acordo_com_agente": round(float(np.mean(x[Q] == x.decide_consolidacao)), 3),
                         "humano": x[Q].value_counts().to_dict(),
                         "agente_x_humano": pd.crosstab(x.decide_consolidacao, x[Q]).to_dict()}
    json.dump(res, open(out / "conferencia_leitura.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))


def revisar(h, motivo, path):
    """Review spreadsheet: one row per act to resolve, the answers of every reader and of the agent, and the decision."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Decisões"
    cab = ["ID", "Motivo", "Identificação e ementa", "Texto do ato"] + \
          [f"{l}: {c}" for l in LEITORES for c in ("resposta", "efeito", "forma", "projetos", "observação")] + \
          ["Agente: resposta", "Agente: efeito", "Agente: trecho decisivo",
           "Decisão do coordenador", "Efeito decidido", "Forma decidida", "Projetos decididos", "Justificativa"]
    ws.append(cab)
    for i in sorted(motivo):
        g = h[h.ID == i].set_index("leitor")
        b = g.iloc[0]
        linha = [i, motivo[i], b[ID_], str(b[TX])[:32000]]
        for l in LEITORES:
            linha += [g.loc[l, c] if l in g.index else "" for c in (Q, EF, FO, PR, OB)]
        linha += [b.decide_consolidacao, b.efeito, b.trecho_decisivo, "", "", "", "", ""]
        ws.append(linha)
    amarelo = PatternFill("solid", fgColor="FFF2CC")
    for cel in ws[1]:
        cel.font = Font(bold=True)
        cel.alignment = Alignment(wrap_text=True, vertical="top")
    n = ws.max_row
    col = {nome: k + 1 for k, nome in enumerate(cab)}
    for r in range(2, n + 1):
        for k in range(1, len(cab) + 1):
            ws.cell(r, k).alignment = Alignment(wrap_text=True, vertical="top")
        for nome in ("Decisão do coordenador", "Efeito decidido", "Forma decidida", "Projetos decididos", "Justificativa"):
            ws.cell(r, col[nome]).fill = amarelo
    dv = DataValidation(type="list", formula1='"Sim,Não"', allow_blank=True)
    ws.add_data_validation(dv)
    letra = ws.cell(1, col["Decisão do coordenador"]).column_letter
    dv.add(f"{letra}2:{letra}{max(n, 2)}")
    for k in range(1, len(cab) + 1):
        ws.column_dimensions[ws.cell(1, k).column_letter].width = 60 if k in (3, 4) else 18
    ws.freeze_panes = "B2"
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)


if __name__ == "__main__":
    main(*sys.argv[1:7])
