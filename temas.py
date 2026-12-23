# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano
"""Temas de HF File Explorer.

Un tema es un conjunto de colores (y, opcionalmente, una fuente) guardado como JSON
con extensión .hftema. Hay temas incluidos, temas del usuario (que se pueden crear,
editar, importar y exportar) y un convertidor de temas de Directory Opus (.dlt).

Un .dlt de Directory Opus es un ZIP con un archivo theme.xml que contiene una lista
de colores con nombre (fd_background_source, foldertree_unsel_text, …). Aquí se
traducen a los colores de este programa; los que falten se completan con el tema
claro u oscuro según corresponda.
"""

import io
import json
import os
import re
import urllib.request
import zipfile
import xml.etree.ElementTree as ET

from PyQt5.QtCore import QStandardPaths
from PyQt5.QtGui import QColor, QIcon, QPainter, QPalette, QPixmap

from i18n import _, N_
import iconos_ui

EXT = ".hftema"

# Colores que define un tema: clave → etiqueta (para el editor)
ROLES = [
    ("window", N_("Fondo de la ventana")),
    ("window_text", N_("Texto de la ventana")),
    ("base", N_("Fondo de la lista de archivos")),
    ("alt_base", N_("Fondo de filas alternas")),
    ("file_text", N_("Texto de archivos")),
    ("folder_text", N_("Texto de carpetas")),
    ("hidden_text", N_("Texto de archivos ocultos")),
    ("selection", N_("Fondo de la selección")),
    ("selection_text", N_("Texto de la selección")),
    ("tree_bg", N_("Fondo del árbol de carpetas")),
    ("tree_text", N_("Texto del árbol de carpetas")),
    ("header_bg", N_("Fondo de los encabezados de columna")),
    ("header_text", N_("Texto de los encabezados de columna")),
    ("tab_bg", N_("Pestaña inactiva")),
    ("tab_text", N_("Texto de pestaña inactiva")),
    ("tab_sel_bg", N_("Pestaña activa")),
    ("tab_sel_text", N_("Texto de pestaña activa")),
    ("menubar_bg", N_("Fondo de la barra de menús")),
    ("menubar_text", N_("Texto de la barra de menús")),
    ("brand", N_("Nombre del programa en la barra de menús")),
    ("toolbar_bg", N_("Fondo de la barra de herramientas")),
    ("statusbar_bg", N_("Fondo de la barra de estado")),
    ("statusbar_text", N_("Texto de la barra de estado")),
    ("button", N_("Fondo de los botones")),
    ("button_text", N_("Texto de los botones")),
    ("icon", N_("Color de los iconos")),
    ("accent", N_("Color de acento (foco y bordes)")),
    ("border", N_("Bordes")),
    ("tooltip_bg", N_("Fondo de las ayudas emergentes")),
    ("tooltip_text", N_("Texto de las ayudas emergentes")),
    ("link", N_("Enlaces")),
]
ROLE_KEYS = [k for k, _l in ROLES]
# Colores que no traen los temas anteriores ni los de Directory Opus: se toman de otro del mismo tema
DERIVED = {"menubar_bg": "window", "menubar_text": "window_text", "brand": "accent"}

LIGHT = {
    "window": "#f3f4f6", "window_text": "#111827", "base": "#ffffff", "alt_base": "#f7f8fa",
    "file_text": "#111827", "folder_text": "#1e3a8a", "hidden_text": "#8b93a1",
    "selection": "#cfe0ff", "selection_text": "#0b1220", "tree_bg": "#ffffff", "tree_text": "#1f2937",
    "header_bg": "#eef0f4", "header_text": "#1f2937", "tab_bg": "#e5e7eb", "tab_text": "#374151",
    "tab_sel_bg": "#ffffff", "tab_sel_text": "#111827", "toolbar_bg": "#f3f4f6",
    "statusbar_bg": "#e9ebef", "statusbar_text": "#1f2937", "button": "#ffffff", "button_text": "#1f2937",
    "icon": "#374151", "accent": "#4f46e5", "border": "#9ca3af", "tooltip_bg": "#111827",
    "tooltip_text": "#f9fafb", "link": "#1d4ed8",
}
DARK = {
    "window": "#25262b", "window_text": "#ececf0", "base": "#1a1b1f", "alt_base": "#202126",
    "file_text": "#e8e8ee", "folder_text": "#9ec5ff", "hidden_text": "#7d7f88",
    "selection": "#3b3f9e", "selection_text": "#ffffff", "tree_bg": "#1e1f24", "tree_text": "#e2e2e8",
    "header_bg": "#2d2f36", "header_text": "#e5e5ea", "tab_bg": "#2a2c33", "tab_text": "#b8bac4",
    "tab_sel_bg": "#3a3d47", "tab_sel_text": "#ffffff", "toolbar_bg": "#25262b",
    "statusbar_bg": "#1f2025", "statusbar_text": "#d4d4dc", "button": "#40434e", "button_text": "#f5f5f8",
    "icon": "#dcdce4", "accent": "#818cf8", "border": "#6b6f80", "tooltip_bg": "#373942",
    "tooltip_text": "#f0f0f4", "link": "#7db4ff",
}


def _t(tid, name, dark, colors, author="HF File Explorer", font=None):
    base = dict(DARK if dark else LIGHT)
    base.update(colors)
    for k, src in DERIVED.items():
        base.setdefault(k, base[src])
    return {"id": tid, "name": name, "author": author, "dark": dark, "colors": base, "font": font or {},
            "builtin": True}


# Tema base. HF File Explorer es de la misma familia que HexaForensic (verde) y BioClave (morado):
# comparten la barra superior azul marino, los fondos y los grises; cada programa tiene su color.
HF_BLUE, HF_BLUE_DARK = "hf_azul", "hf_azul_oscuro"

# Temas incluidos. Los colores de Dracula, Nord y Solarized son paletas libres (licencia MIT).
BUILTIN = [
    _t(HF_BLUE, N_("HF Azul"), False, {
        "window": "#f4f6f9", "window_text": "#1e293b", "base": "#ffffff", "alt_base": "#f8fafc",
        "file_text": "#1e293b", "folder_text": "#1d4ed8", "hidden_text": "#8a97a8",
        "selection": "#dbeafe", "selection_text": "#0f172a", "tree_bg": "#ffffff", "tree_text": "#1e293b",
        "header_bg": "#f1f5f9", "header_text": "#1e293b", "tab_bg": "#e8ecf1", "tab_text": "#475569",
        "tab_sel_bg": "#ffffff", "tab_sel_text": "#1d4ed8", "menubar_bg": "#0f172a", "menubar_text": "#e2e8f0",
        "brand": "#60a5fa", "toolbar_bg": "#ffffff", "statusbar_bg": "#e8ecf1", "statusbar_text": "#475569",
        "button": "#ffffff", "button_text": "#1e293b", "icon": "#1d4ed8", "accent": "#1d4ed8",
        "border": "#cbd5e1", "tooltip_bg": "#0f172a", "tooltip_text": "#f1f5f9", "link": "#1d4ed8"}),
    _t(HF_BLUE_DARK, N_("HF Azul oscuro"), True, {
        "window": "#172033", "window_text": "#e2e8f0", "base": "#111a2b", "alt_base": "#152034",
        "file_text": "#e2e8f0", "folder_text": "#93c5fd", "hidden_text": "#718096",
        "selection": "#1e4fa8", "selection_text": "#ffffff", "tree_bg": "#111a2b", "tree_text": "#dbe3ee",
        "header_bg": "#1e293b", "header_text": "#e2e8f0", "tab_bg": "#1e293b", "tab_text": "#a9b6c8",
        "tab_sel_bg": "#2b3a53", "tab_sel_text": "#ffffff", "menubar_bg": "#0b1120", "menubar_text": "#e2e8f0",
        "brand": "#60a5fa", "toolbar_bg": "#1b263a", "statusbar_bg": "#0f172a", "statusbar_text": "#b6c2d2",
        "button": "#2b3a53", "button_text": "#f1f5f9", "icon": "#93c5fd", "accent": "#3b82f6",
        "border": "#475569", "tooltip_bg": "#2b3a53", "tooltip_text": "#f1f5f9", "link": "#93c5fd"}),
    _t("claro", N_("Claro"), False, {}),
    _t("oscuro", N_("Oscuro"), True, {}),
    _t("win11_claro", N_("Windows 11 claro"), False, {
        "window": "#f3f3f3", "base": "#ffffff", "alt_base": "#fafafa", "selection": "#cce8ff",
        "selection_text": "#000000", "folder_text": "#1a1a1a", "file_text": "#1a1a1a", "tree_bg": "#f7f7f7",
        "header_bg": "#ffffff", "tab_bg": "#ebebeb", "tab_sel_bg": "#ffffff", "toolbar_bg": "#f3f3f3",
        "statusbar_bg": "#f3f3f3", "accent": "#0067c0", "icon": "#2b2b2b", "link": "#0067c0"}),
    _t("win11_oscuro", N_("Windows 11 oscuro"), True, {
        "window": "#202020", "base": "#191919", "alt_base": "#1e1e1e", "selection": "#0f4a85",
        "selection_text": "#ffffff", "folder_text": "#ffffff", "file_text": "#f2f2f2", "tree_bg": "#1c1c1c",
        "header_bg": "#202020", "tab_bg": "#2b2b2b", "tab_sel_bg": "#383838", "toolbar_bg": "#202020",
        "statusbar_bg": "#202020", "accent": "#4cc2ff", "icon": "#e6e6e6", "link": "#4cc2ff"}),
    _t("dracula", "Dracula", True, {
        "window": "#21222c", "window_text": "#f8f8f2", "base": "#282a36", "alt_base": "#2d2f3d",
        "file_text": "#f8f8f2", "folder_text": "#bd93f9", "hidden_text": "#6272a4", "selection": "#44475a",
        "selection_text": "#50fa7b", "tree_bg": "#282a36", "tree_text": "#bd93f9", "header_bg": "#44475a",
        "header_text": "#f8f8f2", "tab_bg": "#282a36", "tab_text": "#bd93f9", "tab_sel_bg": "#454b83",
        "tab_sel_text": "#f8f8f2", "toolbar_bg": "#21222c", "statusbar_bg": "#44475a", "statusbar_text": "#ff79c6",
        "button": "#44475a", "button_text": "#f8f8f2", "icon": "#f8f8f2", "accent": "#ff79c6",
        "border": "#6272a4", "tooltip_bg": "#44475a", "tooltip_text": "#f8f8f2", "link": "#8be9fd"}),
    _t("nord", "Nord", True, {
        "window": "#2e3440", "window_text": "#eceff4", "base": "#3b4252", "alt_base": "#404859",
        "file_text": "#e5e9f0", "folder_text": "#88c0d0", "hidden_text": "#7b88a1", "selection": "#5e81ac",
        "selection_text": "#eceff4", "tree_bg": "#3b4252", "tree_text": "#d8dee9", "header_bg": "#434c5e",
        "header_text": "#eceff4", "tab_bg": "#3b4252", "tab_text": "#d8dee9", "tab_sel_bg": "#4c566a",
        "tab_sel_text": "#eceff4", "toolbar_bg": "#2e3440", "statusbar_bg": "#3b4252", "statusbar_text": "#d8dee9",
        "button": "#434c5e", "button_text": "#eceff4", "icon": "#d8dee9", "accent": "#88c0d0",
        "border": "#4c566a", "tooltip_bg": "#4c566a", "tooltip_text": "#eceff4", "link": "#81a1c1"}),
    _t("solarized_claro", N_("Solarized claro"), False, {
        "window": "#eee8d5", "window_text": "#073642", "base": "#fdf6e3", "alt_base": "#f7f0dc",
        "file_text": "#586e75", "folder_text": "#268bd2", "hidden_text": "#93a1a1", "selection": "#d8d1bc",
        "selection_text": "#073642", "tree_bg": "#fdf6e3", "tree_text": "#586e75", "header_bg": "#eee8d5",
        "header_text": "#073642", "tab_bg": "#eee8d5", "tab_text": "#657b83", "tab_sel_bg": "#fdf6e3",
        "tab_sel_text": "#073642", "toolbar_bg": "#eee8d5", "statusbar_bg": "#eee8d5", "statusbar_text": "#586e75",
        "button": "#fdf6e3", "button_text": "#073642", "icon": "#586e75", "accent": "#cb4b16",
        "border": "#93a1a1", "tooltip_bg": "#073642", "tooltip_text": "#eee8d5", "link": "#268bd2"}),
    _t("alto_contraste", N_("Alto contraste"), True, {
        "window": "#000000", "window_text": "#ffffff", "base": "#000000", "alt_base": "#0d0d0d",
        "file_text": "#ffffff", "folder_text": "#ffff00", "hidden_text": "#bfbfbf", "selection": "#00ffff",
        "selection_text": "#000000", "tree_bg": "#000000", "tree_text": "#ffffff", "header_bg": "#000000",
        "header_text": "#ffff00", "tab_bg": "#000000", "tab_text": "#ffffff", "tab_sel_bg": "#ffff00",
        "tab_sel_text": "#000000", "toolbar_bg": "#000000", "statusbar_bg": "#000000", "statusbar_text": "#ffffff",
        "button": "#000000", "button_text": "#ffffff", "icon": "#ffffff", "accent": "#00ffff",
        "border": "#ffffff", "tooltip_bg": "#ffffff", "tooltip_text": "#000000", "link": "#00ffff"}),
]
SYSTEM_ID = "sistema"
# Nombres de los temas de versiones anteriores
LEGACY = {"Sistema": SYSTEM_ID, "Claro": "claro", "Oscuro": "oscuro"}


# ---------------------------------------------------------------- colores
def luminance(hexcol):
    c = QColor(hexcol)
    def ch(v):
        v /= 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(c.red()) + 0.7152 * ch(c.green()) + 0.0722 * ch(c.blue())


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable_on(bg, preferred):
    """Devuelve preferred si se lee bien sobre bg; si no, blanco o negro (el que contraste más)."""
    if contrast(bg, preferred) >= 3.0:
        return preferred
    return "#ffffff" if contrast(bg, "#ffffff") >= contrast(bg, "#000000") else "#000000"


def mix(a, b, t):
    ca, cb = QColor(a), QColor(b)
    return QColor(round(ca.red() + (cb.red() - ca.red()) * t), round(ca.green() + (cb.green() - ca.green()) * t),
                  round(ca.blue() + (cb.blue() - ca.blue()) * t)).name()


def normalize(theme):
    """Completa colores faltantes, corrige formatos y asegura que el texto se lea."""
    dark = bool(theme.get("dark"))
    cols = dict(DARK if dark else LIGHT)
    cols.update(dict.fromkeys(DERIVED, ""))
    for k, v in (theme.get("colors") or {}).items():
        if k in cols and isinstance(v, str) and QColor(v[:7]).isValid():
            cols[k] = QColor(v[:7]).name()
    for k, src in DERIVED.items():
        cols[k] = cols[k] or cols[src]
    # Legibilidad mínima de los pares principales
    for fg, bg in (("file_text", "base"), ("folder_text", "base"), ("selection_text", "selection"),
                   ("tree_text", "tree_bg"), ("header_text", "header_bg"), ("tab_text", "tab_bg"),
                   ("tab_sel_text", "tab_sel_bg"), ("statusbar_text", "statusbar_bg"),
                   ("button_text", "button"), ("window_text", "window"), ("tooltip_text", "tooltip_bg"),
                   ("menubar_text", "menubar_bg"), ("brand", "menubar_bg"),
                   ("icon", "toolbar_bg")):
        cols[fg] = readable_on(cols[bg], cols[fg])
    if contrast(cols["hidden_text"], cols["base"]) < 1.8:
        cols["hidden_text"] = mix(cols["file_text"], cols["base"], 0.45)
    out = dict(theme)
    out["colors"] = cols
    out["dark"] = dark
    out.setdefault("font", {})
    out.setdefault("name", _("Tema sin nombre"))
    return out


# ---------------------------------------------------------------- archivos de temas
def user_dir():
    base = QStandardPaths.writableLocation(QStandardPaths.GenericConfigLocation) or os.path.expanduser("~/.config")
    d = os.path.join(base, "hf-file-explorer", "temas")
    os.makedirs(d, exist_ok=True)
    return d


def slug(name):
    s = re.sub(r"[^\w\-]+", "_", name.strip().lower(), flags=re.UNICODE).strip("_")
    return s or "tema"


def load_user_themes():
    out = []
    d = user_dir()
    for fn in sorted(os.listdir(d)):
        if not fn.endswith(EXT):
            continue
        try:
            with open(os.path.join(d, fn), encoding="utf-8") as f:
                t = json.load(f)
            t["id"] = "u:" + fn[:-len(EXT)]
            t["builtin"] = False
            out.append(normalize(t))
        except (OSError, ValueError):
            continue
    return out


def all_themes():
    return [normalize(t) for t in BUILTIN] + load_user_themes()


def find(theme_id):
    for t in all_themes():
        if t["id"] == theme_id:
            return t
    return None


def save_user_theme(theme, theme_id=None):
    """Guarda un tema del usuario y devuelve su id."""
    t = normalize(theme)
    if theme_id and theme_id.startswith("u:"):
        stem = theme_id[2:]
    else:
        stem = slug(t["name"])
        n, cand = 2, stem
        while os.path.exists(os.path.join(user_dir(), cand + EXT)):
            cand = f"{stem}_{n}"
            n += 1
        stem = cand
    data = {k: t[k] for k in ("name", "author", "dark", "colors", "font") if k in t}
    for k in ("source", "notes"):
        if t.get(k):
            data[k] = t[k]
    data["format"] = "hf-file-explorer-theme/1"
    with open(os.path.join(user_dir(), stem + EXT), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return "u:" + stem


def delete_user_theme(theme_id):
    if theme_id.startswith("u:"):
        try:
            os.remove(os.path.join(user_dir(), theme_id[2:] + EXT))
        except OSError:
            pass


def export_theme(theme, path):
    t = normalize(theme)
    data = {k: t[k] for k in ("name", "author", "dark", "colors", "font") if k in t}
    data["format"] = "hf-file-explorer-theme/1"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class ThemeError(Exception):
    pass


def import_file(path):
    """Importa un .hftema (JSON) o un .dlt de Directory Opus. Devuelve el tema (sin guardar)."""
    with open(path, "rb") as f:
        data = f.read()
    return import_bytes(data, os.path.basename(path))


def import_bytes(data, name_hint=""):
    if data[:2] == b"PK":
        return convert_opus_dlt(data, name_hint)
    try:
        t = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError):
        raise ThemeError(_("El archivo no es un tema de HF File Explorer (.hftema) ni de Directory Opus (.dlt)."))
    if not isinstance(t, dict) or not isinstance(t.get("colors"), dict):
        raise ThemeError(_("El archivo no es un tema de HF File Explorer (.hftema) ni de Directory Opus (.dlt)."))
    t.pop("id", None)
    t.pop("builtin", None)
    return normalize(t)


MAX_DOWNLOAD = 20 * 1024 * 1024


def import_url(url):
    """Descarga un tema (.dlt o .hftema) desde un enlace."""
    url = url.strip()
    if not re.match(r"^https?://", url, re.I):
        raise ThemeError(_("El enlace debe empezar con http:// o https://"))
    req = urllib.request.Request(url, headers={"User-Agent": "HF-File-Explorer"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = r.read(MAX_DOWNLOAD + 1)
    except Exception as e:
        raise ThemeError(_("No se pudo descargar el tema: {e}").format(e=e))
    if len(data) > MAX_DOWNLOAD:
        raise ThemeError(_("El archivo es demasiado grande para ser un tema."))
    if data[:15].lstrip().lower().startswith(b"<!doctype") or data[:6].lower() == b"<html>":
        raise ThemeError(_("El enlace abre una página web, no un archivo de tema. Use el enlace directo "
                           "al archivo .dlt (clic derecho sobre el archivo adjunto → Copiar enlace)."))
    name = url.rstrip("/").split("/")[-1].split("?")[0]
    t = import_bytes(data, name)
    t["source"] = url
    return t


# ---------------------------------------------------------------- convertidor de Directory Opus
# Color de Opus (en orden de preferencia) → color de este programa
OPUS_MAP = {
    "base": ["fd_background_source", "fd_files_unselected_background"],
    "alt_base": ["fd_background_dest", "fd_background_source"],
    "file_text": ["fd_files_unselected_text"],
    "folder_text": ["fd_dirs_unselected_text", "fd_files_unselected_text"],
    "selection": ["fd_files_selected_background", "fd_dirs_selected_background"],
    "selection_text": ["fd_files_selected_text", "fd_dirs_selected_text"],
    "tree_bg": ["foldertree_background", "foldertree_unsel_background"],
    "tree_text": ["foldertree_unsel_text"],
    "header_bg": ["vs_header_background"],
    "header_text": ["vs_header_text"],
    "tab_bg": ["foldertab_unsel_background", "foldertab_empty_space"],
    "tab_text": ["foldertab_unsel_text"],
    "tab_sel_bg": ["foldertab_sel_background"],
    "tab_sel_text": ["foldertab_sel_text"],
    "toolbar_bg": ["opustoolbar_background"],
    "statusbar_bg": ["opusstatusbar_background"],
    "statusbar_text": ["opusstatusbar_text"],
    "button": ["opustoolbar_selected", "vs_header_background"],
    "button_text": ["opustoolbar_text"],
    "icon": ["opustoolbar_text", "pathfield_glyph_normal"],
    "window": ["metapane_background", "opustoolbar_background", "fd_background_source"],
    "window_text": ["metapane_text", "opustoolbar_text", "fd_files_unselected_text"],
    "accent": ["foldertab_hot_background", "locationbar_active_source_background", "fd_matched_text_frame"],
    "border": ["vs_tooltip_border", "panelnc_border_highlight"],
    "tooltip_bg": ["vs_tooltip_background"],
    "tooltip_text": ["vs_tooltip_text"],
    "link": ["boldheading", "foldertree_pathtosel"],
}


def _opus_font(spec):
    """«Familia/-12,400,0,0,0,1,0,100,9» → {"family": …, "size": 9, "bold": False}."""
    if not spec or "/" not in spec:
        return None
    fam, rest = spec.rsplit("/", 1)
    nums = rest.split(",")
    try:
        size = int(nums[-1]) if nums and nums[-1].strip().lstrip("-").isdigit() else 0
        if not size and nums:
            size = round(abs(int(nums[0])) * 72 / 96)
        weight = int(nums[1]) if len(nums) > 1 else 400
    except ValueError:
        return None
    if not fam.strip() or size <= 0:
        return None
    return {"family": fam.strip(), "size": max(6, min(size, 24)), "bold": weight >= 600}


def convert_opus_dlt(data, name_hint=""):
    """Convierte un tema de Directory Opus (.dlt) en un tema de HF File Explorer."""
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
        xml_name = next((n for n in z.namelist() if n.lower().endswith("theme.xml")), None) or \
            next((n for n in z.namelist() if n.lower().endswith(".xml")), None)
        if not xml_name:
            raise ThemeError(_("El archivo .dlt no contiene theme.xml."))
        raw = z.read(xml_name)
    except zipfile.BadZipFile:
        raise ThemeError(_("El archivo no es un tema válido de Directory Opus."))
    try:
        root = ET.fromstring(raw.decode("utf-8-sig", errors="replace").encode("utf-8"))
    except ET.ParseError as e:
        raise ThemeError(_("El tema de Directory Opus está dañado: {e}").format(e=e))
    if not root.tag.startswith("opus_theme"):
        raise ThemeError(_("El archivo no es un tema válido de Directory Opus."))
    named = {}
    for el in root.iter("named_colors"):
        for k, v in el.attrib.items():
            if v and v.lower() != "none":
                named[k] = v
    for el in root.iter("system_colors"):
        for k, v in el.attrib.items():
            named.setdefault("sys_" + k.lower(), v)
    cols = {}
    for key, cands in OPUS_MAP.items():
        for c in cands:
            v = named.get(c)
            if v and QColor(v[:7]).isValid():
                cols[key] = QColor(v[:7]).name()
                break
    bank = (root.get("color_set_bank") or "").lower()
    if "base" in cols:
        dark = luminance(cols["base"]) < 0.25
    else:
        dark = bank == "dark"
    if "hidden_text" not in cols and "file_text" in cols and "base" in cols:
        cols["hidden_text"] = mix(cols["file_text"], cols["base"], 0.45)
    font = {}
    fonts = root.find("fonts")
    if fonts is not None:
        f = _opus_font((fonts.findtext("files") or "").strip())
        if f:
            font = f
    name = root.get("name") or os.path.splitext(name_hint)[0] or _("Tema de Directory Opus")
    t = {"name": name, "author": root.get("author") or "", "dark": dark, "colors": cols, "font": font,
         "notes": _("Convertido de Directory Opus ({n} colores reconocidos).").format(n=len(cols))}
    return normalize(t)


# ---------------------------------------------------------------- iconos con el color del tema
_ICON_CACHE = {}


def icon(name, color, accent=None, size=24):
    """Icono vectorial pintado con el color del tema (y con el acento al pasar el mouse)."""
    d = iconos_ui.PATHS.get(name)
    if not d:
        return QIcon()
    key = (name, color, accent)
    if key in _ICON_CACHE:
        return _ICON_CACHE[key]
    ic = QIcon()
    for mode, col in ((QIcon.Normal, color), (QIcon.Active, accent or color), (QIcon.Selected, color),
                      (QIcon.Disabled, mix(color, "#808080", 0.6))):
        for s in (16, 20, 24, 32, 48):
            svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s}" height="{s}" viewBox="0 0 24 24">'
                   f'<path fill="{col}" d="{d}"/></svg>').encode()
            pm = QPixmap()
            if not pm.loadFromData(svg, "SVG"):      # usa el complemento SVG de Qt (libqt5svg5)
                continue
            ic.addPixmap(pm, mode, QIcon.Off)
    _ICON_CACHE[key] = ic
    return ic


# ---------------------------------------------------------------- paleta y estilos
def palette(theme):
    c = theme["colors"]
    q = QColor
    p = QPalette()
    roles = {
        QPalette.Window: c["window"], QPalette.WindowText: c["window_text"], QPalette.Base: c["base"],
        QPalette.AlternateBase: c["alt_base"], QPalette.ToolTipBase: c["tooltip_bg"],
        QPalette.ToolTipText: c["tooltip_text"], QPalette.Text: c["file_text"], QPalette.Button: c["button"],
        QPalette.ButtonText: c["button_text"], QPalette.BrightText: "#ff5555", QPalette.Link: c["link"],
        QPalette.Highlight: c["selection"], QPalette.HighlightedText: c["selection_text"],
        QPalette.PlaceholderText: c["hidden_text"],
    }
    for role, col in roles.items():
        p.setColor(role, q(col))
    w = c["window"]
    p.setColor(QPalette.Light, q(mix(w, "#ffffff", 0.35)))
    p.setColor(QPalette.Midlight, q(mix(w, "#ffffff", 0.18)))
    p.setColor(QPalette.Mid, q(mix(w, "#000000", 0.2)))
    p.setColor(QPalette.Dark, q(mix(w, "#000000", 0.45)))
    p.setColor(QPalette.Shadow, q("#000000"))
    dis = mix(c["window_text"], c["window"], 0.55)
    for role in (QPalette.Text, QPalette.ButtonText, QPalette.WindowText):
        p.setColor(QPalette.Disabled, role, q(dis))
    p.setColor(QPalette.Disabled, QPalette.Button, q(mix(c["button"], c["window"], 0.5)))
    p.setColor(QPalette.Inactive, QPalette.Highlight, q(mix(c["selection"], c["base"], 0.25)))
    p.setColor(QPalette.Inactive, QPalette.HighlightedText, q(c["selection_text"]))
    return p


def stylesheet(theme, check_dir=None):
    """Hoja de estilos para botones, pestañas, encabezados, barras y paneles."""
    c = theme["colors"]
    dark = theme["dark"]
    bg_h = mix(c["button"], c["accent"], 0.18)
    bg_p = mix(c["button"], c["accent"], 0.32)
    dis_bg = mix(c["button"], c["window"], 0.6)
    dis_fg = mix(c["button_text"], c["window"], 0.55)
    on_accent = readable_on(c["accent"], "#ffffff")
    line = mix(c["window"], c["border"], 0.55)
    handle = mix(c["window"], c["border"], 0.9)
    mark = mix(c["border"], "#ffffff", 0.3) if dark else mix(c["border"], "#000000", 0.25)
    s = f"""
QPushButton {{ background: {c['button']}; color: {c['button_text']}; border: 1px solid {c['border']};
               border-radius: 6px; padding: 5px 14px; min-height: 18px; }}
QPushButton:hover {{ background: {bg_h}; border-color: {c['accent']}; }}
QPushButton:pressed, QPushButton:checked {{ background: {bg_p}; border-color: {c['accent']}; }}
QPushButton:default {{ background: {c['accent']}; color: {on_accent}; border-color: {c['accent']}; }}
QPushButton:default:hover {{ background: {mix(c['accent'], '#000000', 0.15)}; }}
QPushButton:focus {{ border-color: {c['accent']}; }}
QPushButton:disabled {{ background: {dis_bg}; color: {dis_fg}; border-color: {dis_bg}; }}
QToolButton {{ color: {c['window_text']}; border: 1px solid transparent; border-radius: 4px; padding: 2px; }}
QToolButton:hover {{ background: {bg_h}; border: 1px solid {c['border']}; }}
QToolButton:pressed, QToolButton:checked {{ background: {bg_p}; border: 1px solid {c['accent']}; }}
QMenuBar {{ background: {c['menubar_bg']}; color: {c['menubar_text']}; }}
QMenuBar::item {{ background: transparent; color: {c['menubar_text']}; padding: 6px 9px; }}
QMenuBar::item:selected, QMenuBar::item:pressed {{ background: {mix(c['menubar_bg'], c['brand'], 0.28)};
    border-radius: 4px; }}
QLabel#marca {{ color: {c['menubar_text']}; padding: 0 8px 0 2px; }}
QToolBar {{ background: {c['toolbar_bg']}; border: none; border-bottom: 1px solid {line}; spacing: 2px; }}
QStatusBar {{ background: {c['statusbar_bg']}; color: {c['statusbar_text']}; }}
QStatusBar QLabel {{ color: {c['statusbar_text']}; }}
QHeaderView::section {{ background: {c['header_bg']}; color: {c['header_text']}; border: none;
                        border-right: 1px solid {mix(c['header_bg'], c['border'], 0.5)};
                        border-bottom: 1px solid {mix(c['header_bg'], c['border'], 0.5)}; padding: 3px 6px; }}
QTabBar::tab {{ background: {c['tab_bg']}; color: {c['tab_text']}; padding: 4px 12px; border: 1px solid
                {mix(c['tab_bg'], c['border'], 0.5)}; border-bottom: none; border-top-left-radius: 5px;
                border-top-right-radius: 5px; margin-right: 1px; }}
QTabBar::tab:selected {{ background: {c['tab_sel_bg']}; color: {c['tab_sel_text']};
                         border-top: 2px solid {c['accent']}; }}
QTabBar::tab:hover:!selected {{ background: {mix(c['tab_bg'], c['accent'], 0.15)}; }}
QDockWidget {{ color: {c['window_text']}; }}
QDockWidget::title {{ background: {mix(c['window'], c['header_bg'], 0.6)}; padding: 4px 6px; }}
QToolTip {{ background: {c['tooltip_bg']}; color: {c['tooltip_text']}; border: 1px solid {c['border']}; padding: 4px; }}
QMenu::item:selected {{ background: {c['selection']}; color: {c['selection_text']}; }}
QLineEdit, QPlainTextEdit, QTextEdit {{ background: {c['base']}; color: {c['file_text']};
    border: 1px solid {c['border']}; border-radius: 5px; }}
QLineEdit {{ padding: 3px 6px; }}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus {{ border-color: {c['accent']}; }}
QLineEdit:disabled {{ background: {c['window']}; color: {dis_fg}; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 0; }}
QScrollBar::handle {{ background: {handle}; border-radius: 4px; margin: 2px; }}
QScrollBar::handle:vertical {{ min-height: 28px; }}
QScrollBar::handle:horizontal {{ min-width: 28px; }}
QScrollBar::handle:hover {{ background: {c['accent']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
"""
    if check_dir:
        u = check_dir.replace("\\", "/")
        s += f"""
QCheckBox::indicator, QGroupBox::indicator, QTreeView::indicator, QListView::indicator, QTableView::indicator {{
    width: 14px; height: 14px; border: 1px solid {mark}; border-radius: 3px;
    background: {c['base']}; }}
QCheckBox::indicator:hover, QGroupBox::indicator:hover {{ border-color: {c['accent']}; }}
QCheckBox::indicator:checked, QGroupBox::indicator:checked, QTreeView::indicator:checked,
QListView::indicator:checked, QTableView::indicator:checked {{ background: {c['accent']}; border-color: {c['accent']};
    image: url({u}/check.svg); }}
QCheckBox::indicator:disabled {{ border-color: {mix(c['border'], c['window'], 0.5)}; background: {c['window']}; }}
QRadioButton::indicator {{ width: 14px; height: 14px; border: 1px solid {mark};
    border-radius: 8px; background: {c['base']}; }}
QRadioButton::indicator:checked {{ background: {c['accent']}; border-color: {c['accent']}; image: url({u}/radio.svg); }}
"""
    return s


def preview_pixmap(theme, w=220, h=96):
    """Miniatura del tema para la lista del administrador de temas."""
    from PyQt5.QtGui import QFont
    c = theme["colors"]
    pm = QPixmap(w, h)
    pm.fill(QColor(c["window"]))
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    f = QFont()
    f.setPixelSize(10)
    p.setFont(f)
    p.fillRect(0, 0, w, 16, QColor(c["toolbar_bg"]))
    p.fillRect(56, 0, w - 56, 16, QColor(c["menubar_bg"]))
    p.setPen(QColor(c["brand"]))
    p.drawText(62, 12, "HF")
    ic = icon("go-previous", c["icon"])
    p.drawPixmap(3, 1, ic.pixmap(14, 14))
    p.drawPixmap(19, 1, icon("go-up", c["icon"]).pixmap(14, 14))
    p.drawPixmap(35, 1, icon("view-refresh", c["icon"]).pixmap(14, 14))
    p.fillRect(4, 19, 52, h - 33, QColor(c["tree_bg"]))
    p.setPen(QColor(c["tree_text"]))
    for i, t in enumerate(("Casos", "Fotos", "USB")):
        p.drawText(8, 31 + i * 13, t)
    x = 60
    p.fillRect(x, 19, 44, 12, QColor(c["tab_sel_bg"]))
    p.fillRect(x, 19, 44, 2, QColor(c["accent"]))
    p.setPen(QColor(c["tab_sel_text"]))
    p.drawText(x + 5, 29, "Panel 1")
    p.fillRect(x + 46, 19, 44, 12, QColor(c["tab_bg"]))
    p.setPen(QColor(c["tab_text"]))
    p.drawText(x + 51, 29, "Panel 2")
    p.fillRect(x, 31, w - x - 4, 11, QColor(c["header_bg"]))
    p.setPen(QColor(c["header_text"]))
    p.drawText(x + 4, 40, _("Nombre"))
    rows = [("folder_text", "Evidencias"), ("file_text", "acta.pdf"), ("selection_text", "fotos.zip"),
            ("hidden_text", ".config")]
    for i, (k, t) in enumerate(rows):
        y = 42 + i * 11
        bg = c["selection"] if k == "selection_text" else (c["alt_base"] if i % 2 else c["base"])
        p.fillRect(x, y, w - x - 4, 11, QColor(bg))
        p.setPen(QColor(c[k]))
        p.drawText(x + 4, y + 9, t)
    p.fillRect(0, h - 12, w, 12, QColor(c["statusbar_bg"]))
    p.setPen(QColor(c["statusbar_text"]))
    p.drawText(4, h - 3, "4 " + _("elementos"))
    p.setPen(QColor(c["border"]))
    p.drawRect(0, 0, w - 1, h - 1)
    p.end()
    return pm
