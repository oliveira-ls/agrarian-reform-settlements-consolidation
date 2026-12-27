"""Article 3, litigation, rule 2 (declared deviation of 06/11/2026): institution names removed before the universe
search, tax cases set apart, topic terms restricted to expressions of the agrarian context. Rule 1 (classifica_stj.py)
and rule 2 are applied to the same records, and both are later measured against the full reading audit.

Writes one line per judgment that either rule puts in the universe, with ids and tags only, no text.
Usage: python3 classifica_stj_regra2.py ESPELHOS_DIR OUT_DIR   (ESPELHOS_DIR = data/raw/stj_espelhos)
"""
import collections
import json
import re
import sys
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parent))
import classifica_stj as v1  # noqa: E402

norm = v1.norm
NOMES = re.compile(r"\b(instituto|ministerio|secretaria|superintendencia|departamento|conselho)\b[^.;:]{0,90}?reforma agraria")
TRIB = re.compile(r"\bcontribuicao\b[^.;]{0,40}\bincra\b|\bincra\b[^.;]{0,20}\bcontribuicao\b|\bcontribuicoes? (sociais|de intervencao)|"
                  r"\bfolha de salarios\b|\bsalario[- ]educacao\b|\bfunrural\b")
ITR = re.compile(r"\b(imposto territorial rural|itr)\b")
TOPICOS2 = {
    "obtencao": [r"desapropria\w*", r"justo preco", r"justa indenizacao", r"titulos? da divida agraria", r"\btdas?\b", r"juros compensatorios",
                 r"imissao (provisoria )?na posse", r"vistoria", r"imovel (rural )?(im)?produtivo", r"(im)?produtividade do imovel",
                 r"\bexpropria\w*", r"acao discriminatoria", r"arrecadacao", r"terras devolutas"],
    "posse": [r"esbulho", r"turbacao", r"reintegracao de posse", r"manutencao de posse", r"interdito proibitorio", r"invas\w+",
              r"posseiros?", r"conflito (fundiario|agrario|coletivo)", r"ocupacao (do imovel )?por (posseiros|terceiros|trabalhadores|sem[- ]terra)",
              r"ocupacao irregular", r"ocupacoes? (antigas?|de posseiros)", r"ancianidade das ocupacoes"],
    "beneficiarios": [r"selecao de (beneficiarios|familias|candidatos)", r"beneficiarios? (da reforma agraria|do programa|do projeto|de lote)",
                      r"\bassentados?\b", r"\bparceleiros?\b", r"lotes? (da reforma agraria|do assentamento|de assentamento|do projeto)",
                      r"ocupante irregular", r"retomada (do|de) lote", r"exclusao do (programa|projeto|assentamento)",
                      r"art\.? 19,? (inciso )?[iv]* ?d[ao] lei (n\.? ?)?8\.?629", r"ordem preferencial", r"unidade familiar"],
    "titulacao": [r"titulos? de dominio", r"concessao de direito real de uso", r"contratos? de concessao de uso", r"\bccdru\b", r"\bccu\b",
                  r"titulacao", r"clausulas? resolutivas?", r"inalienabilidade", r"emancipacao do lote"],
    "credito": [r"credito de instalacao", r"\bpronaf\b", r"\bprocera\b", r"credito fundiario", r"fomento (a|da) (producao|reforma agraria)",
                r"apoio inicial", r"credito rural"],
    "infraestrutura": [r"infra-?estrutura (basica|do assentamento|do projeto|rural|social)", r"estradas? vicina\w+", r"eletrificacao rural",
                       r"energia eletrica", r"luz para todos", r"abastecimento de agua", r"agua potavel", r"pocos? artesianos?",
                       r"saneamento basico", r"\bhabitac\w+", r"\bmoradias?\b"],
    "consolidacao": [r"consolidacao do (projeto|assentamento)", r"(projeto|assentamento) consolidado", r"emancipacao do (projeto|assentamento)",
                     r"emancipad\w+", r"titulacao definitiva"],
    "ambiental": [r"licenciamento ambiental", r"area de preservacao permanente", r"reserva legal", r"desmatamento", r"\bapp\b",
                  r"cobertura (floristica|vegetal)"],
}
PADROES2 = {t: re.compile(r"\b(" + "|".join(ts) + r")") for t, ts in TOPICOS2.items()}


def no_universo2(r):
    campos = [norm(r.get(k)) for k in ("ementa", "informacoesComplementares", "termosAuxiliares", "referenciasLegislativas")]
    todo = NOMES.sub(" ", " ".join(campos))
    if "reforma agraria" in todo or v1.LEI.search(campos[3]):
        return True
    return "assentamento" in todo and bool(v1.CONTEXTO.search(todo))


def tributario(r):
    em = norm(r.get("ementa"))
    if TRIB.search(em):
        return True
    return bool(ITR.search(em)) and "desapropria" not in em and "reforma agraria" not in NOMES.sub(" ", em)


def main():
    espelhos, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    vistos, linhas = set(), []
    c = collections.Counter()
    for f in sorted(espelhos.glob("*.parquet")):
        for lote in pq.ParquetFile(f).iter_batches(columns=["registro"], batch_size=20000):
            for s in lote.column(0).to_pylist():
                r = json.loads(s)
                k = r.get("id") or r.get("numeroRegistro")
                if k in vistos:
                    continue
                u1 = v1.no_universo(r)
                u2 = no_universo2(r)
                if not (u1 or u2):
                    continue
                vistos.add(k)
                trib = tributario(r) if u2 else False
                texto = norm(r.get("ementa")) + " " + norm(r.get("informacoesComplementares"))
                t1 = [t for t, p in v1.PADROES.items() if p.search(texto)] if u1 else []
                t2 = [t for t, p in PADROES2.items() if p.search(texto)] if (u2 and not trib) else []
                linhas.append({"id": str(k), "u1": u1, "u2": u2 and not trib, "tributario": trib, "t1": t1, "t2": t2,
                               "ano": str(r.get("dataDecisao") or "")[:4], "resultado": v1.resultado(r)})
    c["universo_1"] = sum(l["u1"] for l in linhas)
    c["universo_2"] = sum(l["u2"] for l in linhas)
    c["sai_pelo_nome"] = sum(l["u1"] and not no for l, no in ((l, l["u2"] or l["tributario"]) for l in linhas))
    c["sai_tributario"] = sum(l["tributario"] for l in linhas)
    c["entra_so_na_2"] = sum(l["u2"] and not l["u1"] for l in linhas)
    t1 = collections.Counter(t for l in linhas for t in l["t1"])
    t2 = collections.Counter(t for l in linhas for t in l["t2"])
    (out / "stj_regras.jsonl").write_text("\n".join(json.dumps(l, ensure_ascii=False) for l in linhas) + "\n", encoding="utf-8")
    print(dict(c))
    print("topico regra1 regra2")
    for t in TOPICOS2:
        print(t, t1[t], t2[t])
    print("sem topico na 2:", sum(1 for l in linhas if l["u2"] and not l["t2"]))


if __name__ == "__main__":
    main()
