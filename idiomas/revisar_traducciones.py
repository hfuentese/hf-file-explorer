#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Revisa las traducciones de HF File Explorer.

Uso:
    python3 idiomas/revisar_traducciones.py           # revisa todos los idiomas
    python3 idiomas/revisar_traducciones.py fr_FR     # revisa uno
    python3 idiomas/revisar_traducciones.py --plantilla nuevo.json   # textos originales sin traducir

Extrae del código todos los textos marcados con _() y comprueba que cada
traducción conserve los marcadores {…} y %s/%d, y las etiquetas HTML.
"""
import ast
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULOS = ["HFFileExplorer.py", "forense_adquisicion.py", "certificacion_hash.py", "certificacion_core.py", "temas.py", "entrega_custodia.py", "intercambio_ui.py", "i18n.py"]
sys.path.insert(0, RAIZ)
from i18n import LANGUAGES, SOURCE  # noqa: E402


def textos_originales():
    vistos, lista = set(), []
    for m in MODULOS:
        arbol = ast.parse(open(os.path.join(RAIZ, m), encoding="utf-8").read())
        for n in ast.walk(arbol):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("_", "N_") and n.args \
                    and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
                t = n.args[0].value
                if t not in vistos:
                    vistos.add(t)
                    lista.append(t)
    return lista


def firma(s):
    return (sorted(re.findall(r"\{[^{}]*\}", s)), sorted(re.findall(r"%[sd%]", s)),
            sorted(t.lower() for t in re.findall(r"</?[a-zA-Z0-9]+", s)))


def revisar(codigo, originales):
    ruta = os.path.join(RAIZ, "idiomas", f"{codigo}.json")
    datos = json.load(open(ruta, encoding="utf-8"))
    hereda = LANGUAGES[codigo][1]
    problemas = 0
    for k, v in datos.items():
        if k.startswith("@"):
            continue
        if k not in originales:
            print(f"  [{codigo}] texto que ya no existe en el código: {k[:60]!r}")
            continue
        if firma(k) != firma(v):
            print(f"  [{codigo}] marcadores distintos: {k[:50]!r} → {v[:50]!r}")
            problemas += 1
    completo = not hereda and codigo not in ("es_419", "es_ES")
    faltan = [k for k in originales if k not in datos]
    if completo and faltan:
        print(f"  [{codigo}] faltan {len(faltan)} textos, por ejemplo: {faltan[0][:60]!r}")
        problemas += len(faltan)
    print(f"{codigo}: {len([k for k in datos if not k.startswith('@')])} textos, {problemas} problema(s)")
    return problemas


def main():
    originales = textos_originales()
    if len(sys.argv) > 2 and sys.argv[1] == "--plantilla":
        json.dump({"@language": "xx_XX", **{k: "" for k in originales}}, open(sys.argv[2], "w", encoding="utf-8"),
                  ensure_ascii=False, indent=1)
        print(f"Plantilla con {len(originales)} textos: {sys.argv[2]}")
        return 0
    codigos = sys.argv[1:] or [c for c in LANGUAGES if c != SOURCE]
    total = sum(revisar(c, set(originales)) for c in codigos)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
