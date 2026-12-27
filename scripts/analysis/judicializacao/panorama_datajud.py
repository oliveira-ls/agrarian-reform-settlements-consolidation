"""Agrarian reform litigation in the federal courts from the DataJud public API (CNJ), metadata only: filing year by
true calendar year, handling the two encodings found in DataJud (ISO dates, and the
YYYYMMDDhhmmss string indexed as if it were epoch milliseconds), and the agrarian reform cases that also carry an
infrastructure subject or the public civil action class.

The public API key is published by the CNJ and read from a local file, never stored in the repository.
Usage: python3 panorama_datajud.py CHAVE_FILE OUT.json
"""
import collections
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from datajud import consultar  # noqa: E402

TRIBUNAIS = ["trf1", "trf2", "trf3", "trf4", "trf5", "trf6", "stj"]
RA = [11873, 10124]
ANOS = list(range(1990, 2027))
CRUZA = ["Fornecimento de Energia Elétrica", "Energia Elétrica", "Saneamento", "Água e/ou Esgoto", "Obrigação de Fazer / Não Fazer",
         "Conflito fundiário coletivo rural", "Esbulho / Turbação / Ameaça", "Reintegração de Posse", "Crédito Rural", "Crédito Extraordinário",
         "Nulidade de ato administrativo", "Apuração de Irregularidade no Serviço Público", "Inquérito / Processo / Recurso Administrativo"]


def ms(dt: datetime) -> int:
    return int(dt.replace(tzinfo=timezone.utc).timestamp() * 1000)


faixas = []
for a in ANOS:
    faixas.append({"key": f"iso_{a}", "from": ms(datetime(a, 1, 1)), "to": ms(datetime(a + 1, 1, 1))})
    faixas.append({"key": f"num_{a}", "from": a * 10**10 + 101000000, "to": (a + 1) * 10**10 + 101000000})

chave = Path(sys.argv[1]).read_text().strip()
ano, acp, cruz, total = collections.Counter(), collections.Counter(), collections.Counter(), 0
for t in TRIBUNAIS:
    corpo = {"size": 0, "track_total_hits": True, "query": {"terms": {"assuntos.codigo": RA}},
             "aggs": {"ano": {"range": {"field": "dataAjuizamento", "keyed": False, "ranges": faixas}},
                      "acp": {"filter": {"term": {"classe.nome.keyword": "Ação Civil Pública"}}},
                      **{f"c{i}": {"filter": {"term": {"assuntos.nome.keyword": n}}} for i, n in enumerate(CRUZA)}}}
    d = consultar(t, corpo, chave)
    a = d.get("aggregations", {})
    total += d.get("hits", {}).get("total", {}).get("value", 0)
    for b in a.get("ano", {}).get("buckets", []):
        ano[int(b["key"].split("_")[1])] += b["doc_count"]
    acp[t] = a.get("acp", {}).get("doc_count", 0)
    for i, n in enumerate(CRUZA):
        cruz[n] += a.get(f"c{i}", {}).get("doc_count", 0)
    print(t, "ok" if a else str(d)[:200], flush=True)
saida = {"total": total, "datados": sum(ano.values()), "ano": sorted(ano.items()), "acp_por_tribunal": dict(acp), "cruzamentos": cruz.most_common()}
Path(sys.argv[2]).write_text(json.dumps(saida, ensure_ascii=False, indent=1))
print(json.dumps(saida, ensure_ascii=False))
