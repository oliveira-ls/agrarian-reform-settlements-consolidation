#!/usr/bin/env python3
"""Extract public CadUnico tabulations from MDS TabCad (CECAD 2.0) for families
flagged as "Familia Assentada da Reforma Agraria" (ind_parc_mds_fam = 301).

TabCad is open without login (manual: https://manual-cecad-20.readthedocs.io/tabcad.html)
and returns aggregated, non identified counts. The login and the confidentiality
term only apply to the identified-data functions (Buscar, Baixar), never used here.

How the tool builds a query (tab_cad.php, function load_frame):
  POST multipart to https://cecad.cidadania.gov.br/tab_cad_table.php?p_tipo=absoluto
  fields: the reference-date choice (historically schema=semPBF), uf_ibge (UF IBGE code, 1-5 region, 6 Brasil),
          nome_estado, p_ibge (optional municipality IBGE code), var1 (column variable),
          var2 (optional row variable), filtros[ind_parc_mds_fam][]=301
  The answer is an HTML fragment with a family table and a person table.
  The geographic unit is a single row: municipal rows need one query per municipality.

Levels:
  --nivel uf         one query per UF and variable -> tabcad_<UF>_<var>.html
  --nivel municipio  one query per municipality and variable
                     -> tabcad_<UF>_<IBGE7>_<var>.html, or with --pares two
                     variables crossed per query -> tabcad_<UF>_<IBGE7>_<varA>_x_<varB>.html
                     (both marginals of a family-level cross equal the simple frequencies)

Politeness: strictly sequential, at least 2 s between requests, curl --max-time 60,
identified academic user agent, bounded retries with backoff. Existing files are
never overwritten, so the script can be rerun to resume.
"""

import argparse
import html
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

BASE = "https://cecad.cidadania.gov.br/"
PAGE = BASE + "tab_cad.php"
TABLE = BASE + "tab_cad_table.php?p_tipo=absoluto"
MUNI = BASE + "seleciona_municipio_brasil.php?p_ibge={uf}&ajax=true&sid=0.5"
USER_AGENT = ("Mozilla/5.0 (compatible; pesquisa-academica; IFES Cariacica e INCRA, "
              "TED 65/2023; consulta sequencial a tabulacoes publicas agregadas)")
FILTER_FIELD = "filtros[ind_parc_mds_fam][]"
FILTER_VALUE = "301"
FILTER_MARK = "Familia Assentada da Reforma Agraria"

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "data" / "raw" / "mds_cadunico"

# Bloco 2 household variables requested by the study (TabCad codes)
DEFAULT_VARS = [
    "cod_iluminacao_domic_fam",       # tipo de iluminacao
    "cod_abaste_agua_domic_fam",      # forma de abastecimento de agua
    "cod_agua_canalizada_fam",        # agua canalizada no domicilio
    "cod_escoa_sanitario_domic_fam",  # forma de escoamento sanitario
    "cod_banheiro_domic_fam",         # existencia de banheiro
    "cod_destino_lixo_domic_fam",     # forma de coleta (destino) do lixo
    "cod_material_domic_fam",         # material das paredes externas
    "cod_material_piso_fam",          # material do piso
    "cod_calcamento_domic_fam",       # calcamento em frente ao domicilio
]
OPTIONAL_VARS = ["cod_local_domic_fam", "cod_especie_domic_fam"]


class Client:
    """Sequential curl client with a minimum interval between requests."""

    def __init__(self, interval, max_time, retries, cookie_jar):
        self.interval = max(2.0, interval)
        self.max_time = max_time
        self.retries = retries
        self.cookie_jar = cookie_jar
        self.last = 0.0
        self.count = 0

    def _wait(self):
        delta = time.monotonic() - self.last
        if delta < self.interval:
            time.sleep(self.interval - delta)

    def request(self, url, form=None):
        for attempt in range(self.retries + 1):
            self._wait()
            cmd = ["curl", "-sS", "--max-time", str(self.max_time), "--connect-timeout", "30",
                   "-A", USER_AGENT, "-c", self.cookie_jar, "-b", self.cookie_jar,
                   "-e", PAGE, "-w", "\n__HTTP__%{http_code}"]
            for key, value in form or []:
                cmd += ["--form-string", f"{key}={value}"]
            cmd.append(url)
            proc = subprocess.run(cmd, capture_output=True)
            self.last = time.monotonic()
            self.count += 1
            body, _, code = proc.stdout.rpartition(b"\n__HTTP__")
            if proc.returncode == 0 and code.strip() == b"200":
                return body
            print(f"  aviso: tentativa {attempt + 1} falhou (curl={proc.returncode}, "
                  f"http={code.decode(errors='replace').strip()}) {proc.stderr.decode(errors='replace').strip()}",
                  file=sys.stderr)
            if attempt < self.retries:
                time.sleep(30 * (attempt + 1))
        return None


MONTH_YEAR = re.compile(r"\b([A-Za-zçÇ]+ \d{4})\b")


def parse_page(text):
    """Return UF list [(code, sigla, label)] and the reference-date choices
    [(field, value, label)] offered by the page, read from each input followed by a label."""
    ufs = [(m.group(1), m.group(2), f"{m.group(2)} - {m.group(3).strip()}")
           for m in re.finditer(r"<option\s+value='(\d{2})'>([A-Z]{2}) - ([^<]+)", text)]
    choices = []
    for m in re.finditer(r"<input\b([^>]*)>\s*<label[^>]*>([^<]+)</label>", text):
        attrs, label = m.group(1), html.unescape(m.group(2)).strip()
        name = re.search(r"name=['\"]([^'\"]+)['\"]", attrs)
        value = re.search(r"value=['\"]([^'\"]+)['\"]", attrs)
        if name and value and MONTH_YEAR.search(label) and "filtros" not in name.group(1):
            choices.append((name.group(1), value.group(1), label))
    return ufs, choices


def pick_reference(choices, wanted):
    """Choice whose label carries the wanted month and year, or None."""
    hits = [c for c in choices if wanted.lower() in c[2].lower()]
    return hits[0] if hits else None


def parse_municipalities(text):
    return [(m.group(1), html.unescape(m.group(2)).strip())
            for m in re.finditer(r"<option\s+value='(\d{7})'>([^<]+)</option>", text)]


def valid(body, reference):
    """The page used to name the filter (FILTER_MARK); since 08/10/2026 it prints the
    "Filtros aplicados" header with an empty label. The header proves a filter was applied,
    and canary() proves at start-up that it is still the settled-families filter."""
    text = body.decode("utf-8-sig", errors="replace")
    return ((FILTER_MARK in text or "Filtros aplicados" in text) and "TABULACAO PARA FAM" in text
            and "<table" in text
            and re.search(r"Refer\w*ncia:\s*(?:</b>)?\s*" + re.escape(reference), text) is not None)


def table_text(body):
    """Numbers of the family table, without markup, to compare two answers."""
    text = html.unescape(body.decode("utf-8-sig", errors="replace") if isinstance(body, bytes) else body)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    start = text.find("TABULACAO PARA FAM")
    end = text.find("*Aten", start)
    return text[start:end].strip()


def canary(client, args, ufs):
    """Repeat one query already saved and require the same table: guards against a change in
    the meaning of the filter that the page no longer names."""
    saved = sorted(OUT_DIR.glob("tabcad_*_[0-9][0-9][0-9][0-9][0-9][0-9][0-9]_cod_calcamento_domic_fam.html"))
    if not saved:
        return True
    path = saved[0]
    sigla, ibge = path.stem.split("_")[1:3]
    uf = next((u for u in ufs if u[1] == sigla), None)
    if uf is None:
        return False
    form = [(args.campo_data, args.valor_data), ("uf_ibge", uf[0]), ("nome_estado", uf[2]),
            ("p_ibge", ibge), ("nome_municipio", ""), ("var1", "cod_calcamento_domic_fam"), ("var2", ""),
            (FILTER_FIELD, FILTER_VALUE)]
    body = client.request(TABLE, form)
    ok = body is not None and valid(body, args.referencia) and table_text(body) == table_text(path.read_bytes())
    print(f"controle com {path.name}: {'igual ao arquivo salvo' if ok else 'DIFERENTE do arquivo salvo'}", flush=True)
    return ok


def save_atomic(path, body):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=".part_", suffix=path.suffix)
    with os.fdopen(fd, "wb") as fh:
        fh.write(body)
    if path.exists():  # never overwrite, even under a race
        os.unlink(tmp)
        return False
    os.replace(tmp, path)
    return True


def build_jobs(args, client, ufs):
    """Yield (output path, form fields) for every query of the run."""
    variables = args.variaveis
    groups = ([variables[i:i + 2] for i in range(0, len(variables), 2)] if args.pares
              else [[v] for v in variables])
    allowed = None
    if args.municipios:
        allowed = {line.strip()[:7] for line in Path(args.municipios).read_text().splitlines()
                   if line.strip()[:7].isdigit()}
    for code, sigla, label in ufs:
        base = [(args.campo_data, args.valor_data), ("uf_ibge", code), ("nome_estado", label)]
        if args.nivel == "uf":
            units = [(None, None)]
        else:
            body = client.request(MUNI.format(uf=code))
            if body is None:
                print(f"falha: lista de municipios de {sigla}", file=sys.stderr)
                continue
            units = parse_municipalities(body.decode("utf-8", errors="replace"))
            if allowed is not None:
                units = [u for u in units if u[0] in allowed]
        for ibge, name in units:
            geo = base + ([("p_ibge", ibge), ("nome_municipio", name)] if ibge else [])
            for group in groups:
                tag = "_x_".join(group)
                stem = f"tabcad_{sigla}_{ibge}_{tag}" if ibge else f"tabcad_{sigla}_{tag}"
                form = geo + [("var1", group[0]), ("var2", group[1] if len(group) > 1 else ""),
                              (FILTER_FIELD, FILTER_VALUE)]
                yield OUT_DIR / f"{stem}.html", form


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--nivel", choices=["uf", "municipio"], default="uf")
    ap.add_argument("--ufs", default="", help="siglas separadas por virgula (padrao: todas)")
    ap.add_argument("--municipios", default="", help="arquivo com codigos IBGE de 7 digitos, um por linha")
    ap.add_argument("--variaveis", default=",".join(DEFAULT_VARS),
                    help=f"codigos TabCad separados por virgula (opcionais: {','.join(OPTIONAL_VARS)})")
    ap.add_argument("--pares", action="store_true", help="cruza duas variaveis por consulta")
    ap.add_argument("--referencia", default="Agosto 2026",
                    help="mes de referencia exigido, como aparece no TabCad (padrao: Agosto 2026)")
    ap.add_argument("--aguardar-horas", type=float, default=0,
                    help="se a referencia nao estiver disponivel, verifica a cada 30 min por ate N horas")
    ap.add_argument("--intervalo", type=float, default=2.0, help="segundos entre requisicoes (minimo 2)")
    ap.add_argument("--max-time", type=int, default=60)
    ap.add_argument("--tentativas", type=int, default=2, help="novas tentativas por consulta")
    ap.add_argument("--simular", action="store_true", help="lista as consultas pendentes sem executar")
    args = ap.parse_args()
    args.variaveis = [v.strip() for v in args.variaveis.split(",") if v.strip()]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    with tempfile.TemporaryDirectory() as tmpdir:
        client = Client(args.intervalo, args.max_time, args.tentativas, str(Path(tmpdir) / "cookies.txt"))
        deadline = time.monotonic() + args.aguardar_horas * 3600
        while True:
            page = client.request(PAGE)
            if page is None:
                sys.exit("falha ao abrir tab_cad.php")
            ufs, choices = parse_page(page.decode("utf-8", errors="replace"))
            chosen = pick_reference(choices, args.referencia)
            if chosen:
                break
            offered = "; ".join(c[2] for c in choices) or "nenhuma"
            if choices or time.monotonic() >= deadline:
                # another month on offer, or the wait ran out: stop rather than mix references
                sys.exit(f"referencia {args.referencia} indisponivel no TabCad (oferecidas: {offered})")
            print(f"{time.strftime('%Y-%m-%d %H:%M')} sem referencia na pagina, nova verificacao em 30 min",
                  flush=True)
            time.sleep(1800)
        args.campo_data, args.valor_data, reference = chosen
        wanted = {s.strip().upper() for s in args.ufs.split(",") if s.strip()}
        ufs = [u for u in ufs if not wanted or u[1] in wanted]
        print(f"referencia ({args.campo_data}={args.valor_data}): {reference} | UFs: {len(ufs)} | nivel: {args.nivel}",
              flush=True)
        if not args.simular and not canary(client, args, ufs):
            sys.exit("consulta de controle diferente do arquivo salvo: filtro ou dados mudaram, extracao interrompida")

        done = skipped = failed = 0
        for path, form in build_jobs(args, client, ufs):
            if path.exists():
                skipped += 1
                continue
            if args.simular:
                print(f"pendente: {path.name}")
                continue
            t0 = time.monotonic()
            body = client.request(TABLE, form)
            if body is None or not valid(body, args.referencia):
                failed += 1
                print(f"falha: {path.name}", file=sys.stderr)
                continue
            if save_atomic(path, body):
                done += 1
            print(f"ok: {path.name} ({len(body)} bytes, {time.monotonic() - t0:.1f} s)", flush=True)

    print(f"salvos={done} existentes={skipped} falhas={failed} requisicoes={client.count} "
          f"tempo={time.monotonic() - started:.0f} s")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
