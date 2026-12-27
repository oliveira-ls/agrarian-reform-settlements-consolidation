"""Gate 2 of Article 3: exhaustive investigation of the reference acts kept by the narrow rule but left without a link
(deviation of 27/11/2026 in ligacao.md).

For every project mention in those acts, SIPRA candidates come from three routes: the normalized name with spelling
variants or without phase, gleba or lot suffixes; the municipality of the text, with spelling variants and with each
municipality of a "X e Y" mention; and the creation date stated in the act, with two of three parts equal. A link is
proposed when exactly one candidate matches by name and by at least one of the other two routes, with the reason.
Two candidates, or none, leave the mention unlinked. The three suspect projects of ligacao.md are not candidates. The proposal is for human verification: the spreadsheet carries
the act excerpt, the candidates and verdict columns. Writes the candidate table (Parquet), the review spreadsheet and
a JSON with the recall under the registered rule and with the proposed links, both with Wilson intervals.

Usage: python3 investiga_ligacao.py DOU_DIR SIPRA_PROJETOS.csv OUT_DIR
"""
import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from h1_publicacao import SUSPEITAS, referencia, wilson
from ligacao import norm, norm_nome
from sorteia_leitura import mascara
from verifica_ligacao import CRIACAO, MESES, chave

SUFIXO = re.compile(r"\b(fase|gleba|lote|l|etapa|parte|nucleo|setor)\s+[ivx0-9]+\b|\b[ivx]+( e [ivx]+)?$|\b\d+$")
ABREV = {"faz": "fazenda", "sta": "santa", "sto": "santo", "n s": "nossa senhora", "nsa": "nossa senhora"}
LIMIAR_NOME, LIMIAR_MUN, TOPO = 0.85, 0.85, 3


def nucleo(nome):
    s = norm_nome(nome)
    for a, b in ABREV.items():
        s = re.sub(rf"^{a}\b", b, s)
    s = re.sub(r"^(fazenda|projeto|assentamento)\s+", "", s)
    return re.sub(r"\s+", " ", SUFIXO.sub("", s)).strip()


def parecido(a, b):
    if not a or not b:
        return 0.0
    if a == b or (len(a) > 4 and (a in b or b in a)):
        return 1.0
    return SequenceMatcher(None, a, b).ratio()


def municipios(m):
    if not isinstance(m, str):
        return []
    m = re.sub(r"[-/]\s*(estado|uf)?\s*[a-z ]*$", "", norm(m)) if "-" in m or "/" in m else norm(m)
    return [p.strip() for p in re.split(r"\s+e\s+|,", m) if p.strip()]


def data_ato(contexto):
    c = CRIACAO.search(chave(contexto or ""))
    if c and c.group(2) in MESES:
        return int(c.group(1)), MESES[c.group(2)], int(c.group(3))
    return None


def partes(s):
    try:
        d, m, a = s.split("/")
        return int(d), int(m), int(a)
    except (AttributeError, ValueError):
        return None


def candidatos(men, sip):
    nuc = nucleo(men.nome_citado or "")
    muns = municipios(men.municipio_citado)
    dt = data_ato(men.contexto)
    nome_r = sip.nucleo.map(lambda x: parecido(nuc, x))
    mun_r = sip.mun_norm.map(lambda x: max([parecido(m, x) for m in muns], default=0.0))
    data_ok = sip.partes.map(lambda p: bool(dt and p and sum(i == j for i, j in zip(dt, p)) >= 2))
    c = sip.assign(nome_r=nome_r, mun_r=mun_r, data_ok=data_ok)
    c = c[(c.nome_r >= 0.6) | ((c.mun_r >= LIMIAR_MUN) & c.data_ok)]
    c = c.assign(nome_ok=c.nome_r >= LIMIAR_NOME, mun_ok=c.mun_r >= LIMIAR_MUN)
    c = c.assign(nota=c.nome_r + 0.5 * c.mun_r + 0.5 * c.data_ok).sort_values("nota", ascending=False)
    fortes = c[c.nome_ok & (c.mun_ok | c.data_ok)]
    if len(fortes) == 1:
        f = fortes.iloc[0]
        motivo = "nome" + (" e município" if f.mun_ok else "") + (" e data de criação" if f.data_ok else "")
        prop = (f.cd_sipra, f"candidato único que casa por {motivo}")
    elif len(fortes) > 1:
        prop = (None, f"{len(fortes)} candidatos casam por nome e outra via, sem desempate")
    else:
        prop = (None, "nenhum candidato casa por nome e por município ou data")
    return c.head(TOPO), prop, dt


def main(dou, sipra, out):
    dou, out = Path(dou), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    est = pd.read_parquet(dou / "estreita/regra_estreita.parquet")
    lig = pd.read_parquet(dou / "estreita/ligacoes.parquet")
    r = referencia(dou)
    sim, mant = set(r.index[r.ref == "Sim"]), set(est[est.estreita].linha_parquet)
    ok = lig.metodo.isin(["codigo", "nome_municipio"]) & ~lig.cd_sipra.isin(SUSPEITAS)
    ligados = set(lig[ok].linha_parquet)
    alvo = sorted((sim & mant) - ligados)
    sip = pd.read_csv(sipra, usecols=["cd_sipra", "nome", "municipio", "uf", "data_criacao"], dtype=str)
    sip = sip[~sip.cd_sipra.isin(SUSPEITAS)]  # the suspect links of ligacao.md stay out, as in H1
    sip = sip.assign(nucleo=sip.nome.map(nucleo), mun_norm=sip.municipio.map(lambda m: norm(m) if isinstance(m, str) else ""),
                     partes=sip.data_criacao.map(partes))
    meta = est.set_index("linha_parquet")[["pub_date", "identifica", "efeito"]]
    linhas = []
    for men in lig[lig.linha_parquet.isin(alvo)].itertuples():
        cand, (cd, motivo), dt = candidatos(men, sip)
        c = Counter()
        row = {"linha_parquet": men.linha_parquet, "data_publicacao": meta.loc[men.linha_parquet, "pub_date"],
               "identificacao": mascara(str(meta.loc[men.linha_parquet, "identifica"]), c), "efeito": men.efeito,
               "metodo_registrado": men.metodo, "nome_citado": men.nome_citado, "municipio_citado": men.municipio_citado,
               "data_criacao_no_ato": "/".join(map(str, dt)) if dt else "", "trecho": mascara(str(men.contexto or "")[:700], c),
               "proposta_cd_sipra": cd, "motivo": motivo}
        for k, x in enumerate(cand.itertuples(), 1):
            row[f"cand{k}"] = f"{x.cd_sipra} | {x.nome} | {x.municipio}-{x.uf} | criado {x.data_criacao} | nome {x.nome_r:.2f} município {x.mun_r:.2f} data {'sim' if x.data_ok else 'não'}"
        linhas.append(row)
    t = pd.DataFrame(linhas)
    t.to_parquet(out / "investigacao_ligacao.parquet", index=False)
    novos = set(t[t.proposta_cd_sipra.notna()].linha_parquet)
    n = len(sim)
    res = {"atos_investigados": len(alvo), "mencoes": len(t), "atos_com_proposta": len(novos),
           "recuperacao_registrada": wilson(len(sim & mant & ligados), n),
           "recuperacao_com_propostas": wilson(len(sim & mant & (ligados | novos)), n),
           "motivos": t.motivo.str.replace(r"^\d+ candidatos", "2 ou mais candidatos", regex=True).value_counts().to_dict()}
    json.dump(res, open(out / "investigacao_ligacao.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    planilha(t, out / "investigacao_ligacao.xlsx")
    print(json.dumps(res, ensure_ascii=False, indent=1))


def planilha(t, path):
    wb = Workbook()
    ws = wb.active
    ws.title = "Como conferir"
    for linha in [
        "Investigação exaustiva dos atos sem ligação do Artigo 3 (desvio de 27/11/2026)",
        "",
        "Cada linha é uma menção a projeto num ato do Diário Oficial que decide sobre a consolidação de projeto nomeado e que a regra de ligação deixou sem projeto.",
        "A coluna Proposta traz o código SIPRA quando um único candidato casa pelo nome e pelo município ou pela data de criação citada no ato. Os três melhores candidatos vêm ao lado, com a semelhança do nome e do município (0 a 1) e se a data de criação casa em duas das três partes.",
        "Preencha Veredicto com Ligar, Não ligar ou Dúvida. Em Ligar, confirme ou troque o código em Projeto. Use Observação para o motivo quando discordar da proposta.",
    ]:
        ws.append([linha])
    ws.column_dimensions["A"].width = 160
    ws["A1"].font = Font(bold=True, size=12)
    wa = wb.create_sheet("Menções")
    cols = ["linha_parquet", "data_publicacao", "identificacao", "efeito", "metodo_registrado", "nome_citado", "municipio_citado",
            "data_criacao_no_ato", "trecho", "proposta_cd_sipra", "motivo", "cand1", "cand2", "cand3"]
    cab = cols + ["Veredicto", "Projeto (cd_sipra)", "Observação"]
    wa.append(cab)
    for row in t.reindex(columns=cols).fillna("").itertuples(index=False):
        wa.append(list(row) + ["", row.proposta_cd_sipra if row.proposta_cd_sipra else "", ""])
    larg = {"identificacao": 40, "trecho": 70, "motivo": 30, "cand1": 60, "cand2": 60, "cand3": 60, "nome_citado": 28, "municipio_citado": 24}
    for j, c in enumerate(cab, 1):
        letra = wa.cell(1, j).column_letter
        wa.column_dimensions[letra].width = larg.get(c, 16)
        wa.cell(1, j).font = Font(bold=True, color="FFFFFF")
        wa.cell(1, j).fill = PatternFill("solid", fgColor="1F5A7A")
    for linha in wa.iter_rows(min_row=2):
        for cel in linha:
            cel.alignment = Alignment(wrap_text=True, vertical="top")
    dv = DataValidation(type="list", formula1='"Ligar,Não ligar,Dúvida"', allow_blank=True)
    wa.add_data_validation(dv)
    dv.add(f"{wa.cell(2, len(cols) + 1).column_letter}2:{wa.cell(2, len(cols) + 1).column_letter}{wa.max_row}")
    wa.freeze_panes = "B2"
    wb.save(path)


if __name__ == "__main__":
    main(*sys.argv[1:4])
