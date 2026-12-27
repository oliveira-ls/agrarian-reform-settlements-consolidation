"""Gate 2 of Article 3: validation spreadsheet of the narrow search rule (regra_estreita.md), one row per component.

Usage: python3 regra_estreita_planilha.py OUT.xlsx
"""
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

LINHAS = [
    ("E1", "Órgão e menção", "Ato do INCRA que menciona \"consolid\" fora do nome de unidade (marcas da extração ampla)", "Regra da extração ampla, registrada em 04/11/2026"),
    ("E2", "Parte que decide", "Busca depois da primeira ocorrência de resolve, resolvem, decide, decidem ou determina. Sem elas, o texto inteiro", "Modelos de resolução e portaria dos Anexos VI e VIII da IN 106/2021 (\"resolve:\")"),
    ("E3a", "Janela", "250 caracteres antes e 150 depois da ocorrência de \"consolid\", limitada ao artigo (Art. n) ou ao anexo que a contém", "Evita somar verbo e projeto de dispositivos diferentes (teste na IN 106/2021)"),
    ("E3b", "Verbo: declarar consolidado", "declar* + até 3 palavras + consolidad*", "IN 106/2021, art. 2º"),
    ("E3c", "Verbo: considerar consolidado", "consider* + até 3 palavras + consolidad*", "Lei 8.629/1993, art. 17, § 6º"),
    ("E3d", "Verbo: aprovar a consolidação", "aprov* + até 2 palavras + consolidação", "IN 106/2021, art. 13"),
    ("E3e", "Verbo: portaria de consolidação, consolidar, consolida-se", "Expressões literais", "IN 106/2021, art. 7º, § 3º, e art. 13. IN 99/2019, art. 89, § 2º"),
    ("E3f", "Verbo: fica consolidado", "Expressão literal", "Sem trecho literal nas normas. Suposição declarada"),
    ("E3g", "Verbo: afastar", "afast*", "IN 106/2021, art. 7º, § 5º"),
    ("E3h", "Verbo: anular", "anul*", "Resolução CDR SR(30) nº 548/2020, art. 1º"),
    ("E3i", "Verbo: revogar, tornar sem efeito", "revog*, tornar sem efeito", "Resolução CDR SR(27) nº 176/2018, art. 1º. \"Tornar sem efeito\" é suposição declarada"),
    ("E3j", "Ordem dos efeitos", "Anulação, revogação, afastamento, consolidação", "O ato que desfaz uma consolidação também cita a consolidação desfeita"),
    ("E4", "Projeto nomeado", "Código SIPRA ou Projeto de Assentamento, P.A. ou PA seguido de nome próprio não genérico, com \"denominado\" admitido, na mesma janela", "Protocolo 2.1, seção 5: ato que consolide, afaste ou anule a consolidação de projeto nomeado"),
    ("M1", "Aplicação e medida", "Aplicada uma vez aos 1.633 candidatos depois da aprovação. Sensibilidade e precisão contra a leitura humana, com os pesos da amostra. Nenhum termo acrescentado depois de ver a leitura humana", "Protocolo 2.1, seção 11, portão 2: sensibilidade de ao menos 0,8"),
]


def main(out):
    wb = Workbook()
    ws = wb.active
    ws.title = "Regra estreita"
    ws.append(["ID", "Componente", "Regra", "Origem", "Veredicto", "Motivo do validador"])
    for l in LINHAS:
        ws.append(list(l) + ["Aprovado", "Aprovado pelo coordenador do artigo em 04/11/2026"])
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.font = Font(name="Times New Roman", size=10, bold=c.row == 1)
            if c.row == 1:
                c.fill = PatternFill("solid", fgColor="D9D9D9")
    for col, w in zip("ABCDEF", [6, 28, 70, 55, 14, 35]):
        ws.column_dimensions[col].width = w
    dv = DataValidation(type="list", formula1='"Aprovado,Ajustar,Retirar"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"E2:E{ws.max_row}")
    ws.freeze_panes = "C2"
    wb.save(out)
    print(f"{len(LINHAS)} componentes em {out}")


if __name__ == "__main__":
    main(sys.argv[1])
