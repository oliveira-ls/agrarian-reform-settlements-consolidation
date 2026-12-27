"""Query the DOU web index (in.gov.br, Section 1) for exact phrases per year and store every hit as JSON lines."""
import json, re, subprocess, sys, time, urllib.parse
FRASES = ["declarar consolidado", "declara consolidado", "declarou consolidado", "considerar consolidado",
          "consolidação do Projeto de Assentamento", "consolidação dos Projetos de Assentamento",
          "consolidação de Projeto de Assentamento", "consolidados os Projetos de Assentamento",
          "afastar a consolidação", "afastamento da consolidação", "anular a consolidação",
          "Resolução de consolidação", "portaria de consolidação"]
out = open(sys.argv[1], "w", encoding="utf-8")
for ano in range(2018, 2027):
    for f in FRASES:
        url = ("https://www.in.gov.br/consulta/-/buscar/dou?q=" + urllib.parse.quote(f'"{f}"') +
               f"&s=do1&exactDate=personalizado&sortType=0&delta=75&publishFrom=01-01-{ano}&publishTo=31-12-{ano}")
        try:
            h = subprocess.run(["curl", "-sSL", "--max-time", "45", "--connect-timeout", "20", "-A", "Mozilla/5.0", url],
                               capture_output=True, timeout=60).stdout.decode("utf-8", "ignore")
            js = json.loads(re.search(r"BuscaDouPortlet_params\" type=\"application/json\">(.*?)</script>", h, re.S).group(1))["jsonArray"]
        except Exception as e:
            print(ano, f, "falhou", e, flush=True); js = []
        for x in js:
            out.write(json.dumps({"ano_busca": ano, "frase": f, "data": x.get("pubDate"), "titulo": x.get("title"),
                                  "slug": x.get("urlTitle"), "orgao": x.get("hierarchyStr"), "trecho": re.sub(r"<[^>]+>", "", x.get("content", ""))},
                                 ensure_ascii=False) + "\n")
        print(ano, f, len(js), flush=True)
        time.sleep(1)
