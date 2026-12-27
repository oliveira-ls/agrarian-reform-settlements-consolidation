"""Gate 2 of Article 3: build the reading forms (Google Forms) from the per-reader spreadsheets.

Each reader gets their own forms, in batches of LOTE acts, with one section per act (excerpt in the section
description) and the reading questions. Answers reach only the form owner, so no reader sees the other's answers.
Without --criar the script only writes the request payloads to OUT_DIR and prints the counts (dry run).

Usage: python3 forms_leitura.py LEITURA_DIR OUT_DIR LEITOR [LEITOR ...] [--prefixo=auditoria_atos_dou_] [--criar]
Creation uses the OAuth client of the google-forms skill (scopes forms.body and drive.file).
"""
import json
import sys
from pathlib import Path

import pandas as pd

LOTE = 25
SKILL = Path(__import__("os").environ.get("GOOGLE_FORMS_DIR", "google-forms"))  # folder with credentials/token.json, used only with --criar
SCOPES = ["https://www.googleapis.com/auth/forms.body", "https://www.googleapis.com/auth/drive.file"]
POR_QUE = ("Por que esta leitura. O Artigo 3 da frente pergunta se o registro público acompanha o prazo legal de consolidação dos "
           "projetos de assentamento. A lei considera consolidado o projeto que completa quinze anos de implantação, e a consolidação "
           "também pode ser declarada, afastada ou anulada por ato administrativo publicado no Diário Oficial da União. Para saber "
           "quantos projetos têm esse ato publicado, o artigo procura os atos em todos os textos da Seção 1 de 2002 a 2026, mais de "
           "2,1 milhões. A busca por computador encontra os atos verdadeiros, mas também muitos textos em que a palavra "
           "\"consolidação\" tem outro sentido.\n\n"
           "Como a sua leitura ajuda o artigo. Você separa o que é ato sobre a consolidação de um projeto do que não é. Com essas "
           "respostas, o artigo confere a leitura feita por computador e mede quantos dos atos verdadeiros a busca automática consegue recuperar. Se ela recuperar ao menos "
           "80% deles, a contagem de projetos com ato publicado entra como resultado do artigo. Se recuperar menos, o artigo informa "
           "só o que a busca achou, sem tirar conclusão sobre o registro. Parte dos atos é lida por duas pessoas, e a comparação "
           "entre as respostas mede o quanto a leitura é clara, o que também é publicado no artigo.\n\n")
INSTRUCAO = POR_QUE + ("Como responder. Cada seção traz um ato publicado na Seção 1 do Diário Oficial da União, com a identificação, um trecho em torno "
             "da palavra que começa com \"consolid\" e o link da página do PDF. Leia o trecho e, se precisar, abra o PDF.\n\n"
             "Pergunta principal: o ato consolida, afasta, anula ou revoga a consolidação de um ou mais projetos de assentamento "
             "nomeados? Menção genérica a consolidação (de normas, de dados, de uma política, a ação orçamentária \"Consolidação "
             "de Assentamentos Rurais\") é Não. Ato que só cita uma consolidação anterior, sem decidir nada sobre ela, também é "
             "Não, e vale anotar o ato citado na observação.\n\nResponda sozinho, sem consultar outra pessoa. Parte dos atos é "
             "lida por duas pessoas, para medir a concordância.")
# worked examples come from acts of the broad extraction that are outside the drawn sample
EXEMPLOS = ("Siga quatro passos em cada ato.\n\n"
            "1. Ache a palavra. Veja a que se refere a palavra que começa com \"consolid\": a um projeto de assentamento com nome, "
            "ou a outra coisa (normas, créditos, dados, nome de setor do INCRA, ação do orçamento).\n"
            "2. Ache a decisão. O ato tem os considerandos, que dão o porquê, e a parte que decide, que vem depois de \"resolve\". "
            "Só conta o que está na parte que decide. Se o trecho não mostra essa parte, abra o PDF.\n"
            "3. Classifique. Sim, se a parte que decide consolida, afasta, anula ou revoga a consolidação de um projeto nomeado. "
            "Não, se a consolidação só aparece nos considerandos, aparece em outro sentido ou o ato decide outra coisa. Dúvida, se o "
            "PDF não abre ou o texto não permite decidir.\n"
            "4. Complete. Se for Sim, marque o efeito e a forma e escreva o projeto com o município. Use a observação para o que "
            "ajudar quem conferir depois, como um ato anterior citado.\n\n"
            "Exemplo 1, Sim. Resolução nº 548, de 26/10/2020, do Comitê de Decisão Regional da Superintendência no Oeste do Pará. "
            "A parte que decide diz \"Art. 1º - Anular o ato administrativo Resolução CDR/SR/01/PA Nº02 de 13 de novembro de 2001, "
            "que declarou consolidado o Projeto de Assentamento Novo Horizonte, localizado no município de Alenquer/PA\". "
            "Resposta: Sim. Efeito: Anulação. Forma: Resolução do Comitê de Decisão Regional. Projetos: PA Novo Horizonte, Alenquer/PA. "
            "Observação: anula a Resolução CDR/SR/01/PA nº 02, de 13/11/2001.\n\n"
            "Exemplo 2, Não. Portaria nº 9, de 08/05/2002, do Superintendente Regional no Acre. O trecho fala em \"consolidando as "
            "normas aplicáveis aos financiamentos rurais\", num considerando sobre uma resolução do Banco Central. A parte que decide "
            "reconhece um projeto criado pelo estado. Resposta: Não, porque a consolidação ali é de normas e o ato trata de reconhecimento.\n\n"
            "Exemplo 3, caso de fronteira. Resolução nº 5, de 25/07/2008, do Comitê de Decisão Regional no Tocantins. Os considerandos "
            "dizem que o Projeto de Assentamento Alegre \"foi consolidado de acordo com a Portaria/Nº 64 de 26 de dezembro de 2000\". "
            "A parte que decide prorroga até 31/12/2011 o prazo para concluir ações do projeto. O ato não consolida, afasta, anula nem "
            "revoga. Resposta: Não. Observação: cita a Portaria nº 64, de 26/12/2000, que consolidou o PA Alegre, Araguaína/TO, e "
            "prorroga prazo. A observação faz o ato citado entrar na conferência.")
PERGUNTAS = [
    ("O ato consolida, afasta, anula ou revoga a consolidação de projeto de assentamento nomeado?", "RADIO", ["Sim", "Não", "Dúvida"], True),
    ("Se Sim, qual o efeito do ato?", "RADIO", ["Consolidação", "Afastamento", "Anulação", "Revogação", "Outro", "Não se aplica"], False),
    ("Se Sim, qual a forma do ato?", "RADIO", ["Resolução do Comitê de Decisão Regional", "Resolução do Conselho Diretor",
                                               "Portaria de Superintendente", "Outra portaria", "Outra forma", "Não se aplica"], False),
    ("Projetos nomeados, com município quando houver", "TEXTO", None, False),
    ("Observação", "TEXTO_LONGO", None, False),
]


def secao(r):
    desc = (f"Data de publicação: {r['Data de publicação']}\nÓrgão: {r['Órgão']}\nIdentificação e ementa: {r['Identificação e ementa']}\n\n"
            f"Trecho: {r['Trecho']}\n\nPDF: {r['Link do PDF']}")
    return {"pageBreakItem": {}, "title": f"Ato {r['ID']}", "description": desc[:4000]}


def pergunta(titulo, tipo, opcoes, obrig):
    q = {"required": obrig}
    if tipo == "RADIO":
        q["choiceQuestion"] = {"type": "RADIO", "options": [{"value": o} for o in opcoes]}
    else:
        q["textQuestion"] = {"paragraph": tipo == "TEXTO_LONGO"}
    return {"title": titulo, "questionItem": {"question": q}}


def payloads(leitura_dir, leitor, prefixo="leitura_atos_dou_"):
    a = pd.read_excel(Path(leitura_dir) / f"{prefixo}{leitor.lower()}.xlsx", sheet_name="Atos").fillna("")
    lotes = []
    for k, ini in enumerate(range(0, len(a), LOTE), 1):
        bloco = a.iloc[ini: ini + LOTE]
        itens, primeira = [{"title": "Antes de começar: como pensar e três exemplos resolvidos", "description": EXEMPLOS, "textItem": {}}], True
        for _, r in bloco.iterrows():
            s = secao(r)
            if primeira:  # the first page exists already; its act goes in a text item instead of a page break
                itens.append({"title": s["title"], "description": s["description"], "textItem": {}})
                primeira = False
            else:
                itens.append(s)
            itens += [pergunta(*p) for p in PERGUNTAS]
        titulo = f"Leitura de atos do DOU sobre consolidação, {leitor}, lote {k} de {-(-len(a) // LOTE)}"
        lotes.append({"titulo": titulo, "ids": bloco["ID"].tolist(), "itens": itens})
    return lotes


def cria(lote):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    tok = SKILL / "credentials" / "token.json"
    creds = Credentials.from_authorized_user_file(str(tok), SCOPES)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        tok.write_text(creds.to_json())
    svc = build("forms", "v1", credentials=creds, static_discovery=False)
    f = svc.forms().create(body={"info": {"title": lote["titulo"], "documentTitle": lote["titulo"]}}).execute()
    reqs = [{"updateFormInfo": {"info": {"description": INSTRUCAO}, "updateMask": "description"}}]
    reqs += [{"createItem": {"item": it, "location": {"index": i}}} for i, it in enumerate(lote["itens"])]
    svc.forms().batchUpdate(formId=f["formId"], body={"requests": reqs}).execute()
    return {"titulo": lote["titulo"], "formId": f["formId"], "responder": f.get("responderUri"),
            "edicao": f"https://docs.google.com/forms/d/{f['formId']}/edit", "ids": lote["ids"]}


def main(argv):
    criar = "--criar" in argv
    prefixo = next((x.split("=", 1)[1] for x in argv if x.startswith("--prefixo=")), "leitura_atos_dou_")
    leitura_dir, out, *leitores = [x for x in argv if x != "--criar" and not x.startswith("--prefixo=")]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    criados = []
    for leitor in leitores:
        for lote in payloads(leitura_dir, leitor, prefixo):
            nome = lote["titulo"].split(", ", 1)[1].replace(", ", "_").replace(" ", "_")
            (out / f"payload_{nome}.json").write_text(json.dumps(lote, ensure_ascii=False, indent=1))
            n_sec = sum(1 for i in lote["itens"] if "pageBreakItem" in i or "textItem" in i)
            print(f"{lote['titulo']}: {n_sec} atos, {len(lote['itens'])} itens, maior descrição {max(len(i.get('description', '')) for i in lote['itens'])} caracteres")
            if criar:
                criados.append(cria(lote))
                print("  criado:", criados[-1]["responder"])
    if criar:
        (out / "forms_criados.json").write_text(json.dumps(criados, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
