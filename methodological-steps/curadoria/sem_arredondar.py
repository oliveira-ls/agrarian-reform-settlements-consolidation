"""Runs a chain script with round(x, n) for n >= CASAS disabled (CASAS is 4 unless --casas says otherwise), to read
the unrounded value behind a number that the conferidor reports as ambiguo. Modules imported by the script that also
round (such as causas/estima.py) are patched when their directory is given with --modulo.

Usage: python3 sem_arredondar.py [--casas N] [--modulo DIR:NOME ...] SCRIPT ARGS...   (run from the root of the front repository)
"""
import builtins
import importlib
import runpy
import sys

args = sys.argv[1:]
casas = 4
if args and args[0] == "--casas":
    casas, args = int(args[1]), args[2:]


def r(x, n=None):
    return x if (n is not None and n >= casas) else builtins.round(x, n)


while args and args[0] == "--modulo":
    pasta, nome = args[1].split(":")
    sys.path.insert(0, pasta)
    importlib.import_module(nome).round = r
    args = args[2:]
sys.argv = args
runpy.run_path(args[0], init_globals={"round": r}, run_name="__main__")
