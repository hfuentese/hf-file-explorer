# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano
"""Idiomas de HF File Explorer.

El texto original de la interfaz está en español de México. Cada idioma es un
archivo JSON en ``idiomas/<código>.json`` con pares «original»: «traducción».
Las variantes regionales solo guardan las diferencias y heredan del idioma base
(por ejemplo, ``en_GB`` hereda de ``en_US``).

El idioma se lee al importar este módulo, antes de construir la interfaz, para
que también se traduzcan las constantes de los módulos. Cambiarlo requiere
reiniciar el programa.
"""

import json
import os
import sys

# código: (nombre nativo, idioma del que hereda o None)
LANGUAGES = {
    "es_MX": ("Español (México)", None),
    "es_419": ("Español (Latinoamérica)", None),
    "es_ES": ("Español (España)", None),
    "en_US": ("English (United States)", None),
    "en_GB": ("English (United Kingdom)", "en_US"),
    "pt_BR": ("Português (Brasil)", None),
    "fr_FR": ("Français", None),
    "de_DE": ("Deutsch", None),
    "ru_RU": ("Русский", None),
    "zh_CN": ("简体中文", None),
}
SOURCE = "es_MX"

_DIRS = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "idiomas"),
         "/usr/share/hf-file-explorer/idiomas"]
if getattr(sys, "_MEIPASS", None):           # ejecutable de Windows (PyInstaller)
    _DIRS.insert(0, os.path.join(sys._MEIPASS, "idiomas"))
_catalog = {}
current = SOURCE


def _(text):
    """Devuelve la traducción de ``text`` en el idioma actual."""
    return _catalog.get(text, text)


def N_(text):
    """Marca un texto que NO se traduce en ese lugar (valor interno guardado)."""
    return text


def lang_dir():
    for d in _DIRS:
        if os.path.isdir(d):
            return d
    return _DIRS[0]


def _load(code):
    path = os.path.join(lang_dir(), f"{code}.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return {k: v for k, v in data.items() if isinstance(v, str) and v and not k.startswith("@")}
    except (OSError, ValueError):
        return {}


def system_language():
    """Idioma del sistema convertido al más cercano de LANGUAGES."""
    for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
        v = os.environ.get(var, "")
        if v and v not in ("C", "POSIX") and not v.startswith("C."):
            return closest(v.split(":")[0])
    try:                                  # Windows (y otros) no usan LANG: se pregunta a Qt
        from PyQt5.QtCore import QLocale
        name = QLocale.system().name()
        if name and name != "C":
            return closest(name)
    except Exception:
        pass
    return SOURCE


def closest(code):
    code = (code or "").split(".")[0].replace("-", "_")
    if code in LANGUAGES:
        return code
    base = code.split("_")[0].lower()
    region = code.split("_")[1].upper() if "_" in code else ""
    if base == "es":
        if region == "ES":
            return "es_ES"
        return "es_MX" if region in ("", "MX") else "es_419"
    if base == "en":
        return "en_GB" if region in ("GB", "UK", "IE", "AU", "NZ", "IN", "ZA") else "en_US"
    if base == "zh":
        return "zh_CN"
    for k in LANGUAGES:
        if k.split("_")[0] == base:
            return k
    return "en_US"


def saved_language():
    """Idioma guardado en la configuración («auto» = el del sistema)."""
    env = os.environ.get("HF_LANG")
    if env:
        return env
    try:
        from PyQt5.QtCore import QSettings
        return QSettings("HectorFuentes", "ExploradorDual").value("language", "auto") or "auto"
    except Exception:
        return "auto"


def set_language(code):
    global _catalog, current
    code = system_language() if code in (None, "", "auto") else closest(code)
    cat = {}
    chain = []
    c = code
    while c:
        chain.insert(0, c)
        c = LANGUAGES.get(c, (None, None))[1]
    for c in chain:
        if c != SOURCE:
            cat.update(_load(c))
    _catalog = cat
    current = code
    return code


# Textos estándar de Qt (en inglés) → texto fuente en español de este programa
QT_STANDARD = {
    "&Yes": N_("&Sí"), "&No": N_("&No"), "Yes to &All": N_("Sí a &todo"), "N&o to All": N_("N&o a todo"),
    "OK": N_("Aceptar"), "&OK": N_("&Aceptar"), "Cancel": N_("Cancelar"), "&Cancel": N_("&Cancelar"),
    "Close": N_("Cerrar"), "&Close": N_("&Cerrar"), "Apply": N_("Aplicar"), "Save": N_("Guardar"),
    "&Save": N_("&Guardar"), "Save All": N_("Guardar todo"), "Open": N_("Abrir"), "&Open": N_("&Abrir"),
    "Discard": N_("Descartar"), "Don't Save": N_("No guardar"), "Close without Saving": N_("Cerrar sin guardar"),
    "Abort": N_("Abortar"), "Retry": N_("Reintentar"), "Ignore": N_("Ignorar"), "Reset": N_("Restablecer"),
    "Restore Defaults": N_("Restaurar valores predeterminados"), "Help": N_("Ayuda"),
    "Show Details...": N_("Mostrar detalles…"), "Hide Details...": N_("Ocultar detalles…"),
    "&Undo": N_("&Deshacer"), "&Redo": N_("&Rehacer"), "Cu&t": N_("Cor&tar"), "&Copy": N_("&Copiar"),
    "&Paste": N_("&Pegar"), "Delete": N_("Eliminar"), "Select All": N_("Seleccionar todo"),
    "Copy &Link Location": N_("Copiar la &dirección del enlace"),
}


def install_qt_translator(app):
    """Traduce también los botones estándar de Qt (Aceptar, Cancelar…)."""
    try:
        from PyQt5.QtCore import QTranslator, QLibraryInfo
    except ImportError:
        return
    path = QLibraryInfo.location(QLibraryInfo.TranslationsPath)
    app._hf_translators = []

    class StdButtons(QTranslator):
        """Respaldo propio para los botones y textos estándar de Qt (Sí, No, Aceptar, Cancelar…),
        por si el sistema no tiene instaladas las traducciones de Qt (paquete qttranslations5-l10n)
        o no existen para el idioma elegido. Las de Qt, si existen, tienen prioridad."""

        def translate(self, context, source, disambiguation=None, n=-1):
            k = QT_STANDARD.get(source)
            return _(k) if k else ""

    std = StdButtons(app)
    app.installTranslator(std)          # se instala primero: las traducciones de Qt mandan si existen
    app._hf_translators.append(std)
    for name in ("qtbase", "qt"):
        t = QTranslator(app)
        if t.load(f"{name}_{current}", path) or t.load(f"{name}_{current.split('_')[0]}", path):
            app.installTranslator(t)
            app._hf_translators.append(t)
            break


set_language(saved_language())
