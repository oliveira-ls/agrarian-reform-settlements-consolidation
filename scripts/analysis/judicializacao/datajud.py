"""Minimal client of the DataJud public API (CNJ) with retry on overload. The public key, published by the CNJ, is read
from a local file given by argument and never printed nor stored in the repository."""
import json
import sys
import time
import urllib.request
from pathlib import Path

BASE = "https://api-publica.datajud.cnj.jus.br/api_publica_{}/_search"


def consultar(tribunal: str, corpo: dict, chave: str, tentativas: int = 6, espera: float = 8.0) -> dict:
    ultimo = None
    for k in range(tentativas):
        req = urllib.request.Request(BASE.format(tribunal), data=json.dumps(corpo).encode(), method="POST",
                                     headers={"Authorization": f"APIKey {chave}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                d = json.loads(r.read())
            if "error" not in d and not d.get("_shards", {}).get("failures"):
                return d
            ultimo = d
        except Exception as e:  # noqa: BLE001
            ultimo = {"erro": str(e)[:200]}
        time.sleep(espera * (k + 1))
    return ultimo or {}


if __name__ == "__main__":
    chave = Path(sys.argv[1]).read_text().strip()
    tribunal, corpo = sys.argv[2], json.loads(sys.argv[3])
    print(json.dumps(consultar(tribunal, corpo, chave), ensure_ascii=False)[:4000])
