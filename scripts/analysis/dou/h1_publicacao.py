"""Article 3, H1 (protocol 2.1, section 3) and item 10 of the adversarial debate plan of 05/11/2026.

Reference set. The agent census of the 1,633 candidates of the broad extraction (desvio_leitura_agente.md), with the
human answer in place of the agent's on every act read by people: the consensus of the four readers on the common acts
and the single reader elsewhere. A human "Dúvida" keeps the agent answer in the main count and becomes "Não" in the
sensitivity. Acts of the agent pilot stay in the census but out of no count here, since the census already read them.

Gate 2. Recovery of the narrow rule (regra_estreita.md) in the reference set, at act level (kept by the rule) and with
the link (kept and linked to at least one project of the SIPRA list). The gate passes with recovery of at least 0.8.

H1. Among the projects of the universe that passed the legal deadline after 01/06/2017, the share with a consolidation
act located in the DOU of 2002 to 2026 and linked to it (by SIPRA code or by name and municipality, unique candidate,
the three suspect links of ligacao.md left out). Wilson 95% interval, and the share corrected by the recovery
(observed share over recovery, interval bounds over the recovery bounds). H1 holds when the upper bound of the
corrected interval is below 0.5. Acts of each regime (before and from 03/11/2021, IN 106/2021) are counted apart, and
the table law x phase 07 x act is given for the two classes past the deadline.

Counts quoted in the results, read here from the same inputs: the register phase by legal class; the links of the
kept acts with the three suspect links included (acts, projects, projects linked only by acts that undo a
consolidation), the kept reference acts left without a link, by reason, and the mentions without a register match whose
name is unique in the whole register under another municipality; the reference set by effect, with the agent
answer where no person read the act, and the acts the model alone marked as a decision (the population of the
false-positive audit); and the upper count of H1, every consolidation mention of a kept act without a link plus every
consolidation act of the reference set missed by the narrow rule, each taken as a distinct project of the class.

Next to OUT.json, atos_ligados.csv lists every act kept by the narrow rule and linked to a project of the SIPRA list by
the same rule as H1 (one row per act and project: cd_sipra, effect, publication date, identification and DOU page link),
the input of the act field of the panel.

Usage: python3 h1_publicacao.py DOU_DIR ESTADOS.json OUT.json
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.proportion import proportion_confint

sys.path.insert(0, str(Path(__file__).resolve().parent))
from conferencia_leitura import Q, ler_planilha

RESPOSTAS = "leitura/respostas_leitura_humana_2026-11-23.xlsx"
SUSPEITAS = {"PE0241000", "GO0158000", "GO0105000"}  # ligacao.md, date far from the SIPRA and no other attribute
IN_106 = pd.Timestamp(2021, 11, 3)


def wilson(k, n):
    lo, hi = proportion_confint(k, n, alpha=0.05, method="wilson")
    return round(k / n, 4), [round(lo, 4), round(hi, 4)]


def referencia(dou):
    c = pd.DataFrame([json.loads(l) for l in open(dou / "agente/censo_qwen.jsonl", encoding="utf-8")])
    c = c.rename(columns={"linha_extracao": "linha_parquet"})[["linha_parquet", "decide_consolidacao"]]
    h = ler_planilha(dou / RESPOSTAS)
    chave = pd.concat([pd.read_csv(dou / "leitura/chave_auditoria.csv")[["id_leitura", "linha_parquet"]],
                       pd.read_csv(dou / "leitura/chave_extras.csv")[["id_leitura", "linha_parquet"]]])
    h = h.merge(chave, left_on="ID", right_on="id_leitura")
    humano = h.groupby("linha_parquet")[Q].agg(lambda s: s.iloc[0] if s.nunique() == 1 else "Dúvida")
    r = c.set_index("linha_parquet")
    r["humano"] = humano
    r["ref"] = r.humano.where(r.humano.isin(["Sim", "Não"]), r.decide_consolidacao)
    r["ref_sens"] = r.humano.where(r.humano.isin(["Sim", "Não"]), np.where(r.humano.eq("Dúvida"), "Não", r.decide_consolidacao))
    return r


def recuperacao(r, est, lig, col):
    sim = r.index[r[col] == "Sim"]
    mantidos = set(est[est.estreita].linha_parquet)
    ligados = set(lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(SUSPEITAS)].linha_parquet)
    k1, k2, n = sum(i in mantidos for i in sim), sum(i in mantidos and i in ligados for i in sim), len(sim)
    falsos = sorted(i for i in mantidos if r.loc[i, col] != "Sim")
    return {"sim_na_referencia": n, "mantidos": k1, "mantidos_e_ligados": k2,
            "recuperacao_ato": wilson(k1, n), "recuperacao_ato_e_ligacao": wilson(k2, n),
            "mantidos_fora_da_referencia": len(falsos)}


def main(dou, estados, saida):
    dou = Path(dou)
    est = pd.read_parquet(dou / "estreita/regra_estreita.parquet")
    lig = pd.read_parquet(dou / "estreita/ligacoes.parquet")
    r = referencia(dou)
    res = {"referencia": {"atos": int(len(r)), "sim": int((r.ref == "Sim").sum()), "lidos_por_pessoas": int(r.humano.notna().sum()),
                          "humano_mudou_agente": int((r.humano.isin(["Sim", "Não"]) & (r.humano != r.decide_consolidacao)).sum()),
                          "duvidas": int((r.humano == "Dúvida").sum())},
           "portao2": recuperacao(r, est, lig, "ref"), "portao2_sensibilidade_duvida_nao": recuperacao(r, est, lig, "ref_sens")}
    sens, sens_ic = res["portao2"]["recuperacao_ato_e_ligacao"]
    res["portao2"]["passa"] = bool(sens >= 0.8)

    u = pd.DataFrame(json.load(open(estados, encoding="utf-8"))["unidades"])[["id", "classe_legal", "fase"]]
    ok = lig[lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(SUSPEITAS)]
    ok = ok.merge(est[["linha_parquet", "pub_date"]], on="linha_parquet")
    ok["data"] = pd.to_datetime(ok.pub_date, dayfirst=True)
    ok["regime"] = np.where(ok.data >= IN_106, "a_partir_de_03_11_2021", "antes_de_03_11_2021")
    pdf = pd.read_parquet(dou / "dou_s01_amplo.parquet", columns=["pdf"]).pdf
    atos = ok.merge(est[["linha_parquet", "identifica"]], on="linha_parquet").assign(url=lambda x: pdf.iloc[x.linha_parquet].values)
    (atos[["cd_sipra", "efeito", "data", "identifica", "url", "linha_parquet"]].drop_duplicates(["cd_sipra", "linha_parquet"])
     .sort_values(["cd_sipra", "data", "linha_parquet"]).assign(data=lambda x: x.data.dt.date.astype(str))
     .to_csv(Path(saida).with_name("atos_ligados.csv"), index=False))
    cons = ok[ok.efeito == "consolidacao"]
    desfaz = ok[ok.efeito.isin(["revogacao", "anulacao"])]
    u["ato"] = u.id.isin(cons.cd_sipra)
    u["ato_desfeito"] = u.id.isin(desfaz.cd_sipra)
    for reg in ("antes_de_03_11_2021", "a_partir_de_03_11_2021"):
        u[f"ato_{reg}"] = u.id.isin(cons[cons.regime == reg].cd_sipra)
    u["fase07"] = u.fase.eq("07")

    alvo = u[u.classe_legal == "vencido_depois_2017"]
    k, n = int(alvo.ato.sum()), len(alvo)
    p, ic = wilson(k, n)
    sens_lo, sens_hi = sens_ic
    corr = round(p / sens, 4)
    ic_corr = [round(ic[0] / sens_hi, 4), round(min(1.0, ic[1] / sens_lo), 4)]
    res["H1"] = {"universo": n, "com_ato": k, "fracao": p, "ic95_wilson": ic, "fracao_corrigida": corr,
                 "ic95_corrigido": ic_corr, "sustentada": bool(ic_corr[1] < 0.5),
                 "com_ato_por_regime": {reg: int(alvo[f"ato_{reg}"].sum()) for reg in ("antes_de_03_11_2021", "a_partir_de_03_11_2021")},
                 "com_ato_depois_desfeito": int((alvo.ato & alvo.ato_desfeito).sum()),
                 "so_ato_que_desfaz": int((~alvo.ato & alvo.ato_desfeito).sum())}
    res["quadro_lei_fase07_ato"] = {
        cl: {f"fase07_{f}": {"com_ato": int(g[g.fase07 == f].ato.sum()), "sem_ato": int((~g[g.fase07 == f].ato).sum())}
             for f in (True, False)}
        for cl, g in u[u.classe_legal != "antes_do_prazo"].groupby("classe_legal")}
    res["atos_ligados_ao_universo"] = {"projetos_com_ato_de_consolidacao": int(u.ato.sum()),
                                       "por_classe": u[u.ato].classe_legal.value_counts().to_dict(),
                                       "projetos_ligados_fora_do_universo": int(len(set(cons.cd_sipra) - set(u.id)))}

    # register phase by legal class, for the phase shares of the text
    res["fases_por_classe"] = {cl: {"projetos": int(len(g)), "por_fase": g.fase.value_counts().sort_index().to_dict()}
                               for cl, g in u.groupby("classe_legal")}

    # links of the kept acts, the three suspect links included, and the kept reference acts left without a link
    todos = lig[lig.metodo.isin(["codigo", "nome_municipio"])]
    efeitos = todos.groupby("cd_sipra").efeito.agg(set)
    sim = set(r.index[r.ref == "Sim"])
    mantidos = set(est[est.estreita].linha_parquet)
    sem_ligacao = (sim & mantidos) - set(ok.linha_parquet)
    motivo = (lig[lig.linha_parquet.isin(sem_ligacao)]
              .assign(motivo=lambda d: d.metodo.where(~d.cd_sipra.isin(SUSPEITAS), "ligacao_suspeita"))
              .groupby("linha_parquet").motivo.agg(lambda s: ",".join(sorted(set(s)))))
    res["ligacoes"] = {"atos_ligados": int(todos.linha_parquet.nunique()),
                       "atos_ligados_sem_suspeitas": int(ok.linha_parquet.nunique()),
                       "projetos_ligados": int(todos.cd_sipra.nunique()),
                       "projetos_so_com_ato_que_desfaz": int(sum("consolidacao" not in e for e in efeitos)),
                       "projetos_das_ligacoes_suspeitas": len(SUSPEITAS & set(todos.cd_sipra)),
                       "mantidos_sem_ligacao": len(sem_ligacao),
                       "mantidos_sem_ligacao_por_motivo": motivo.value_counts().to_dict(),
                       "mencoes_sem_par": int(lig.metodo.eq("nome_sem_par").sum()),
                       "sem_par_com_nome_unico_em_outro_municipio": int((lig.metodo.eq("nome_sem_par") & lig.cd_sipra_nome_unico.fillna("").ne("")).sum())}

    # reference set by effect (agent answer where no person read the act) and the acts the model alone marked
    cen = (pd.DataFrame([json.loads(l) for l in open(dou / "agente/censo_qwen.jsonl", encoding="utf-8")])
           .set_index("linha_extracao")[["efeito", "pub_date"]])
    ref = cen.loc[sorted(sim)].assign(ano=lambda d: pd.to_datetime(d.pub_date, dayfirst=True).dt.year)
    res["referencia"]["por_efeito"] = {e: {"atos": int(len(g)), "primeiro_ano": int(g.ano.min()), "ultimo_ano": int(g.ano.max()),
                                           "de_2005_em_diante": int((g.ano >= 2005).sum())} for e, g in ref.groupby("efeito")}
    res["referencia"]["modelo_sim_sem_resposta_humana"] = int(((r.decide_consolidacao == "Sim") & ~r.humano.isin(["Sim", "Não"])).sum())

    # upper count of H1: every consolidation mention of a kept act without a link and every consolidation act of the
    # reference set missed by the narrow rule, each taken as a distinct project of the class
    mencoes = lig[~lig.metodo.isin(["codigo", "nome_municipio"]) & lig.efeito.eq("consolidacao")]
    perdidos = ref.loc[sorted(sim - mantidos)].query("efeito == 'Consolidação'")
    anos = set(pd.to_datetime(est.set_index("linha_parquet").loc[mencoes.linha_parquet].pub_date, dayfirst=True).dt.year) | set(perdidos.ano)
    teto = len(mencoes) + len(perdidos)
    res["teto_h1"] = {"mencoes_de_consolidacao_sem_ligacao": int(len(mencoes)), "atos_de_consolidacao_perdidos": int(len(perdidos)),
                      "projetos_no_maximo": int(teto), "fracao_maxima": round(teto / n, 4), "anos": sorted(int(a) for a in anos)}
    json.dump(res, open(saida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
