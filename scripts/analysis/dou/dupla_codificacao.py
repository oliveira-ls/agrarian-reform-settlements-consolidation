"""Gate 2 of Article 3: sample of 100 act-to-project links for double coding (protocol 2.1, section 5).

Draws 100 links among those made by SIPRA code or by name and municipality, with allocation proportional to the two
methods and seed SEMENTE, and writes one spreadsheet with an instruction tab and one tab per coder. Each row shows the
excerpt of the act around the mention and the SIPRA project proposed by the link. The coder answers whether the act
refers to that project. The key with the method of each row stays in chave_dupla_codificacao.csv, out of the sheet.

Usage: python3 dupla_codificacao.py LIGACOES.parquet REGRA_ESTREITA.parquet SIPRA_PROJETOS.csv OUT_DIR CODIFICADOR_A CODIFICADOR_B
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sorteia_leitura import mascara

SEMENTE, N = 20261115, 100
CAB = ["ID", "Data de publicação", "Identificação do ato", "Trecho do ato", "Código SIPRA proposto", "Nome no SIPRA",
       "Município no SIPRA", "UF", "O ato trata deste projeto?", "Código correto, se não for este", "Observação"]
COMO = [
    "Dupla codificação da ligação entre ato e projeto",
    "",
    "Por que. O artigo conta quantos projetos de assentamento têm ato de consolidação publicado no Diário Oficial da União. Para isso, um programa liga cada ato ao projeto que ele cita, pelo código do SIPRA quando o ato traz o código, ou pelo nome do projeto e pelo município. Essa ligação pode errar, por exemplo quando dois projetos têm o mesmo nome em municípios vizinhos, ou quando o nome no ato é escrito de outro jeito. A sua resposta mede quantas ligações estão certas, e a comparação entre os dois codificadores mede o quanto a tarefa é clara. Os dois números são publicados no artigo.",
    "",
    "Como. Cada linha traz um trecho do ato e o projeto que o programa propôs, com código, nome e município do SIPRA. Leia o trecho e responda na coluna I se o ato trata deste projeto (Sim, Não ou Dúvida). Se for Não e você souber o projeto certo, escreva o código na coluna J. A coluna K é livre. Cada codificador responde só na própria aba e não abre a aba do outro antes de terminar.",
    "",
    "Exemplo fictício, com código e projeto inventados só para mostrar o raciocínio. Trecho: \"Art. 1º Declarar consolidado o Projeto de Assentamento Santa Rita, localizado no município de Itaguaçu\". Proposta: código ES0001000, nome PA SANTA RITA, município ITAGUACU. Nome e município batem, a resposta é Sim. Se a proposta fosse PA SANTA RITA no município de Colatina, a resposta seria Não, porque o ato diz Itaguaçu. Grafia diferente do mesmo nome (acento, abreviação, \"Faz.\" por \"Fazenda\") não torna a ligação errada.",
]


def main(lig, regra, sipra, out_dir, ca, cb):
    out_dir = Path(out_dir)
    o = pd.read_parquet(lig)
    o = o[o.metodo.isin(["codigo", "nome_municipio"])]
    r = pd.read_parquet(regra, columns=["linha_parquet", "pub_date", "identifica"])
    s = pd.read_csv(sipra, usecols=["cd_sipra", "nome", "municipio", "uf"])
    rng = np.random.default_rng(SEMENTE)
    cotas = (o.metodo.value_counts(normalize=True) * N).round().astype(int)
    cotas[cotas.idxmax()] += N - cotas.sum()
    a = pd.concat([o[o.metodo == m].iloc[rng.choice((o.metodo == m).sum(), q, replace=False)] for m, q in cotas.items()])
    a = a.sample(frac=1, random_state=SEMENTE).merge(r, on="linha_parquet", how="left").merge(s, on="cd_sipra", how="left")
    a["id"] = [f"L{i + 1:03d}" for i in range(len(a))]
    a[["id", "linha_parquet", "metodo", "cd_sipra"]].to_csv(out_dir / "chave_dupla_codificacao.csv", index=False)
    cont = {"cpf": 0, "rg": 0}
    wb = Workbook()
    ws = wb.active
    ws.title = "Como codificar"
    for t in COMO:
        ws.append([t])
    ws.column_dimensions["A"].width = 150
    for c in ws["A"]:
        c.alignment = Alignment(wrap_text=True, vertical="top")
        c.font = Font(name="Times New Roman", size=10, bold=c.row == 1)
    for nome in (ca, cb):
        ws = wb.create_sheet(nome)
        ws.append(CAB)
        for x in a.itertuples():
            ws.append([x.id, x.pub_date, ILLEGAL_CHARACTERS_RE.sub("", mascara(x.identifica, cont)),
                       ILLEGAL_CHARACTERS_RE.sub("", "[...] " + mascara(x.trecho, cont) + " [...]"),
                       x.cd_sipra, x.nome, x.municipio, x.uf, None, None, None])
        for row in ws.iter_rows():
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                c.font = Font(name="Times New Roman", size=10, bold=c.row == 1)
                if c.row == 1:
                    c.fill = PatternFill("solid", fgColor="D9D9D9")
        for col, w in zip("ABCDEFGHIJK", [7, 11, 34, 80, 13, 28, 20, 5, 14, 16, 24]):
            ws.column_dimensions[col].width = w
        dv = DataValidation(type="list", formula1='"Sim,Não,Dúvida"', allow_blank=True)
        ws.add_data_validation(dv)
        dv.add(f"I2:I{ws.max_row}")
        ws.freeze_panes = "B2"
    wb.save(out_dir / "dupla_codificacao_ligacoes.xlsx")
    print(f"amostra: {len(a)} ({cotas.to_dict()}) | mascarados: {cont}")


if __name__ == "__main__":
    main(*sys.argv[1:7])
