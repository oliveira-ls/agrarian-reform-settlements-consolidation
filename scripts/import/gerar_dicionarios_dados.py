#!/usr/bin/env python3
"""Writes one data dictionary per source in data/dicionario/, from the Parquet files in
data/raw/ and the official dictionaries converted alongside them. Descriptions come
only from official dictionaries (IBGE, INCRA) or from SIDRA labels. Columns without an
official description are marked as such, never described by guess.

  python3 scripts/import/gerar_dicionarios_dados.py
"""
import json
import re
from pathlib import Path

import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "data" / "raw"
D = ROOT / "data" / "dicionario"
SEM = "sem descrição no dicionário oficial"


def sheet(stem_glob):
    hits = sorted(B.rglob(stem_glob))
    return pq.read_table(hits[0]).to_pandas() if hits else None


def desc_setores():
    out = {}
    for pat, ci, cd in (("dicionario_variaveis_setores__Dicion*B*sico.parquet", 1, 2),
                        ("dicionario_variaveis_setores__Dicion*n*o_PCT.parquet", 2, 3)):
        df = sheet(pat)
        if df is not None:
            for _, r in df.iloc[1:].iterrows():
                out[str(r[f"c{ci}"]).strip()] = str(r[f"c{cd}"]).strip()
    return out


def desc_cnefe():
    df = sheet("dicionario_cnefe__CNEFE_2022.parquet")
    out = {}
    if df is not None:
        nome, cats = None, {}
        for _, r in df.iloc[1:].iterrows():
            if str(r["c0"]).strip():
                nome = str(r["c0"]).strip()
                out[nome] = str(r["c1"]).strip()
                cats[nome] = []
            cat = str(r["c2"]).strip()
            if nome and cat:  # categories continue on rows with an empty variable name
                cats[nome].append(cat)
        for n, c in cats.items():
            if c:
                out[n] += " Categorias: " + ", ".join(c) + "."
    return out


def example(tab, col):
    for v in tab.column(col).to_pylist():
        if v not in (None, ""):
            s = str(v) if not isinstance(v, (bytes, bytearray)) else f"<{len(v)} bytes>"
            return s.replace("|", "/").replace("\n", " ")[:60]
    return ""


def table_md(path, descs, note="", examples=True):
    pf = pq.ParquetFile(path)
    sample = pf.read_row_group(0)
    rows = [f"### `{path.relative_to(B)}`", "",
            f"{pf.metadata.num_rows:,} linhas, {pf.metadata.num_columns} colunas.".replace(",", "."), ""]
    if note:
        rows += [note, ""]
    rows += ["| Coluna | Tipo | Descrição | Exemplo |", "| --- | --- | --- | --- |"]
    for f in pf.schema_arrow:
        ex = example(sample, f.name) if examples else "omitido"
        rows.append(f"| `{f.name}` | {f.type} | {descs.get(f.name, SEM)} | {ex} |")
    return "\n".join(rows) + "\n"


def sidra_desc(path):
    meta = pq.read_schema(path).metadata or {}
    lab = json.loads(meta.get(b"sidra_rotulos", b"{}").decode())
    return {k: f"{v} (rótulo da API do SIDRA)" for k, v in lab.items()}


FONTES = [
    ("ibge_censo2022_setores", "Censo Demográfico 2022, agregados por setor censitário (IBGE)",
     "Descrições do dicionário oficial de variáveis por setor. Todas as colunas estão como texto, para preservar o valor X que o IBGE usa em célula sigilosa.",
     lambda p: desc_setores()),
    ("ibge_cnefe2022", "Cadastro Nacional de Endereços para Fins Estatísticos 2022 (IBGE)",
     "Descrições e categorias do dicionário oficial do CNEFE. Um arquivo por unidade da federação, mesmo esquema.", lambda p: desc_cnefe()),
    ("ibge_censo_agro2017", "Censo Agropecuário 2017, tabelas 6778 e 6860 do SIDRA (IBGE)",
     "Descrições tiradas da primeira linha da resposta da API, guardada no metadado sidra_rotulos de cada arquivo.", sidra_desc),
    ("ibge_malha_setores_2022", "Malha de setores censitários 2022 (IBGE)",
     "O pacote de malha não traz dicionário. Os códigos seguem os do arquivo básico do Censo por setor.", lambda p: desc_setores()),
    ("incra_perimetros", "Perímetros dos projetos de assentamento (INCRA)",
     "A camada não traz dicionário de dados. A relação do SIPRA tem dicionário próprio, em incra_sipra.", lambda p: {}),
    ("incra_sipra", "Relação de projetos de reforma agrária, relatório 0227 do SIPRA (INCRA)",
     "O relatório é guardado linha a linha, porque mistura cabeçalhos, linhas de projeto e totais por Superintendência. O dicionário oficial do INCRA está no arquivo incra_relacao_projetos_dicionario convertido nesta mesma pasta.",
     lambda p: {"linha": "Número da linha no arquivo original", "texto": "Conteúdo da linha, com campos separados por ponto e vírgula"}),
    ("dnit_snv", "Sistema Nacional de Viação (DNIT)", "A base não traz dicionário no pacote baixado.", lambda p: {}),
    ("ibge_malha_municipal_2024", "Malha municipal 2024 (IBGE)",
     "O pacote de malha não traz dicionário. Os códigos de município seguem o padrão de 7 dígitos do IBGE.", lambda p: {}),
    ("osm", "OpenStreetMap, extratos da Geofabrik",
     "Elementos brutos como lidos pela função ST_ReadOSM da extensão espacial do DuckDB: tipo do elemento (node, way, relation), identificador, etiquetas, referências e coordenadas.",
     lambda p: {}),
]


def osm_md():
    """OSM stays as PBF (smaller than Parquet), so its schema is read through DuckDB."""
    import duckdb
    pbfs = sorted((B / "osm").glob("*.pbf"))
    if not pbfs:
        return
    con = duckdb.connect()
    con.execute("INSTALL spatial; LOAD spatial;")
    cols = con.execute(f"DESCRIBE SELECT * FROM ST_ReadOSM('{pbfs[0]}')").fetchall()
    man = (B / "MANIFESTO_PARQUET.tsv").read_text(encoding="utf-8").splitlines()[1:]
    cont = {l.split("\t")[1]: l.split("\t")[2] for l in man if l.split("\t")[1].startswith("osm/")}
    partes = ["# OpenStreetMap, extratos da Geofabrik", "",
              "Mantido no formato original PBF, que ocupa cerca de 2,4 vezes menos que a conversão para Parquet. A leitura é feita pela função ST_ReadOSM da extensão espacial do DuckDB, que devolve os elementos brutos: tipo do elemento (node, way, relation), identificador, etiquetas, referências e coordenadas.", "",
              "| Arquivo | Elementos |", "| --- | --- |"]
    partes += [f"| `{p.name}` | {int(cont.get('osm/' + p.name, 0)):,} |".replace(",", ".") for p in pbfs]
    partes += ["", "| Coluna (ST_ReadOSM) | Tipo |", "| --- | --- |"] + [f"| `{c[0]}` | {c[1]} |" for c in cols]
    (D / "osm.md").write_text("\n".join(partes) + "\n", encoding="utf-8")
    print("escrito: data/dicionario/osm.md")


def cadunico_md():
    """TabCad tables are stored in long format, so the dictionary lists the variables per level."""
    mun = re.compile(r"^tabcad_[A-Z]{2}_\d{7}_")
    files = sorted(f for f in (B / "mds_cadunico").glob("tabcad_*.parquet") if not mun.match(f.stem))
    joined = sorted((B / "mds_cadunico_municipio").glob("*.parquet"))
    if not files and not joined:
        return

    def label(tab):
        head = {r["coluna"]: r["texto"] for r in tab.filter((pc.field("tabela") == 0) & (pc.field("linha") == 0)).to_pylist()}
        return f"{head.get(1, '')} (colunas) por {head[0]} (linhas)" if head.get(0) else head.get(1, "")

    var = {}
    for f in files:
        var.setdefault(f.stem.split("_", 2)[2], [f, 0])[1] += 1
    cells = ["| `tabela` | int16 | Ordem da tabela na página, a partir de 0 |",
             "| `linha` | int16 | Ordem da linha na tabela, a partir de 0, com as linhas de cabeçalho incluídas |",
             "| `coluna` | int16 | Ordem da célula na linha, a partir de 0 |",
             "| `texto` | string | Conteúdo da célula como exibido pela ferramenta |"]
    partes = ["# Cadastro Único, famílias assentadas da reforma agrária (MDS, TabCad)", "",
              "Tabulações públicas do TabCad, que não exigem login porque os dados não são identificados, com o filtro de grupo populacional Família Assentada da Reforma Agrária (código 301), na referência de agosto de 2026. As tabelas da página ficam em formato longo, uma célula por linha, com todas as células como texto, inclusive os números no formato da ferramenta (ponto como separador de milhar).", ""]
    if files:
        meta = (pq.read_schema(files[0]).metadata or {}).get(b"titulo_pagina", b"").decode()
        partes += ["## Nível de unidade da federação", "",
                   "Pasta `mds_cadunico`, arquivos `tabcad_<UF>_<variável>.parquet`, uma variável por consulta, com a linha da unidade da federação. Os títulos da página, com unidade geográfica, referência e filtros, ficam no metadado titulo_pagina.", "",
                   f"Exemplo de titulo_pagina: {meta}", "",
                   "| Coluna | Tipo | Descrição |", "| --- | --- | --- |"] + cells + ["",
                   "| Variável (sufixo do arquivo) | Rótulo na ferramenta | Arquivos |", "| --- | --- | --- |"]
        partes += [f"| `{k}` | {label(pq.read_table(v[0]))} | {v[1]} |" for k, v in sorted(var.items())]
    if joined:
        rows = []
        n_mun = set()
        for f in joined:
            tab = pq.read_table(f)
            first = tab.column("cod_municipio")[0].as_py()
            n_mun |= set(tab.column("cod_municipio").unique().to_pylist())
            rows.append(f"| `{f.name}` | {label(tab.filter(pc.field('cod_municipio') == first))} | {tab.num_rows:,} |".replace(",", "."))
        partes += ["", "## Nível de município", "",
                   f"Pasta `mds_cadunico_municipio`, um arquivo por consulta, com as tabelas de {len(n_mun):,} municípios com assentamento empilhadas.".replace(f"{len(n_mun):,}", f"{len(n_mun):,}".replace(",", "."))
                   + " Para caber no número de consultas, as variáveis vêm cruzadas duas a duas: o arquivo `<a>_x_<b>.parquet` traz a tabela de `a` nas colunas por `b` nas linhas. Na tabela cruzada de cada município, a linha 0 traz os nomes das duas variáveis e o total, a linha 1 as categorias de `a`, e cada linha seguinte uma categoria de `b`, com as contagens de famílias e o total à direita. A soma de cada variável no município sai das margens da tabela.", "",
                   "| Coluna | Tipo | Descrição |", "| --- | --- | --- |",
                   "| `uf` | string | Sigla da unidade da federação |",
                   "| `cod_municipio` | string | Código IBGE do município, 7 dígitos |",
                   "| `titulo_pagina` | string | Títulos da página da consulta, com município, referência e filtros |"] + cells + ["",
                   "| Arquivo | Rótulo na ferramenta | Linhas |", "| --- | --- | --- |"] + rows
    (D / "mds_cadunico.md").write_text("\n".join(partes) + "\n", encoding="utf-8")
    print("escrito: data/dicionario/mds_cadunico.md")


BDGD_INDIVIDUAL = {"UCBT_tab", "UCMT_tab", "UCAT_tab", "UGBT_tab", "UGMT_tab", "UGAT_tab", "RAMLIG", "PONNOT"}


def bdgd_md():
    """BDGD: one Parquet table per layer, possibly split in parts; one section per layer."""
    files = sorted((B / "aneel_bdgd").glob("*.parquet"))
    if not files:
        return
    layers = {}
    for f in files:
        layers.setdefault(f.stem.split("_parte")[0], []).append(f)
    man = (B / "MANIFESTO.tsv").read_text(encoding="utf-8").splitlines()[1:]
    n_gdb = sum(1 for l in man if l.startswith("aneel_bdgd/") and l.split("\t")[0].endswith(".gdb.zip"))
    partes = ["# Base de Dados Geográfica da Distribuidora (ANEEL, BDGD)", "",
              f"Rede de distribuição de energia elétrica e cadastro técnico de {n_gdb} distribuidoras, na versão mais recente de cada uma a partir de 2022, publicada pela ANEEL sob a licença ODbL. Cada camada do modelo da BDGD vira uma tabela com todas as distribuidoras, identificadas pela coluna `bdgd_arquivo` (nome do geodatabase de origem). Camadas com geometria estão em GeoParquet, EPSG:4674. Tabelas maiores que cerca de 1,7 GB estão divididas em partes `_parteNN`, com o mesmo esquema.",
              "",
              "As descrições oficiais das camadas e dos campos estão no Manual de Instruções da BDGD (https://dadosabertos-aneel.opendata.arcgis.com/documents/f0d5c43ac67d4f5eb2ddffa4589501b2/explore) e no Módulo 10 do PRODIST (https://dadosabertos-aneel.opendata.arcgis.com/documents/d1c5d3c76780476f972cd864d930f5fa/explore), da ANEEL, indicados no pacote da BDGD no portal de dados abertos da agência, que não trazem tabela de dados convertível. Por isso as colunas abaixo aparecem sem descrição. As camadas de unidade consumidora (`UCBT_tab`, `UCMT_tab`, `UCAT_tab`) e de ramal de ligação descrevem cada consumidor individualmente, sem nome, e só devem ser usadas em contagens agregadas. Por isso, nessas camadas e nas de ramal de ligação, geração distribuída e ponto de conexão, a coluna de exemplo é omitida.",
              "", "| Camada | Linhas | Arquivos |", "| --- | --- | --- |"]
    for layer, fs in sorted(layers.items()):
        n = sum(pq.ParquetFile(f).metadata.num_rows for f in fs)
        partes.append(f"| `{layer}` | {n:,} | {len(fs)} |".replace(",", "."))
    partes.append("")
    for layer, fs in sorted(layers.items()):
        partes.append(table_md(fs[0], {"bdgd_arquivo": "Nome do geodatabase de origem, isto é, distribuidora, código e data de referência"},
                               f"Esquema comum às {len(fs)} partes desta camada." if len(fs) > 1 else "",
                               examples=layer not in BDGD_INDIVIDUAL))
    (D / "aneel_bdgd.md").write_text("\n".join(partes).rstrip() + "\n", encoding="utf-8")
    print("escrito: data/dicionario/aneel_bdgd.md")


def stj_md():
    """STJ 'espelhos de acordaos': one Parquet per package, the whole record kept as JSON in `registro`.
    Field descriptions come from the official dictionary shipped in each package."""
    files = sorted((B / "stj_espelhos").glob("*.parquet"))
    if not files:
        return
    import csv
    ofic = sorted((B / "stj_espelhos").rglob("dicionario-espelhodoacordao.csv"))
    descs = {}
    if ofic:
        with ofic[0].open(encoding="utf-8-sig", newline="") as f:
            descs = {r["Campo"].strip(): f"{r['Nome extenso'].strip()}. {r['Descrição'].strip()}" for r in csv.DictReader(f, delimiter=";")}
    chaves = set()
    for f in files:
        lote = next(pq.ParquetFile(f).iter_batches(columns=["registro"], batch_size=2000))
        for s in lote.column(0).to_pylist():
            chaves.update(json.loads(s))
    proprias = {"arquivo_origem": "Arquivo de origem do registro no pacote do portal, no formato `<zip>:<json>` para os registros da base histórica",
                "registro": "Registro completo do acórdão, o objeto JSON original serializado com as chaves em ordem alfabética"}
    proprias.update({c: f"Cópia do campo `{c}` do registro. {descs.get(c, SEM)}" for c in ("id", "numeroRegistro", "siglaClasse", "nomeOrgaoJulgador", "dataDecisao")})
    partes = ["# Espelhos de acórdãos do Superior Tribunal de Justiça (STJ)", "",
              "Espelhos dos acórdãos da Primeira Turma, da Segunda Turma e da Primeira Seção do STJ, órgãos que julgam a matéria de direito público, inclusive desapropriação para reforma agrária e causas do INCRA, publicados no portal de dados abertos do tribunal (dadosabertos.web.stj.jus.br) sob a licença CC BY. Cada pacote traz uma base histórica em ZIP e um arquivo JSON por mês. A conversão gera um Parquet por pacote, um acórdão por linha, com o registro original inteiro na coluna `registro` e cinco colunas de conveniência copiadas dele. O espelho não tem campo de partes, e o único campo de nome é o do ministro relator, em ato oficial.", "",
              "| Arquivo | Linhas |", "| --- | --- |"]
    partes += [f"| `{f.name}` | {pq.ParquetFile(f).metadata.num_rows:,} |".replace(",", ".") for f in files]
    partes += ["", table_md(files[0], proprias, f"Esquema comum aos {len(files)} arquivos.", examples=False), "",
               "## Campos do registro", "",
               "Descrições do dicionário oficial `dicionario-espelhodoacordao.csv`, que acompanha cada pacote.", "",
               "| Campo | Descrição |", "| --- | --- |"]
    partes += [f"| `{c}` | {descs.get(c, SEM)} |" for c in sorted(chaves)]
    (D / "stj_espelhos.md").write_text("\n".join(partes).rstrip() + "\n", encoding="utf-8")
    print("escrito: data/dicionario/stj_espelhos.md")


def main():
    D.mkdir(parents=True, exist_ok=True)
    osm_md()
    cadunico_md()
    bdgd_md()
    stj_md()
    for pasta, titulo, nota, descf in FONTES:
        if pasta == "osm":
            continue
        files = sorted((B / pasta).glob("*.parquet"))
        if not files:
            continue
        dados = [f for f in files if "__" not in f.name]
        dicts = [f for f in files if "__" in f.name]
        partes = [f"# {titulo}", "", nota, ""]
        if pasta == "ibge_cnefe2022" and dados:
            partes += [table_md(dados[0], descf(dados[0]),
                                f"Esquema comum aos {len(dados)} arquivos por unidade da federação. Linhas por arquivo:"),
                       "", "| Arquivo | Linhas |", "| --- | --- |"]
            partes += [f"| `{f.name}` | {pq.ParquetFile(f).metadata.num_rows:,} |".replace(",", ".") for f in dados]
        elif pasta == "ibge_censo_agro2017" and dados:
            partes += [table_md(dados[0], descf(dados[0]), f"Esquema comum aos {len(dados)} arquivos por estado."), "",
                       "| Arquivo | Linhas |", "| --- | --- |"]
            partes += [f"| `{f.name}` | {pq.ParquetFile(f).metadata.num_rows:,} |".replace(",", ".") for f in dados]
        else:
            partes += [table_md(f, descf(f)) for f in dados]
        if dicts:
            partes += ["", "Dicionários oficiais convertidos (uma tabela por aba, células como texto): " +
                       ", ".join(f"`{f.name}`" for f in dicts) + "."]
        (D / f"{pasta}.md").write_text("\n".join(partes).rstrip() + "\n", encoding="utf-8")
        print("escrito:", f"data/dicionario/{pasta}.md")


if __name__ == "__main__":
    main()
