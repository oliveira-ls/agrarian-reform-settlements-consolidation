"""Summary of an agent reading run: format errors, truncation, anchor rate, answer distribution and token use.

Usage: python3 resumo_agente.py SAIDA.jsonl [SEGUNDOS]
"""
import json
import sys
from collections import Counter

linhas = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8")]
n = len(linhas)
erro = sum(1 for l in linhas if l.get("erro"))
cortado = sum(1 for l in linhas if l.get("finish_reason") == "length")
validas = [l for l in linhas if not l.get("erro") and "decide_consolidacao" in l]
anc = sum(1 for l in validas if l.get("ancorado"))
ent = sum(l.get("uso", {}).get("prompt_tokens", 0) for l in linhas)
sai = sum(l.get("uso", {}).get("completion_tokens", 0) for l in linhas)
print(f"atos {n} | erros {erro} | cortados {cortado} | validos {len(validas)} | ancorados {anc} ({anc / max(len(validas), 1):.1%})")
print("respostas:", dict(Counter(l["decide_consolidacao"] for l in validas)))
print("efeito (Sim):", dict(Counter(l["efeito"] for l in validas if l["decide_consolidacao"] == "Sim")))
print("forma (Sim):", dict(Counter(l["forma"] for l in validas if l["decide_consolidacao"] == "Sim")))
print(f"tokens: entrada {ent}, saida {sai}" + (f" | {float(sys.argv[2]):.0f} s, {n / float(sys.argv[2]) * 60:.1f} atos/min" if len(sys.argv) > 2 else ""))
