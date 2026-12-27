"""Gate 2 of Article 3: single reading spreadsheet, one tab per reader plus a tab with purpose, steps and worked examples.

Reads leitura_final_<READER>.xlsx and writes leitura_atos_dou_consolidacao.xlsx with the tabs "Por que e como",
<READER_A> and <READER_B>, keeping the drop-down answer columns.

Usage: python3 planilha_unica.py LEITURA_DIR LEITOR [LEITOR ...]
"""
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from forms_leitura import EXEMPLOS, POR_QUE  # same texts registered for the reading instrument
from sorteia_leitura import LISTAS

EXPLICATIVO = [
    ("1. O problema", [
        "Um projeto de assentamento da reforma agrária começa quando o INCRA (Instituto Nacional de Colonização e Reforma Agrária) cria o projeto e instala as famílias. Pela lei, quinze anos depois da implantação o projeto passa a ser considerado consolidado, e a consolidação também pode ser declarada, afastada ou desfeita por um ato administrativo. Isso tem efeito direto na vida de quem mora lá, porque a consolidação encerra os investimentos do INCRA em infraestrutura, como estrada, energia e água.",
        "Imagine um assentamento criado em 1995 que ainda não tem estrada transitável o ano todo. Ele já passou do prazo legal. Saber se a consolidação dele foi registrada em um ato público é saber se existe um papel oficial dizendo que a parte do INCRA ali terminou, e é a partir desse papel que alguém pode cobrar de outro órgão a estrada que falta."]),
    ("2. Termos que vão aparecer nos atos", [
        "Diário Oficial da União (DOU): o jornal oficial em que o governo federal publica os seus atos. A Seção 1 traz as normas e as decisões.",
        "Consolidação: declaração de que o projeto de assentamento alcançou o nível de estruturação previsto, o que encerra os investimentos em infraestrutura a cargo do INCRA.",
        "Afastamento: decisão de não aplicar a consolidação a um projeto. Anulação e revogação: decisões que desfazem uma consolidação anterior.",
        "Reconhecimento: ato do INCRA que reconhece um projeto criado pelo estado ou pelo município, muitas vezes só para que as famílias tenham acesso ao PRONAF (\"visa tão-somente a participação dos assentados [...] no PRONAF\"). Reconhecimento não é consolidação. Nesses atos, responda Não na coluna F e escreva \"reconhecimento\" na coluna J.",
        "Comitê de Decisão Regional: colegiado de cada Superintendência Regional do INCRA, que decide por resoluções. Conselho Diretor: colegiado nacional do INCRA.",
        "Considerandos e parte que decide: o ato começa pelos motivos (\"Considerando que...\") e, depois da palavra \"resolve\", diz o que decide. Para a resposta, o que vale é a parte que decide."]),
    ("3. O que o Artigo 3 quer saber", [
        "O Artigo 3 da frente pergunta se o registro público acompanha o prazo legal de consolidação. Uma das medidas é contar quantos projetos que já passaram dos quinze anos têm um ato de consolidação publicado no DOU.",
        "Para isso, o artigo procurou a palavra \"consolidação\" em todos os textos da Seção 1 publicados de 2002 a 2026, mais de 2,1 milhões, e separou 1.633 textos candidatos. A dificuldade é que a palavra aparece em muitos sentidos: \"consolidação das normas\", nome de setor do INCRA, ação do orçamento, decisões do Tribunal de Contas. Um programa de computador leu os 1.633 textos e marcou quais seriam atos de consolidação de verdade."]),
    ("4. Por que a leitura de vocês é necessária", [
        "Um programa pode errar, e o artigo só pode publicar a contagem se conhecer o tamanho desse erro. A leitura de vocês é a referência humana contra a qual o programa é conferido.",
        "Parte dos atos de cada aba foi sorteada para medir o acerto do programa. A outra parte são casos em que o programa não conseguiu apontar, no próprio texto, o trecho que sustentava a resposta dele, e por isso precisam de uma pessoa. Vocês não veem a resposta do programa, para que ela não influencie a leitura."]),
    ("5. Como a resposta de vocês entra no artigo", [
        "Com as respostas, o artigo mede quantos dos atos verdadeiros a busca automática consegue recuperar. Se ela recuperar ao menos 80% deles, a contagem de projetos com ato publicado entra como resultado do artigo, com o erro informado. Se recuperar menos, o artigo informa só o que a busca achou e não tira conclusão sobre o registro.",
        "Parte dos atos é lida por todas as pessoas, e a comparação entre as respostas mede o quanto a leitura é clara, o que também é publicado. Cada linha preenchida é um dado do artigo, e a leitura cuidadosa de um ato antigo, mal digitalizado, conta tanto quanto a de um ato recente."]),
]
COMO = ("Como responder. Cada um responde só na aba com o seu nome e não abre as abas das outras pessoas antes de terminar, porque "
        "parte dos atos é lida por todas as pessoas para medir a concordância. Cada linha é um ato publicado na Seção 1 do Diário "
        "Oficial da União, com a identificação, o texto do ato e o link da página do PDF. A coluna E traz o texto completo do "
        "ato. Quando o ato é muito longo (anexo de orçamento, ata do Tribunal de Contas), ela traz todos os trechos em torno da "
        "palavra que começa com \"consolid\", separados por [...]. Para ler o texto inteiro, clique na célula da coluna E e "
        "aumente a barra de fórmulas, ou dê dois cliques na célula. O link do PDF é só conferência e pode não abrir em todo "
        "navegador. Coluna F: o ato consolida, afasta, anula ou revoga a consolidação de um "
        "ou mais projetos de assentamento nomeados (Sim, Não ou Dúvida). Coluna G: se for Sim, o efeito. Coluna H: se for Sim, a "
        "forma do ato. Coluna I: os projetos nomeados, com município quando houver. Coluna J: observação livre, por exemplo um ato "
        "anterior citado. A planilha salva sozinha, e dá para parar e voltar outro dia.")


def main(leitura_dir, *leitores):
    leitura_dir = Path(leitura_dir)
    wb = Workbook()
    ws = wb.active
    ws.title = "Por que e como"
    ws.append(["Leitura de atos do Diário Oficial da União sobre consolidação de projetos de assentamento"])
    titulos = {ws.cell(1, 1).value}
    blocos = EXPLICATIVO + [("6. Como responder", [COMO.replace("Como responder. ", "", 1)]),
                            ("7. Como pensar, com três exemplos resolvidos", [p for p in EXEMPLOS.split("\n") if p.strip()])]
    for titulo, paragrafos in blocos:
        ws.append([""])
        ws.append([titulo])
        titulos.add(titulo)
        for par in paragrafos:
            ws.append([par])
    ws.column_dimensions["A"].width = 150
    for r in ws.iter_rows():
        for c in r:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.font = Font(name="Times New Roman", size=10, bold=c.value in titulos)
    for leitor in leitores:
        src = load_workbook(leitura_dir / f"leitura_final_{leitor.lower()}.xlsx")["Atos"]
        ws = wb.create_sheet(leitor)
        for row in src.iter_rows(values_only=True):
            ws.append(list(row))
        for c in ws[1]:
            c.font = Font(bold=True, name="Times New Roman", size=10)
            c.fill = PatternFill("solid", fgColor="D9D9D9")
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                c.font = Font(name="Times New Roman", size=10)
        for col, w in zip("ABCDEFGHIJK", [9, 11, 28, 34, 90, 14, 16, 22, 28, 24, 30]):
            ws.column_dimensions[col].width = w
        for col, lista in LISTAS.items():
            dv = DataValidation(type="list", formula1=lista, allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{col}2:{col}{ws.max_row}")
        ws.freeze_panes = "B2"
        print(f"{leitor}: {ws.max_row - 1} atos")
    out = leitura_dir / "leitura_atos_dou_consolidacao.xlsx"
    wb.save(out)
    print("planilha:", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
