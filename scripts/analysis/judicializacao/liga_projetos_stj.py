"""Article 3, litigation: link STJ agrarian reform judgments to register projects by name and state of the federation.

A judgment is linked to a project when the text (ementa and complementary information) contains "assentamento" (or
"projeto de assentamento", "P.A.", "PA") followed within 60 characters by the project's normalized name, and the
project's state is evidenced in the same text: the project's municipality, the state abbreviation in address form
("/PA", "(PA)", "-PA") or the state's full name. "PA" alone is not taken as the state of Pará, because it is also the
abbreviation of "projeto de assentamento", and for Pará the full name counts only as "estado do Pará" or a part of the
state ("sul do Pará"), because "para" is also a preposition. The project state comes from the geometry
(uf_geografica.csv). Names shorter than 6 characters or shared by more than one project of the same state are ambiguous
and left out. Writes only aggregates and, per project, the
count of linked judgments by topic (project codes are public). No text is printed or written.

Usage: python3 liga_projetos_stj.py ESPELHOS_DIR CLASSIFICADOS.jsonl CADASTRO.csv UNIDADES.json OUT_AGREGADOS.json OUT_POR_PROJETO.csv
"""
import collections
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classifica_stj import norm, registros  # noqa: E402

UFS = {"AC": "acre", "AL": "alagoas", "AP": "amapa", "AM": "amazonas", "BA": "bahia", "CE": "ceara", "DF": "distrito federal",
       "ES": "espirito santo", "GO": "goias", "MA": "maranhao", "MT": "mato grosso", "MS": "mato grosso do sul", "MG": "minas gerais",
       "PA": "para", "PB": "paraiba", "PR": "parana", "PE": "pernambuco", "PI": "piaui", "RJ": "rio de janeiro", "RN": "rio grande do norte",
       "RS": "rio grande do sul", "RO": "rondonia", "RR": "roraima", "SC": "santa catarina", "SP": "sao paulo", "SE": "sergipe", "TO": "tocantins"}
PREFIXO = re.compile(r"^(pa|pae|pds|paf|pac|pca|pic|pad|par|pc|pdas|paq|projeto de assentamento|assentamento)\s+")


def nome_limpo(n: str) -> str:
    n = re.sub(r"[^a-z0-9 ]", " ", norm(n))
    n = PREFIXO.sub("", " ".join(n.split()))
    return n


def main(espelhos, classificados, cadastro, universo_ids, out_ag, out_proj):
    cl = {json.loads(l)["id"]: json.loads(l) for l in open(classificados, encoding="utf-8") if l.strip()}
    universo = ({x["id"] for x in json.loads(Path(universo_ids).read_text(encoding="utf-8"))["unidades"]}
                if universo_ids.endswith(".json") else set(Path(universo_ids).read_text().split()))
    projetos = list(csv.DictReader(open(cadastro, encoding="utf-8")))
    # the register field called UF is the code prefix, which for five superintendencies is not a state: use the state
    # from the geometry (uf_geografica.csv next to CADASTRO, from scripts/analysis/artigo_03/causas/uf_geografica.py)
    geo = {r["cd_sipra"]: r["uf"] for r in csv.DictReader(open(Path(cadastro).with_name("uf_geografica.csv"), encoding="utf-8"))}
    for p in projetos:
        p["uf"] = geo.get(p["cd_sipra"], p["uf"])
    por_uf_nome = collections.defaultdict(list)
    for p in projetos:
        n = nome_limpo(p.get("nome") or "")
        if len(n) >= 6:
            por_uf_nome[(p["uf"], n)].append(p["cd_sipra"])
    alvos = {k: v[0] for k, v in por_uf_nome.items() if len(v) == 1}
    municipio = {p["cd_sipra"]: " ".join(re.sub(r"[^a-z0-9 ]", " ", norm(p.get("municipio") or "")).split()) for p in projetos}
    ambiguos = sum(1 for v in por_uf_nome.values() if len(v) > 1)
    por_nome = collections.defaultdict(list)
    for (uf, n), cd in alvos.items():
        por_nome[n].append((uf, cd))
    padrao = re.compile(r"(?:projeto de assentamento|assentamento|\bp\.?\s?a\.?)\s+(?:denominado\s+)?([a-z0-9 ]{6,60})")
    ligacoes = collections.defaultdict(set)
    for r in registros(Path(espelhos)):
        chave = r.get("id") or r.get("numeroRegistro")
        if chave not in cl:
            continue
        texto = re.sub(r"[^a-z0-9 .]", " ", norm(r.get("ementa")) + " " + norm(r.get("informacoesComplementares")))
        texto = " ".join(texto.split())
        bruto = norm(r.get("ementa")) + " " + norm(r.get("informacoesComplementares"))
        ufs_texto = {uf for uf, nome in UFS.items() if re.search(rf"[/(\-]\s?{uf.lower()}\b", bruto)
                     or (uf != "PA" and re.search(rf"\b{nome}\b", texto))
                     or (uf == "PA" and re.search(r"\b(estado do|sul do|sudeste do|oeste do|nordeste do|norte do) para\b", texto))}
        for m in padrao.finditer(texto):
            trecho = m.group(1)
            for n, cands in por_nome.items():
                if trecho.startswith(n) and (len(trecho) == len(n) or not trecho[len(n)].isalnum()):
                    for uf, cd in cands:
                        if uf in ufs_texto or (municipio.get(cd) and re.search(rf"\b{municipio[cd]}\b", texto)):
                            ligacoes[chave].add(cd)
    por_projeto = collections.defaultdict(collections.Counter)
    for chave, cds in ligacoes.items():
        for cd in cds:
            por_projeto[cd]["acordaos"] += 1
            for t in cl[chave]["topicos"]:
                por_projeto[cd][t] += 1
    no_universo = {cd for cd in por_projeto if cd in universo}
    topico_ligados = collections.Counter(t for chave in ligacoes for t in cl[chave]["topicos"])
    ag = {"acordaos_reforma_agraria": len(cl), "acordaos_ligados": len(ligacoes), "projetos_ligados": len(por_projeto),
          "projetos_ligados_no_universo_do_artigo": len(no_universo), "nomes_ambiguos_descartados": ambiguos,
          "topicos_dos_acordaos_ligados": topico_ligados.most_common()}
    Path(out_ag).write_text(json.dumps(ag, ensure_ascii=False, indent=1), encoding="utf-8")
    campos = ["cd_sipra", "no_universo", "acordaos"] + sorted({t for c in por_projeto.values() for t in c} - {"acordaos"})
    with open(out_proj, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        for cd in sorted(por_projeto):
            w.writerow({"cd_sipra": cd, "no_universo": cd in universo, **por_projeto[cd]})
    print(json.dumps(ag, ensure_ascii=False))


if __name__ == "__main__":
    main(*sys.argv[1:7])
