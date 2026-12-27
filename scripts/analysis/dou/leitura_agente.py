"""Gate 2 of Article 3: agent reading of the broad DOU extraction with a local model (vLLM, OpenAI API).

Each act becomes a bounded input (date, body, identification, abstract, windows around every "consolid" outside unit
names, and the decision part after "resolve"), capped at TETO characters. The model answers the same questions as the
human form, with the same reasoning steps and worked examples, in JSON constrained by a schema, with thinking disabled
and temperature 0. A deterministic gate checks that the quoted decisive passage exists literally (whitespace and case
normalized) in the input. Answers without that anchor are marked for human reading.

Usage:
  python3 leitura_agente.py amostra-piloto EXTRACAO.parquet CHAVE_LEITURA.csv OUT.csv   (50 acts outside the human sample)
  python3 leitura_agente.py ler EXTRACAO.parquet LISTA.csv OUT.jsonl [--url URL] [--modelo M] [--conc N]
LISTA.csv has a column linha_extracao (row index in the extraction Parquet).
"""
import json
import re
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib import request

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from forms_leitura import EXEMPLOS  # same steps and worked examples shown to human readers

TETO, RAIO, MAX_JANELAS, DECISAO = 6000, 500, 3, 1500
SEMENTE_PILOTO = 20261105
EXEMPLOS_IDX = [1536, 0, 985]  # rows of the three worked examples in the extraction, kept out of pilot and accuracy
UNIDADE = re.compile(r"(desenvolvimento|infraestrutura)\s+e\s+consolidacao|(divisao|coordenacao[- ]geral|diretoria|servico)\s+de\s+consolidacao")
PROX = re.compile(r"consolid\w*\W+(?:\w+\W+){0,6}?(?:projeto|assentamento|p\.?\s?a\.?\b)|(?:projeto|assentamento)\w*\W+(?:\w+\W+){0,6}?consolid")
EFEITOS = ["Consolidação", "Afastamento", "Anulação", "Revogação", "Outro", "Não se aplica"]
FORMAS = ["Resolução do Comitê de Decisão Regional", "Resolução do Conselho Diretor", "Portaria de Superintendente",
          "Outra portaria", "Outra forma", "Não se aplica"]
ESQUEMA = {"type": "object", "additionalProperties": False,
           "required": ["decide_consolidacao", "efeito", "forma", "projetos", "trecho_decisivo", "observacao"],
           "properties": {"decide_consolidacao": {"type": "string", "enum": ["Sim", "Não", "Dúvida"]},
                          "efeito": {"type": "string", "enum": EFEITOS}, "forma": {"type": "string", "enum": FORMAS},
                          "projetos": {"type": "string", "maxLength": 400},
                          "trecho_decisivo": {"type": "string", "maxLength": 400},
                          "observacao": {"type": "string", "maxLength": 400}}}
SISTEMA = ("Você lê atos publicados na Seção 1 do Diário Oficial da União e responde se o ato consolida, afasta, anula ou revoga "
           "a consolidação de projeto de assentamento nomeado. Siga os passos e os exemplos abaixo.\n\n" + EXEMPLOS +
           "\n\nResponda só com o JSON pedido. Em trecho_decisivo, copie literalmente, sem mudar nenhuma palavra, a frase do texto "
           "que sustenta a resposta, de preferência da parte que decide. Em projetos, escreva os projetos nomeados com município, "
           "ou deixe vazio. Se a resposta for Não ou Dúvida, use Não se aplica em efeito e em forma.")


def chave(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")


def entrada(r):
    t = r.texto
    jan = []
    for m in re.finditer(r"consolid", t, re.I):
        if UNIDADE.search(chave(t[max(0, m.start() - 50): m.start() + 15])):
            continue
        a, b = max(0, m.start() - RAIO), m.end() + RAIO
        if jan and a <= jan[-1][1]:
            jan[-1][1] = b
        else:
            jan.append([a, b])
        if len(jan) == MAX_JANELAS:
            break
    m = re.search(r"\bresolve[ms]?\b", t, re.I)
    partes = [t[a:b] for a, b in jan]
    if m and not any(a <= m.start() < b for a, b in jan):
        partes.append(t[m.start(): m.start() + DECISAO])
    corpo = " [...] ".join(partes) if partes else t[:2 * RAIO]
    cab = f"Data de publicação: {r.pub_date}\nÓrgão: {r.art_category}\nIdentificação: {r.identifica}\nEmenta: {r.ementa}\n\nTexto:\n"
    return (cab + corpo)[:TETO]


def ancorado(trecho, texto):
    n = lambda s: re.sub(r"\s+", " ", s).strip().lower()
    return bool(trecho.strip()) and n(trecho) in n(texto)


def pergunta(url, modelo, txt):
    corpo = {"model": modelo, "temperature": 0, "max_tokens": 600,
             "messages": [{"role": "system", "content": SISTEMA}, {"role": "user", "content": txt}],
             "response_format": {"type": "json_schema", "json_schema": {"name": "leitura", "schema": ESQUEMA, "strict": True}},
             "chat_template_kwargs": {"enable_thinking": False}}
    req = request.Request(url + "/chat/completions", data=json.dumps(corpo).encode(), headers={"Content-Type": "application/json"})
    with request.urlopen(req, timeout=600) as f:
        r = json.load(f)
    return r["choices"][0]["message"]["content"], r.get("usage", {}), r["choices"][0].get("finish_reason")


def amostra_piloto(extracao, chave_csv, out):
    d = pd.read_parquet(extracao)
    u = d[d.r1 & d.consolid_fora_unidade]
    u = u.drop(index=pd.read_csv(chave_csv).linha_extracao, errors="ignore")
    u = u.drop(index=EXEMPLOS_IDX, errors="ignore")
    est = u.apply(lambda r: "proximo" if PROX.search(UNIDADE.sub(" ", chave(" ".join([r.identifica, r.ementa, r.texto])))) else "demais", axis=1)
    rng = np.random.default_rng(SEMENTE_PILOTO)
    sel = list(rng.choice(u.index[est == "proximo"], 30, replace=False)) + list(rng.choice(u.index[est == "demais"], 20, replace=False))
    pd.DataFrame({"linha_extracao": sel, "estrato": ["proximo"] * 30 + ["demais"] * 20}).to_csv(out, index=False)
    print(f"piloto: {len(sel)} atos fora da amostra humana")


def ler(extracao, lista, out, url="http://localhost:8080/v1", modelo="local", conc=48):
    d = pd.read_parquet(extracao)
    ids = pd.read_csv(lista).linha_extracao.tolist()

    def um(i):
        r = d.loc[i]
        txt = entrada(r)
        try:
            conteudo, uso, fim = pergunta(url, modelo, txt)
            j = json.loads(conteudo)
            j["ancorado"] = ancorado(j.get("trecho_decisivo", ""), txt)
            erro = None
        except Exception as e:
            j, uso, fim, erro = {}, {}, None, repr(e)[:300]
        return {"linha_extracao": int(i), "pub_date": r.pub_date, "identifica": r.identifica, "chars_entrada": len(txt),
                **j, "finish_reason": fim, "uso": uso, "erro": erro}

    with ThreadPoolExecutor(int(conc)) as ex, open(out, "w", encoding="utf-8") as f:
        for res in ex.map(um, ids):
            f.write(json.dumps(res, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    opc = {k.lstrip("-"): v for k, v in zip(a[::1], a[1::1]) if k.startswith("--")}
    pos = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
    if pos[0] == "amostra-piloto":
        amostra_piloto(*pos[1:4])
    else:
        ler(*pos[1:4], **opc)
