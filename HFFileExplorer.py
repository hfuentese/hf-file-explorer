#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano <perito@hectorfe.com>
"""
HF File Explorer
Desarrollado por M.C. Héctor Fuentes Estolano, Perito en Informática Forense.
Administrador de archivos de doble panel para Ubuntu / Linux.

Requisitos:  sudo apt install python3-pyqt5
Ejecutar:    python3 HFFileExplorer.py
"""
import os
import sys
import re
import csv
import stat
import time
import html
import shutil
import socket
import getpass
import hashlib
import fnmatch
import datetime
import subprocess
import json
import plataforma as plat
import temas
from plataforma import IS_WINDOWS, open_noatime, birth_time, open_terminal

from i18n import _, N_
import i18n

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtCore import (Qt, QObject, QDir, QThread, pyqtSignal, QSettings, QUrl, QMimeData,
                          QSize, QTimer, QFileInfo, QItemSelection, QItemSelectionModel, QMimeDatabase,
                          QStorageInfo, QPointF, QRectF, QEventLoop)
from PyQt5.QtGui import (QPainter, QPainterPath, QPen, QIcon, QKeySequence, QPalette, QColor, QDesktopServices, QPixmap,
                         QImageReader, QStandardItemModel, QStandardItem, QFontDatabase)
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout, QGridLayout,
    QFormLayout, QTreeView, QFileSystemModel, QTabWidget, QLineEdit, QToolButton,
    QPushButton, QLabel, QAction, QActionGroup, QMenu, QMessageBox, QInputDialog, QDialog,
    QDialogButtonBox, QCheckBox, QComboBox, QSpinBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QProgressBar, QTreeWidget, QTreeWidgetItem, QFileDialog, QDockWidget,
    QStackedWidget, QPlainTextEdit, QCompleter, QStyle, QToolBar, QStyleFactory,
    QGroupBox, QListWidget, QListWidgetItem, QSizePolicy, QStyledItemDelegate, QStyleOptionViewItem)

APP_NAME = "HF File Explorer"
APP_TITLE = APP_NAME
APP_AUTHOR = "M.C. Héctor Fuentes Estolano"
APP_AUTHOR_ROLE = _("Perito en Informática Forense")
APP_WEB = "https://hectorfe.com"
APP_EMAIL = "perito@hectorfe.com"
APP_REPO = "https://github.com/hfuentese/hf-file-explorer"
OPUS_THEMES_URL = "https://resource.dopus.com/c/themes/24"
APP_VERSION = "1.13.1"
PERITO_DEFAULT = "M.C. Héctor Fuentes Estolano"
CHUNK = 1024 * 1024
COPY_CHUNK = 4 * 1024 * 1024
ALGOS = ["md5", "sha1", "sha256"]
DEFAULT_PREFS = {
    "expandable": False, "expand_indent": 18, "row_spacing": "Normal", "bold_links": True,
    "dim_hidden": True, "tree_indent": 16, "auto_hash_mb": 200,
    "exclusions": ["*.iso", "*.e01", "*.ex01", "*.dd", "*.vmdk", "*.vdi", "*.vhd", "*.vhdx"],
    "usb_detect": True, "usb_target": "Panel 1", "usb_protect": True, "usb_ro_mount": False,
    "usb_background": False, "usb_no_nautilus": False,
    "fav_heart": "Siempre", "fav_in_tree": True, "fav_click_opens": True,
    "usb_ask": True, "log_general": False, "log_dir": "",
}
FAV_HEART_MODES = [N_("Siempre"), N_("Al pasar el mouse"), N_("Solo en favoritos")]
USB_TARGETS = [N_("Panel 1"), N_("Panel 2"), N_("Panel activo")]
USB_TARGET_OLD = {"Panel izquierdo": "Panel 1", "Panel derecho": "Panel 2"}

# --------------------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------------------


def system_prefers_dark():
    """True si el sistema (Ubuntu/GNOME o Windows) está en modo oscuro."""
    if IS_WINDOWS:
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        except OSError:
            return False
    v = gsettings_get("org.gnome.desktop.interface", "color-scheme") or ""
    if "dark" in v:
        return True
    return "dark" in (gsettings_get("org.gnome.desktop.interface", "gtk-theme") or "").lower()


# Tema activo (lo cambia MainWindow.apply_theme). Sirve para pintar iconos y colores de la lista.
CURRENT_THEME = temas.normalize(temas.BUILTIN[0])
_ICON_NAMES = {}       # cacheKey del icono → nombre, para volver a pintarlo al cambiar de tema


def indicator_dir():
    """Carpeta con las imágenes de las casillas marcadas (los temas oscuros las necesitan)."""
    d = os.path.join(os.path.expanduser("~/.cache/hf-file-explorer"), "tema")
    try:
        os.makedirs(d, exist_ok=True)
        imgs = {
            "check.svg": "<svg xmlns='http://www.w3.org/2000/svg' width='14' height='14'><path d='M3 7.5l2.6 2.6L11 4.6' "
                         "fill='none' stroke='#ffffff' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'/></svg>",
            "radio.svg": "<svg xmlns='http://www.w3.org/2000/svg' width='14' height='14'><circle cx='7' cy='7' r='3.2' fill='#ffffff'/></svg>",
        }
        for name, svg in imgs.items():
            fn = os.path.join(d, name)
            if not os.path.exists(fn):
                with open(fn, "w") as f:
                    f.write(svg)
        return d
    except OSError:
        return None


def app_icon():
    """Icono del programa: el del tema instalado o, si no, el que viene junto al código."""
    fallback = QIcon()
    cands = []
    for d in plat.resource_dirs(__file__):
        svg, png = os.path.join(d, "hf-file-explorer.svg"), os.path.join(d, "iconos", "hf-file-explorer-256.png")
        cands += [png, svg] if IS_WINDOWS else [svg, png]
    for path in cands + ["/usr/share/icons/hicolor/scalable/apps/hf-file-explorer.svg"]:
        if os.path.exists(path):
            fallback = QIcon(path)
            break
    return QIcon.fromTheme("hf-file-explorer", fallback)


def fill_combo(combo, values, current):
    """Llena un combo mostrando el texto traducido y guardando el valor interno."""
    for v in values:
        combo.addItem(_(v), v)
    i = combo.findData(current)
    combo.setCurrentIndex(i if i >= 0 else 0)


def human_size(n):
    if n is None or n == "":
        return ""
    units = ["B", "KB", "MB", "GB", "TB", "PB"]
    f = float(n)
    i = 0
    while f >= 1024 and i < len(units) - 1:
        f /= 1024.0
        i += 1
    return f"{int(f)} {units[i]}" if i == 0 else f"{f:.2f} {units[i]}"


def fmt_time(ts):
    try:
        return datetime.datetime.fromtimestamp(ts).astimezone().strftime("%Y-%m-%d %H:%M:%S %z")
    except (OverflowError, OSError, ValueError):
        return ""


def owner_of(st, path=None):
    return plat.owner_of(st, path)


def ctime_text(st):
    """Cambio de metadatos (ctime); Windows no la registra."""
    ct = plat.change_time(st)
    return fmt_time(ct) if ct is not None else _("No registrada por el sistema de archivos")


def dev_text(st):
    if IS_WINDOWS:
        return f"{st.st_dev:#x}"
    return f"{os.major(st.st_dev)}:{os.minor(st.st_dev)}"


def perm_text(st):
    return f"{stat.filemode(st.st_mode)} ({stat.S_IMODE(st.st_mode):04o})"


def type_text(st):
    m = st.st_mode
    if stat.S_ISLNK(m):
        return _("Enlace simbólico")
    if stat.S_ISDIR(m):
        return _("Carpeta")
    if stat.S_ISREG(m):
        return _("Archivo")
    return _("Especial")


def hash_file(path, algos, cancel=lambda: False):
    hs = {a: hashlib.new(a) for a in algos}
    with open_noatime(path) as f:
        while True:
            if cancel():
                return None
            b = f.read(CHUNK)
            if not b:
                break
            for h in hs.values():
                h.update(b)
    return {a: h.hexdigest() for a, h in hs.items()}


def tree_size(path, cancel=lambda: False):
    total = files = dirs = 0
    try:
        st = os.lstat(path)
    except OSError:
        return 0, 0, 0
    if not stat.S_ISDIR(st.st_mode):
        return st.st_size, 1, 0
    for root, dnames, fnames in os.walk(path, followlinks=False):
        if cancel():
            break
        dirs += len(dnames)
        for f in fnames:
            try:
                total += os.lstat(os.path.join(root, f)).st_size
                files += 1
            except OSError:
                pass
    return total, files, dirs


def unique_name(dest_dir, name, is_dir):
    base, ext = (name, "") if is_dir else os.path.splitext(name)
    i = 1
    while True:
        cand = f"{base} ({i}){ext}"
        if not os.path.lexists(os.path.join(dest_dir, cand)):
            return cand
        i += 1


def list_mounts():
    res = []
    try:
        with open("/proc/mounts") as f:
            for line in f:
                p = line.split()
                if len(p) < 4:
                    continue
                mp = p[1].replace("\\040", " ")
                if mp.startswith(("/media/", "/mnt/", "/run/media/")):
                    res.append((mp, p[0], p[2], "ro" in p[3].split(",")))
    except OSError:
        pass
    return res


def _truthy(v):
    return v in (True, 1, "1", "true", "True")


UNMOUNTABLE_FS = ("crypto_LUKS", "swap", "LVM2_member", "linux_raid_member", "BitLocker")


def read_usb_devices():
    """Unidades externas con sistema de archivos: memorias USB, discos duros externos,
    tarjetas SD y CD/DVD/Blu-ray.
    Devuelve {ruta: info} o None si lsblk no está disponible."""
    if IS_WINDOWS:          # la detección en Windows llegará en la etapa 2
        return {}
    try:
        r = subprocess.run(["lsblk", "-J", "-b", "-o",
                            "NAME,PATH,TRAN,RM,HOTPLUG,MOUNTPOINT,FSTYPE,LABEL,SIZE,TYPE,MODEL,VENDOR,ROTA"],
                           capture_output=True, text=True, timeout=5)
        data = json.loads(r.stdout or "{}")
    except Exception:
        return None
    res = {}

    def walk(node, usb, disk, model, kind):
        typ = node.get("type")
        if typ in ("disk", "rom"):
            disk = node.get("path") or "/dev/" + node.get("name", "")
            model = " ".join(x.strip() for x in (node.get("vendor") or "", node.get("model") or "") if x and x.strip())
            usb = (typ == "rom" or node.get("tran") == "usb" or _truthy(node.get("rm"))
                   or _truthy(node.get("hotplug")))
            name = node.get("name", "")
            if typ == "rom":
                kind = "CD/DVD"
            elif name.startswith("mmcblk"):
                kind = _("Tarjeta de memoria")
            elif _truthy(node.get("rota")) or int(node.get("size") or 0) > 300 * 1024 ** 3:
                kind = _("Disco duro externo")
            else:
                kind = _("Memoria USB")
        path = node.get("path") or "/dev/" + node.get("name", "")
        if usb and node.get("fstype") and typ in ("part", "disk", "rom"):
            res[path] = {"path": path, "disk": disk, "label": node.get("label") or "",
                         "fstype": node.get("fstype"), "size": int(node.get("size") or 0),
                         "mountpoint": node.get("mountpoint") or None, "model": model, "kind": kind}
        for ch in node.get("children") or []:
            walk(ch, usb, disk, model, kind)

    for dev in data.get("blockdevices", []):
        walk(dev, False, None, "", _("Unidad externa"))
    return res


def mount_is_ro(mp):
    ro = False
    try:
        with open("/proc/mounts") as f:
            for line in f:
                p = line.split()
                # El sistema escribe espacios, # y otros signos en octal (\040, \043…)
                if len(p) >= 4 and re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), p[1]) == mp:
                    ro = "ro" in p[3].split(",")     # si hay varios montajes encima, cuenta el último
    except OSError:
        pass
    return ro


def usb_label(d):
    name = d.get("label") or d.get("model") or os.path.basename(d["path"])
    kind = d.get("kind", _("Unidad externa"))
    return f"{kind}: {name} ({d['path']}, {d['fstype']}, {human_size(d['size'])})"


def gsettings_get(schema, key):
    if not shutil.which("gsettings"):
        return None
    try:
        r = subprocess.run(["gsettings", "get", schema, key], capture_output=True, text=True, timeout=5)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def gsettings_set(schema, key, value):
    if shutil.which("gsettings"):
        subprocess.run(["gsettings", "set", schema, key, value], capture_output=True, timeout=5)


MEDIA_SCHEMA = "org.gnome.desktop.media-handling"
AUTOSTART_FILE = os.path.expanduser("~/.config/autostart/hf-file-explorer.desktop")


def launcher_command():
    if shutil.which("hf-file-explorer"):
        return shutil.which("hf-file-explorer")
    return f"{sys.executable} {os.path.abspath(__file__)}"


def set_autostart(on):
    if IS_WINDOWS:          # el inicio con la sesión en Windows llegará en la etapa 2
        return
    if on:
        os.makedirs(os.path.dirname(AUTOSTART_FILE), exist_ok=True)
        with open(AUTOSTART_FILE, "w") as f:
            f.write(f"[Desktop Entry]\nType=Application\nName={APP_NAME} ({_('vigilancia USB')})\nExec={launcher_command()} --bandeja\nIcon=hf-file-explorer\nTerminal=false\nX-GNOME-Autostart-enabled=true\nNoDisplay=false\n")
    else:
        try:
            os.remove(AUTOSTART_FILE)
        except OSError:
            pass


def stamp_now():
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")


def std_icon(theme_name, std=None):
    """Icono de la interfaz pintado con el color del tema activo (se lee bien en claro y en oscuro)."""
    c = CURRENT_THEME["colors"]
    ic = temas.icon(theme_name, c["icon"], c["accent"])
    if ic.isNull():
        ic = QIcon.fromTheme(theme_name)
        if ic.isNull() and std is not None:
            ic = QApplication.style().standardIcon(std)
        return ic
    _ICON_NAMES[ic.cacheKey()] = theme_name
    return ic


def retint_icons(root):
    """Vuelve a pintar con el tema actual los iconos de acciones y botones bajo root."""
    from PyQt5.QtWidgets import QAbstractButton
    for obj in [root] + root.findChildren(QAction) + root.findChildren(QAbstractButton):
        try:
            name = _ICON_NAMES.get(obj.icon().cacheKey())
        except (AttributeError, RuntimeError):
            continue
        if name:
            obj.setIcon(std_icon(name))


def is_under(path, root):
    path = os.path.normcase(os.path.abspath(path))     # en Windows no distingue mayúsculas
    root = os.path.normcase(os.path.abspath(root))
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


# --------------------------------------------------------------------------------------
# Hilos de trabajo
# --------------------------------------------------------------------------------------


class FileOpWorker(QThread):
    progress = pyqtSignal(int, str)
    completed = pyqtSignal(list, list)  # errores, filas de verificación
    planned = pyqtSignal(list)          # [(ruta, tamaño)] de los archivos a copiar o mover
    file_state = pyqtSignal(str, str)   # ruta, "copiando" | "listo" | "error" | "omitido"
    PLAN_LIMIT = 20000

    def __init__(self, op, sources, dest=None, policy="rename", verify=False):
        super().__init__()
        self.op, self.sources, self.dest = op, list(sources), dest
        self.policy, self.verify = policy, verify
        self._cancel = False
        self.errors, self.verify_rows = [], []
        self.total, self.done_bytes = 1, 0
        self._last = 0.0
        # Estado que la ventana de progreso lee cada medio segundo
        self.files_total, self.file_no = 0, 0
        self.cur, self.cur_size, self.cur_done = "", 0, 0
        self.last_activity = time.monotonic()
        self.started = time.monotonic()

    def cancel(self):
        self._cancel = True

    def _emit(self, cur):
        now = time.time()
        if now - self._last > 0.15:
            self._last = now
            self.progress.emit(min(100, int(self.done_bytes * 100 / self.total)), cur)

    def run(self):
        try:
            if self.op in ("copy", "move"):
                plan = []
                for s0 in self.sources:
                    s0 = s0.rstrip(os.sep) or os.sep
                    if os.path.isdir(s0) and not os.path.islink(s0):
                        for root, dn, fn in os.walk(s0, followlinks=False):
                            dn.sort(key=str.lower)
                            for f in sorted(fn, key=str.lower):
                                p = os.path.join(root, f)
                                try:
                                    plan.append((p, os.lstat(p).st_size))
                                except OSError:
                                    pass
                    else:
                        try:
                            plan.append((s0, os.lstat(s0).st_size))
                        except OSError:
                            pass
                self.total = max(1, sum(x[1] for x in plan))
                self.files_total = len(plan)
                self.planned.emit(plan[:self.PLAN_LIMIT])
                self.started = self.last_activity = time.monotonic()
                for s in self.sources:
                    if self._cancel:
                        break
                    self._transfer(s)
            elif self.op == "trash":
                self.total = max(1, len(self.sources))
                for i, s in enumerate(self.sources):
                    if self._cancel:
                        break
                    self.done_bytes = i
                    self.cur_item = s
                    self._emit(s)
                    err = plat.move_to_trash(s)
                    if err is None:
                        self.errors.append(_("No se encontró el comando 'gio' para enviar a la papelera."))
                        break
                    if err:
                        self.errors.append(err)
            elif self.op == "delete":
                self.total = max(1, len(self.sources))
                for i, s in enumerate(self.sources):
                    if self._cancel:
                        break
                    self.done_bytes = i
                    self.cur_item = s
                    self._emit(s)
                    self._remove(s)
        except Exception as e:  # noqa
            self.errors.append(str(e))
        self.progress.emit(100, "")
        self.completed.emit(self.errors, self.verify_rows)

    def _transfer(self, s):
        s = s.rstrip(os.sep) or os.sep
        name = os.path.basename(s)
        is_dir = os.path.isdir(s) and not os.path.islink(s)
        dst = os.path.join(self.dest, name)
        if os.path.abspath(s) == os.path.abspath(dst):
            if self.op == "move":
                return
            dst = os.path.join(self.dest, unique_name(self.dest, name, is_dir))
        elif os.path.lexists(dst):
            if self.policy == "skip":
                self.file_state.emit(s, "omitido")
                self.done_bytes += tree_size(s)[0]
                return
            if self.policy == "rename":
                dst = os.path.join(self.dest, unique_name(self.dest, name, is_dir))
        if is_dir and is_under(dst, s):
            self.errors.append(_("No se puede copiar una carpeta dentro de sí misma: {s}").format(s=s))
            return
        if self.op == "move" and not self.verify and not os.path.lexists(dst):
            try:
                if os.lstat(s).st_dev == os.stat(self.dest).st_dev:
                    size = tree_size(s)[0]
                    os.rename(s, dst)
                    self.file_state.emit(s, "listo")
                    self.done_bytes += size
                    self._emit(s)
                    return
            except OSError:
                pass
        n_err = len(self.errors)
        ok = self._copy_any(s, dst)
        if self.op == "move" and ok and len(self.errors) == n_err and not self._cancel:
            self._remove(s)

    def _copy_any(self, s, d):
        if self._cancel:
            return False
        try:
            st = os.lstat(s)
            if stat.S_ISLNK(st.st_mode):
                if os.path.lexists(d) and not os.path.isdir(d):
                    os.remove(d)
                os.symlink(os.readlink(s), d)
                return True
            if stat.S_ISDIR(st.st_mode):
                os.makedirs(d, exist_ok=True)
                ok = True
                for e in sorted(os.listdir(s)):
                    ok = self._copy_any(os.path.join(s, e), os.path.join(d, e)) and ok
                try:
                    shutil.copystat(s, d)
                except OSError:
                    pass
                return ok
            if stat.S_ISREG(st.st_mode):
                return self._copy_file(s, d, st)
            self.errors.append(_("Omitido (archivo especial): {s}").format(s=s))
            return False
        except OSError as e:
            self.errors.append(f"{s}: {e.strerror or e}")
            return False

    def _copy_file(self, s, d, st):
        if os.path.isdir(d) and not os.path.islink(d):
            self.errors.append(_("Ya existe una carpeta con ese nombre: {d}").format(d=d))
            self.file_state.emit(s, "error")
            return False
        try:
            ok = self._copy_file_data(s, d, st)
        except OSError:
            self.file_state.emit(s, "error")
            raise
        self.file_state.emit(s, "listo" if ok else ("cancelado" if self._cancel else "error"))
        return ok

    def _copy_file_data(self, s, d, st):
        h = hashlib.sha256() if self.verify else None
        self.file_no += 1
        self.cur, self.cur_size, self.cur_done = s, st.st_size, 0
        self.last_activity = time.monotonic()
        self.file_state.emit(s, "copiando")
        with open_noatime(s) as fi, open(d, "wb") as fo:
            if hasattr(os, "posix_fadvise"):
                try:
                    os.posix_fadvise(fi.fileno(), 0, 0, os.POSIX_FADV_SEQUENTIAL)
                except OSError:
                    pass
            while True:
                if self._cancel:
                    break
                b = fi.read(COPY_CHUNK)
                if not b:
                    break
                fo.write(b)
                if h:
                    h.update(b)
                self.done_bytes += len(b)
                self.cur_done += len(b)
                self.last_activity = time.monotonic()
                self._emit(s)
        if self._cancel:
            try:
                os.remove(d)
            except OSError:
                pass
            return False
        shutil.copystat(s, d, follow_symlinks=False)
        if h:
            hs = h.hexdigest()
            hd = hash_file(d, ["sha256"])["sha256"]
            self.verify_rows.append((s, d, st.st_size, hs, hd, hs == hd))
            if hs != hd:
                self.errors.append(_("¡El hash NO coincide!: {d}").format(d=d))
                return False
        return True

    def _remove(self, s):
        try:
            if os.path.islink(s) or not os.path.isdir(s):
                os.remove(s)
            else:
                shutil.rmtree(s)
        except OSError as e:
            self.errors.append(f"{s}: {e.strerror or e}")


class HashWorker(QThread):
    row = pyqtSignal(list)
    status = pyqtSignal(str)
    completed = pyqtSignal()

    def __init__(self, paths, algos, recursive):
        super().__init__()
        self.paths, self.algos, self.recursive = list(paths), list(algos), recursive
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        for p in self.paths:
            if self._cancel:
                break
            self._walk(p, 0)
        self.completed.emit()

    def _walk(self, p, depth):
        if self._cancel:
            return
        try:
            st = os.lstat(p)
        except OSError as e:
            self.row.emit([p, os.path.basename(p), "", "", "", "", "", "", "", "", "", "", str(e)])
            return
        self._emit_row(p, st)
        if stat.S_ISDIR(st.st_mode) and (depth == 0 or self.recursive):
            try:
                entries = sorted(os.scandir(p), key=lambda e: (not e.is_dir(follow_symlinks=False), e.name.lower()))
            except OSError as e:
                self.row.emit([p, "", "", "", "", "", "", "", "", "", "", "", _("No se pudo leer: {strerror}").format(strerror=e.strerror)])
                return
            for e in entries:
                self._walk(e.path, depth + 1)

    def _emit_row(self, p, st):
        hashes = {a: "" for a in ALGOS}
        note = ""
        if stat.S_ISREG(st.st_mode) and self.algos:
            self.status.emit(p)
            try:
                r = hash_file(p, self.algos, lambda: self._cancel)
                if r:
                    hashes.update(r)
            except OSError as e:
                note = _("Error de lectura: {strerror}").format(strerror=e.strerror)
        size = st.st_size if not stat.S_ISDIR(st.st_mode) else ""
        self.row.emit([p, os.path.basename(p) or p, type_text(st), size, fmt_time(st.st_mtime),
                       fmt_time(st.st_atime), "" if IS_WINDOWS else fmt_time(st.st_ctime), perm_text(st), owner_of(st, p),
                       hashes["md5"], hashes["sha1"], hashes["sha256"], note])


class SearchWorker(QThread):
    found = pyqtSignal(str)
    status = pyqtSignal(str)
    completed = pyqtSignal(int)

    def __init__(self, root, patterns, text, case_ins, hidden):
        super().__init__()
        self.root, self.patterns, self.text = root, patterns, text
        self.case_ins, self.hidden = case_ins, hidden
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def _match(self, name):
        n = name.lower() if self.case_ins else name
        for p in self.patterns:
            if fnmatch.fnmatchcase(n, p.lower() if self.case_ins else p):
                return True
        return False

    def _contains(self, path):
        needle = self.text.encode("utf-8")
        if self.case_ins:
            needle = needle.lower()
        try:
            if os.path.getsize(path) > 200 * CHUNK:
                return False
            tail = b""
            with open_noatime(path) as f:
                while not self._cancel:
                    b = f.read(CHUNK)
                    if not b:
                        return False
                    chunk = tail + b
                    if self.case_ins:
                        chunk = chunk.lower()
                    if needle in chunk:
                        return True
                    tail = chunk[-len(needle):]
        except OSError:
            return False
        return False

    def run(self):
        n = 0
        for root, dirs, files in os.walk(self.root, followlinks=False):
            if self._cancel:
                break
            if not self.hidden:
                dirs[:] = [d for d in dirs if not d.startswith(".")]
                files = [f for f in files if not f.startswith(".")]
            self.status.emit(root)
            for name in (dirs if not self.text else []) + files:
                if self._cancel:
                    break
                if not self._match(name):
                    continue
                full = os.path.join(root, name)
                if self.text and (os.path.islink(full) or not self._contains(full)):
                    continue
                self.found.emit(full)
                n += 1
        self.completed.emit(n)


class ListWorker(QThread):
    """Recorre una carpeta completa para «Incluir subcarpetas» (vista plana)."""
    batch = pyqtSignal(list)
    completed = pyqtSignal(int)
    LIMIT = 200000          # más que esto no cabe con fluidez en una lista; se avisa al usuario

    def __init__(self, root, hidden):
        super().__init__()
        self.root, self.hidden = root, hidden
        self._cancel = False
        self.truncated = False

    def cancel(self):
        self._cancel = True

    def run(self):
        buf, n = [], 0
        last = time.monotonic()
        for root, dirs, files in os.walk(self.root, followlinks=False):
            if self._cancel:
                break
            if not self.hidden:
                dirs[:] = [d for d in dirs if not d.startswith(".")]
                files = [f for f in files if not f.startswith(".")]
            dirs.sort(key=str.lower)
            for f in sorted(files, key=str.lower):
                if self._cancel:
                    break
                p = os.path.join(root, f)
                try:
                    st = os.lstat(p)
                except OSError:
                    continue
                buf.append((p, st, owner_of(st, p)))     # el propietario se calcula aquí, no en la ventana
                n += 1
                if n >= self.LIMIT:
                    self.truncated = True
                    self._cancel = True
                    break
                if len(buf) >= 3000 or (buf and time.monotonic() - last > 0.3):
                    self.batch.emit(buf)
                    buf = []
                    last = time.monotonic()
                    self.msleep(40)                       # deja respirar a la ventana
        if buf:
            self.batch.emit(buf)
        self.completed.emit(n)


class CmdWorker(QThread):
    """Ejecuta comandos en secuencia (se detiene en el primer error).
    Desmontar se reintenta unos segundos: la unidad puede estar ocupada un momento."""
    done = pyqtSignal(object, int, str)

    def __init__(self, cmds, tag=None):
        super().__init__()
        self.cmds, self.tag = cmds, tag

    def run(self):
        out, rc = [], 0
        for c in self.cmds:
            unmount = "unmount" in c
            for attempt in range(4 if unmount else 1):
                if attempt:
                    time.sleep(0.7)
                try:
                    r = subprocess.run(c, capture_output=True, text=True, timeout=120)
                    rc, txt = r.returncode, (r.stdout + r.stderr).strip()
                except Exception as e:  # noqa
                    rc, txt = -1, str(e)
                if unmount and rc != 0 and "NotMounted" in txt:
                    rc, txt = 0, ""              # ya estaba desmontada
                if rc in (0, -1):
                    break
            out.append(txt)
            if rc != 0:
                break
        self.done.emit(self.tag, rc, "\n".join(x for x in out if x))


class UsbMonitor(QObject):
    """Revisa cada 2 segundos qué unidades USB hay y cuáles están montadas."""
    inserted = pyqtSignal(dict)
    mounted = pyqtSignal(dict)
    removed = pyqtSignal(dict)
    gone = pyqtSignal(dict)

    def __init__(self, parent=None, reader=read_usb_devices, interval=2000):
        super().__init__(parent)
        self.reader = reader
        self.known = reader() or {}
        self.timer = QTimer(self)
        self.timer.setInterval(interval)
        self.timer.timeout.connect(self.scan)

    def start(self):
        self.timer.start()

    def stop(self):
        self.timer.stop()

    def scan(self):
        cur = self.reader()
        if cur is None:
            return
        for p, d in cur.items():
            old = self.known.get(p)
            if old is None:
                self.inserted.emit(d)
            if d["mountpoint"] and (old is None or old["mountpoint"] != d["mountpoint"]):
                if old and old["mountpoint"]:
                    self.removed.emit(old)
                self.mounted.emit(d)
            elif old and old["mountpoint"] and not d["mountpoint"]:
                self.removed.emit(old)
        vanished = [d for p, d in self.known.items() if p not in cur]
        self.known = cur
        for d in vanished:
            if d["mountpoint"]:
                self.removed.emit(d)
            self.gone.emit(d)


class SizeWorker(QThread):
    result = pyqtSignal("qint64", "qint64", "qint64")

    def __init__(self, paths):
        super().__init__()
        self.paths = paths
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        t = f = d = 0
        for p in self.paths:
            a, b, c = tree_size(p, lambda: self._cancel)
            t, f, d = t + a, f + b, d + c
            if os.path.isdir(p) and not os.path.islink(p):
                d += 1
        self.result.emit(t, f, d)


# --------------------------------------------------------------------------------------
# Modelo con columnas extra (permisos y propietario)
# --------------------------------------------------------------------------------------


class FSModel(QFileSystemModel):
    EXTRA = [_("Permisos"), _("Propietario")]
    bold_links = True
    dim_hidden = True

    def columnCount(self, parent=None):
        return 4 + len(self.EXTRA)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            names = [_("Nombre"), _("Tamaño"), _("Tipo"), _("Modificado")] + self.EXTRA
            if section < len(names):
                return names[section]
        return super().headerData(section, orientation, role)

    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and index.column() >= 4:
            if role == Qt.DisplayRole:
                try:
                    st = os.lstat(self.filePath(index))
                except OSError:
                    return ""
                if index.column() == 4:
                    return stat.filemode(st.st_mode) + f"  {stat.S_IMODE(st.st_mode):04o}"
                return owner_of(st, self.filePath(index))
            if role == Qt.FontRole and index.column() == 4:
                return QFontDatabase.systemFont(QFontDatabase.FixedFont)
            if role == Qt.ForegroundRole:
                return self._hidden_color(index)
            return None
        if index.isValid():
            if role == Qt.FontRole and index.column() == 0 and self.bold_links and self.fileInfo(index).isSymLink():
                f = QApplication.font()
                f.setBold(True)
                f.setItalic(True)
                return f
            if role == Qt.ForegroundRole:
                c = self._hidden_color(index)
                if c is not None:
                    return c
                if self.isDir(self.index(index.row(), 0, index.parent())):
                    return QColor(CURRENT_THEME["colors"]["folder_text"])
            if role == Qt.ToolTipRole and index.column() == 0 and self.fileInfo(index).isSymLink():
                return _("Enlace simbólico → ") + self.fileInfo(index).symLinkTarget()
        return super().data(index, role)

    def _hidden_color(self, index):
        if self.dim_hidden and self.fileName(self.index(index.row(), 0, index.parent())).startswith("."):
            return QColor(CURRENT_THEME["colors"]["hidden_text"])
        return None

    def flags(self, index):
        if index.isValid() and index.column() >= 4:
            return super().flags(self.index(index.row(), 0, index.parent()))
        return super().flags(index)


# --------------------------------------------------------------------------------------
# Vista de archivos con arrastrar y soltar
# --------------------------------------------------------------------------------------


HEART_W = 24
FAV_COLOR = QColor("#e0245e")


def heart_rect(r):
    from PyQt5.QtCore import QRect
    return QRect(r.right() - HEART_W + 5, r.center().y() - 6, 15, 13)


def draw_heart(painter, rect, filled, color):
    x, y, w, h = rect.x(), rect.y(), rect.width(), rect.height()
    p = QPainterPath()
    p.moveTo(x + w / 2, y + h)
    p.cubicTo(x - w * 0.15, y + h * 0.55, x + w * 0.02, y - h * 0.12, x + w / 2, y + h * 0.27)
    p.cubicTo(x + w * 0.98, y - h * 0.12, x + w * 1.15, y + h * 0.55, x + w / 2, y + h)
    painter.save()
    painter.setRenderHint(QPainter.Antialiasing, True)
    if filled:
        painter.setPen(Qt.NoPen)
        painter.setBrush(color)
    else:
        painter.setPen(QPen(color, 1.4))
        painter.setBrush(Qt.NoBrush)
    painter.drawPath(p)
    painter.restore()


class HeartDelegate(QStyledItemDelegate):
    """Dibuja un corazón a la derecha del nombre de cada carpeta (favoritos)."""

    def __init__(self, main, path_fn, parent):
        super().__init__(parent)
        self.main, self.path_fn = main, path_fn

    def paint(self, painter, option, index):
        p = self.path_fn(index)
        if not p:
            return super().paint(painter, option, index)
        fav = self.main.is_favorite(p)
        mode = self.main.prefs["fav_heart"]
        hover = bool(option.state & QStyle.State_MouseOver)
        show = fav or mode == "Siempre" or (mode == "Al pasar el mouse" and hover)
        if not show:
            return super().paint(painter, option, index)
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        widget = option.widget
        style = widget.style() if widget else QApplication.style()
        style.drawPrimitive(QStyle.PE_PanelItemViewItem, opt, painter, widget)
        opt.rect = option.rect.adjusted(0, 0, -HEART_W, 0)
        style.drawControl(QStyle.CE_ItemViewItem, opt, painter, widget)
        if fav:
            color = FAV_COLOR
        else:
            color = QColor(option.palette.color(QPalette.HighlightedText if option.state & QStyle.State_Selected else QPalette.Text))
            color.setAlpha(210 if hover else 95)
        draw_heart(painter, heart_rect(option.rect), fav, color)


class HeartMixin:
    """Clic en el corazón = agregar/quitar de favoritos, sin seleccionar ni abrir."""

    def heart_init(self, main, path_fn):
        self._hmain, self._hpath = main, path_fn
        self.setMouseTracking(True)
        self.viewport().setAttribute(Qt.WA_Hover, True)
        self.setItemDelegateForColumn(0, HeartDelegate(main, path_fn, self))

    def heart_hit(self, pos):
        if not hasattr(self, "_hpath"):
            return None
        idx = self.indexAt(pos)
        if not idx.isValid():
            return None
        idx0 = idx.sibling(idx.row(), 0)
        p = self._hpath(idx0)
        if not p:
            return None
        mode = self._hmain.prefs["fav_heart"]
        if mode == "Solo en favoritos" and not self._hmain.is_favorite(p):
            return None
        return p if heart_rect(self.visualRect(idx0)).contains(pos) else None

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            p = self.heart_hit(e.pos())
            if p:
                self._hmain.toggle_favorite(p)
                e.accept()
                return
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        if self.heart_hit(e.pos()):
            e.accept()
            return
        super().mouseReleaseEvent(e)

    def mouseDoubleClickEvent(self, e):
        if self.heart_hit(e.pos()):
            e.accept()
            return
        super().mouseDoubleClickEvent(e)

    def mouseMoveEvent(self, e):
        p = self.heart_hit(e.pos())
        if p:
            self.viewport().setCursor(Qt.PointingHandCursor)
            fav = self._hmain.is_favorite(p)
            self.viewport().setToolTip(_("Quitar de favoritos") if fav else _("Agregar a favoritos"))
        else:
            self.viewport().unsetCursor()
            self.viewport().setToolTip("")
        super().mouseMoveEvent(e)


class HeartTree(HeartMixin, QTreeView):
    pass


class FileView(HeartMixin, QTreeView):
    focused = pyqtSignal()
    dropRequested = pyqtSignal(list, str, bool)
    enterPressed = pyqtSignal()
    backPressed = pyqtSignal()
    switchPane = pyqtSignal()

    def __init__(self, tab):
        super().__init__()
        self.tab = tab
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setRootIsDecorated(False)
        self.setItemsExpandable(False)
        self.setSortingEnabled(True)
        self.setAlternatingRowColors(True)
        self.setUniformRowHeights(True)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.setDragEnabled(True)
        self.setAcceptDrops(True)
        self.setDropIndicatorShown(True)
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setDefaultDropAction(Qt.CopyAction)
        self.setContextMenuPolicy(Qt.CustomContextMenu)

    def focusInEvent(self, e):
        super().focusInEvent(e)
        self.focused.emit()

    def keyPressEvent(self, e):
        k = e.key()
        if k in (Qt.Key_Return, Qt.Key_Enter) and not e.modifiers() & Qt.AltModifier:
            self.enterPressed.emit()
            return
        if k == Qt.Key_Backspace:
            self.backPressed.emit()
            return
        if k == Qt.Key_Tab and not e.modifiers():
            self.switchPane.emit()
            return
        super().keyPressEvent(e)

    def mimeData(self, indexes):
        return super().mimeData(indexes)

    def startDrag(self, actions):
        paths = self.tab.selected_paths()
        if not paths:
            return
        from PyQt5.QtGui import QDrag
        md = QMimeData()
        md.setUrls([QUrl.fromLocalFile(p) for p in paths])
        drag = QDrag(self)
        drag.setMimeData(md)
        drag.exec_(Qt.CopyAction | Qt.MoveAction, Qt.CopyAction)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.setDropAction(Qt.CopyAction)
            e.accept()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.setDropAction(Qt.CopyAction)
            e.accept()
        else:
            e.ignore()

    def dropEvent(self, e):
        if not e.mimeData().hasUrls():
            return
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        target = self.tab.path
        idx = self.indexAt(e.pos())
        if idx.isValid():
            p = self.tab.path_of(idx)
            if p and os.path.isdir(p) and p not in paths:
                target = p
        move = bool(e.keyboardModifiers() & Qt.ShiftModifier)
        e.setDropAction(Qt.CopyAction)
        e.accept()
        if paths:
            self.dropRequested.emit(paths, target, move)


# --------------------------------------------------------------------------------------
# Pestaña (una carpeta) y panel
# --------------------------------------------------------------------------------------


class FileTab(QWidget):
    pathChanged = pyqtSignal(str)
    selectionChanged = pyqtSignal()

    def __init__(self, pane, path, show_hidden):
        super().__init__()
        self.pane = pane
        self.path = ""
        self.back, self.fwd = [], []
        self.pending_select = None
        self.flat = False
        self.flat_worker = None
        self.flat_loading = False
        self.flat_truncated = False
        self._icon_cache = {}
        self.hidden_count = 0

        self.model = FSModel(self)
        self.model.setReadOnly(True)
        self.model.setNameFilterDisables(False)
        self.flat_model = QStandardItemModel(self)
        self.flat_model.setHorizontalHeaderLabels([_("Ruta relativa"), _("Tamaño"), _("Tipo"), _("Modificado"), _("Permisos"), _("Propietario")])
        self.flat_model.setSortRole(Qt.UserRole + 1)

        self.view = FileView(self)
        self.view.heart_init(pane.main, lambda idx: (os.path.normpath(self.model.filePath(idx))
                                                     if not self.flat and idx.model() is self.model and self.model.isDir(idx)
                                                     else None))
        self.view.setModel(self.model)
        self.view.sortByColumn(0, Qt.AscendingOrder)
        self._setup_header()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.view)

        self.model.directoryLoaded.connect(self._on_loaded)
        self.view.doubleClicked.connect(self.open_index)
        self.view.enterPressed.connect(lambda: self.open_index(self.view.currentIndex()))
        self.view.backPressed.connect(self.go_up)
        self._connect_selection()
        self.apply_prefs(pane.main.prefs)
        self.set_hidden(show_hidden)
        self.navigate(path if os.path.isdir(path) else os.path.expanduser("~"), record=False)

    def apply_prefs(self, prefs):
        self.prefs = prefs
        pad = {"Compacto": 0, "Normal": 2, "Amplio": 5}.get(prefs["row_spacing"], 2)
        self.view.setStyleSheet(f"QTreeView::item {{ padding-top: {pad}px; padding-bottom: {pad}px; }}")
        self.set_expandable(prefs["expandable"] and not self.flat)
        self.view.viewport().update()

    def set_expandable(self, on):
        self.view.setRootIsDecorated(on)
        self.view.setItemsExpandable(on)
        self.view.setIndentation(self.prefs["expand_indent"] if on else 0)
        if not on:
            self.view.collapseAll()

    def _count_hidden(self):
        self.hidden_count = 0
        if self.show_hidden or self.flat:
            return
        try:
            with os.scandir(self.path) as it:
                self.hidden_count = sum(1 for e in it if e.name.startswith("."))
        except OSError:
            pass

    def _setup_header(self):
        h = self.view.header()
        h.setSectionResizeMode(QHeaderView.Interactive)
        h.setStretchLastSection(False)
        widths = [260, 95, 110, 145, 125, 110]
        for i, w in enumerate(widths):
            self.view.setColumnWidth(i, w)

    def _connect_selection(self):
        self.view.selectionModel().selectionChanged.connect(lambda *a: self.selectionChanged.emit())

    # --- navegación ---
    def navigate(self, path, record=True, select=None):
        path = os.path.abspath(os.path.expanduser(path))
        if not os.path.isdir(path):
            return False
        if not os.access(path, os.R_OK | os.X_OK):
            QMessageBox.warning(self, APP_NAME, _("Sin permiso para abrir:\n{path}").format(path=path))
            return False
        if self.flat:
            self.set_flat(False, refresh=False)
        if record and self.path and self.path != path:
            self.back.append(self.path)
            self.fwd.clear()
        self.path = path
        self.pending_select = select
        self.model.setRootPath(path)
        self.view.setRootIndex(self.model.index(path))
        self.view.clearSelection()
        self.pathChanged.emit(path)
        return True

    def go_back(self):
        if self.back:
            p = self.back.pop()
            self.fwd.append(self.path)
            self.navigate(p, record=False)

    def go_forward(self):
        if self.fwd:
            p = self.fwd.pop()
            self.back.append(self.path)
            self.navigate(p, record=False)

    def go_up(self):
        if self.flat:
            self.set_flat(False)
            return
        parent = os.path.dirname(self.path.rstrip(os.sep)) or os.sep
        if parent != self.path:
            self.navigate(parent, select=os.path.basename(self.path.rstrip(os.sep)))

    def refresh(self):
        if self.flat:
            self.set_flat(True)
            return
        p = self.path
        self.model.setRootPath("")
        self.model.setRootPath(p)
        self.view.setRootIndex(self.model.index(p))

    def _on_loaded(self, path):
        if path != self.path or self.flat:
            return
        self._count_hidden()
        if self.pending_select:
            idx = self.model.index(os.path.join(self.path, self.pending_select))
            if idx.isValid():
                self.view.setCurrentIndex(idx)
                self.view.scrollTo(idx)
            self.pending_select = None
        elif not self.view.currentIndex().isValid():
            root = self.view.rootIndex()
            if self.model.rowCount(root):
                self.view.selectionModel().setCurrentIndex(self.model.index(0, 0, root), QItemSelectionModel.NoUpdate)
        self.selectionChanged.emit()

    def select_name(self, name):
        idx = self.model.index(os.path.join(self.path, name))
        if idx.isValid():
            self.view.setCurrentIndex(idx)
            self.view.scrollTo(idx)
        else:
            self.pending_select = name

    # --- índices / rutas ---
    def path_of(self, idx):
        if not idx.isValid():
            return None
        if self.flat:
            return self.flat_model.item(idx.row(), 0).data(Qt.UserRole)
        return os.path.normpath(self.model.filePath(idx))

    def selected_paths(self):
        rows = self.view.selectionModel().selectedRows(0)
        paths = [self.path_of(i) for i in rows]
        if not paths:
            cur = self.view.currentIndex()
            if cur.isValid() and self.view.selectionModel().isSelected(cur):
                paths = [self.path_of(cur)]
        return [p for p in paths if p]

    def current_or_selected(self):
        paths = self.selected_paths()
        if not paths:
            p = self.path_of(self.view.currentIndex())
            if p:
                paths = [p]
        return paths

    def open_index(self, idx):
        p = self.path_of(idx)
        if not p:
            return
        if os.path.isdir(p):
            self.navigate(p)
        elif p.lower().endswith(".hfx"):
            self.pane.main.open_package(p)
        else:
            self.pane.main.audit(_("Abrió el archivo con la aplicación predeterminada: {p}").format(p=p), p)
            QDesktopServices.openUrl(QUrl.fromLocalFile(p))

    # --- filtros ---
    def set_hidden(self, show):
        self.show_hidden = show
        flags = QDir.AllEntries | QDir.NoDotAndDotDot | QDir.AllDirs | QDir.System
        if show:
            flags |= QDir.Hidden
        self.model.setFilter(flags)
        if self.path:
            self._count_hidden()
        if self.flat:
            self.set_flat(True)

    def set_name_filter(self, text):
        text = text.strip()
        if self.flat:
            t = text.lower()
            if not t and not getattr(self, "_flat_filtered", False):
                return                      # nada que mostrar u ocultar (evita recorrer miles de filas)
            pats = [x.strip() for x in t.split(";") if x.strip()]
            wild = any(c in t for c in "*?[")
            root = self.view.rootIndex()
            self.view.setUpdatesEnabled(False)
            for r in range(self.flat_model.rowCount()):
                name = os.path.basename(self.flat_model.item(r, 0).data(Qt.UserRole)).lower()
                ok = (not t) or (any(fnmatch.fnmatch(name, x) for x in pats) if wild else t in name)
                self.view.setRowHidden(r, root, not ok)
            self.view.setUpdatesEnabled(True)
            self._flat_filtered = bool(t)
            return
        if not text:
            self.model.setNameFilters([])
        elif any(c in text for c in "*?["):
            self.model.setNameFilters([t.strip() for t in text.split(";") if t.strip()])
        else:
            self.model.setNameFilters([f"*{text}*"])

    # --- vista plana (todos los archivos de todas las subcarpetas) ---
    def set_flat(self, on, refresh=True):
        if self.flat_worker:
            self.flat_worker.cancel()
            self.flat_worker.wait(2000)
            self.flat_worker = None
        self.flat = on
        if on:
            self.flat_model.removeRows(0, self.flat_model.rowCount())
            self._flat_filtered = False
            self.set_expandable(False)
            self.view.setModel(self.flat_model)
            self.view.setRootIndex(self.flat_model.invisibleRootItem().index())
            self._connect_selection()
            self._setup_header()
            self.view.setColumnWidth(0, 420)
            self.view.setSortingEnabled(False)
            self.flat_loading = True
            self._icon_cache = {}
            self.flat_worker = ListWorker(self.path, self.show_hidden)
            self.flat_worker.batch.connect(self._flat_batch)
            self.flat_worker.completed.connect(self._flat_done)
            self.flat_worker.start()
        else:
            self.view.setModel(self.model)
            self.view.setRootIndex(self.model.index(self.path))
            self._connect_selection()
            self._setup_header()
            self.set_expandable(self.prefs["expandable"])
        self.pane.update_status()

    def _flat_done(self, n):
        self.flat_loading = False
        self.flat_truncated = bool(self.flat_worker and self.flat_worker.truncated)
        if self.flat:
            self.view.setSortingEnabled(True)
            if self.pane.filter_edit.text().strip():
                self.set_name_filter(self.pane.filter_edit.text())
        self.selectionChanged.emit()

    def _flat_icon(self, p, st):
        key = "/" if stat.S_ISDIR(st.st_mode) else ("@" if stat.S_ISLNK(st.st_mode) else os.path.splitext(p)[1].lower())
        ic = self._icon_cache.get(key)
        if ic is None:
            ic = self._icon_cache[key] = self.model.iconProvider().icon(QFileInfo(p))
        return ic

    def _flat_batch(self, items):
        if not self.flat or self.sender() is not self.flat_worker:
            return
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        hidden_col = QColor(CURRENT_THEME["colors"]["hidden_text"])
        folder_col = QColor(CURRENT_THEME["colors"]["folder_text"])
        self.view.setUpdatesEnabled(False)
        for p, st, owner in items:
            rel = os.path.relpath(p, self.path)
            it0 = QStandardItem(rel)
            it0.setData(p, Qt.UserRole)
            it0.setData(rel.lower(), Qt.UserRole + 1)
            it0.setIcon(self._flat_icon(p, st))
            it1 = QStandardItem(human_size(st.st_size))
            it1.setData(st.st_size, Qt.UserRole + 1)
            it1.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            ext = os.path.splitext(p)[1].lower()
            it2 = QStandardItem(type_text(st) + (f" {ext}" if ext else ""))
            it2.setData(it2.text(), Qt.UserRole + 1)
            it3 = QStandardItem(datetime.datetime.fromtimestamp(st.st_mtime).strftime("%d/%m/%Y %H:%M:%S"))
            it3.setData(st.st_mtime, Qt.UserRole + 1)
            it4 = QStandardItem(stat.filemode(st.st_mode) + f"  {stat.S_IMODE(st.st_mode):04o}")
            it4.setFont(mono)
            it4.setData(it4.text(), Qt.UserRole + 1)
            it5 = QStandardItem(owner)
            it5.setData(it5.text(), Qt.UserRole + 1)
            row = [it0, it1, it2, it3, it4, it5]
            if stat.S_ISLNK(st.st_mode) and FSModel.bold_links:
                bf = QApplication.font()
                bf.setBold(True)
                bf.setItalic(True)
                it0.setFont(bf)
                it0.setToolTip(_("Enlace simbólico → ") + os.readlink(p) if os.path.islink(p) else "")
            if FSModel.dim_hidden and any(part.startswith(".") for part in rel.split(os.sep)):
                for it in row:
                    it.setForeground(hidden_col)
            elif stat.S_ISDIR(st.st_mode):
                for it in row:
                    it.setForeground(folder_col)
            for it in row:
                it.setEditable(False)
            self.flat_model.appendRow(row)
        self.view.setUpdatesEnabled(True)
        self.pane.update_status()

    def row_count(self):
        if self.flat:
            return self.flat_model.rowCount(), 0, self.flat_model.rowCount()
        root = self.view.rootIndex()
        n = self.model.rowCount(root)
        dirs = sum(1 for r in range(n) if self.model.isDir(self.model.index(r, 0, root)))
        return n, dirs, n - dirs

    def all_names(self):
        root = self.view.rootIndex()
        return {self.model.fileName(self.model.index(r, 0, root)): self.model.index(r, 0, root)
                for r in range(self.model.rowCount(root))}


class FilePane(QFrame):
    def __init__(self, main, name):
        super().__init__()
        self.main = main
        self.name = name
        self.locked = False
        self.setFrameShape(QFrame.StyledPanel)
        self.setLineWidth(2)
        self.setMinimumSize(280, 200)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(3)

        nav = QHBoxLayout()
        nav.setSpacing(2)

        def tb(icon, tip, slot):
            b = QToolButton()
            b.setIcon(icon)
            b.setToolTip(tip)
            b.setAutoRaise(True)
            b.clicked.connect(slot)
            nav.addWidget(b)
            return b

        st = QStyle
        tb(std_icon("go-previous", st.SP_ArrowBack), _("Atrás (Alt+Izquierda)"), lambda: self.tab().go_back())
        tb(std_icon("go-next", st.SP_ArrowForward), _("Adelante (Alt+Derecha)"), lambda: self.tab().go_forward())
        tb(std_icon("go-up", st.SP_ArrowUp), _("Subir (Retroceso)"), lambda: self.tab().go_up())
        tb(std_icon("go-home", st.SP_DirHomeIcon), _("Carpeta personal"), lambda: self.tab().navigate(os.path.expanduser("~")))
        tb(std_icon("view-refresh", st.SP_BrowserReload), _("Actualizar (Ctrl+R)"), lambda: self.tab().refresh())

        self.path_edit = QLineEdit()
        comp_model = QFileSystemModel(self)
        comp_model.setRootPath(QDir.rootPath())
        comp_model.setFilter(QDir.AllDirs | QDir.NoDotAndDotDot)
        comp = QCompleter(comp_model, self)
        comp.setCaseSensitivity(Qt.CaseInsensitive)
        self.path_edit.setCompleter(comp)
        self.path_edit.returnPressed.connect(self._path_entered)
        nav.addWidget(self.path_edit, 1)

        self.lock_btn = QToolButton()
        self.lock_btn.setCheckable(True)
        self.lock_btn.setAutoRaise(True)
        self.lock_btn.setIconSize(QSize(20, 20))
        self.lock_btn.setFixedSize(30, 28)
        self.lock_btn.setIcon(std_icon("lock-open"))
        self.lock_btn.setToolTip(_("Proteger este panel (solo lectura): bloquea cualquier operación que escriba en la carpeta mostrada"))
        self.lock_btn.toggled.connect(self._lock_clicked)
        nav.addWidget(self.lock_btn)
        lay.addLayout(nav)

        self.tabs = QTabWidget()
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._tab_changed)
        plus = QToolButton()
        plus.setText("+")
        plus.setAutoRaise(True)
        plus.setToolTip(_("Nueva pestaña (Ctrl+T)"))
        plus.clicked.connect(lambda: self.add_tab(self.tab().path if self.tabs.count() else os.path.expanduser("~")))
        self.tabs.setCornerWidget(plus, Qt.TopRightCorner)
        lay.addWidget(self.tabs, 1)

        frow = QHBoxLayout()
        self.filter_edit = QLineEdit()
        self.filter_edit.setPlaceholderText(_("Filtrar (texto o comodines: *.jpg;*.png)"))
        self.filter_edit.setClearButtonEnabled(True)
        self.filter_edit.textChanged.connect(lambda t: self.tab().set_name_filter(t))
        frow.addWidget(self.filter_edit)
        self.flat_btn = QToolButton()
        self.flat_btn.setText(_("Incluir subcarpetas"))
        self.flat_btn.setIcon(std_icon("view-flat"))
        self.flat_btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.flat_btn.setCheckable(True)
        self.flat_btn.setToolTip(_("Mostrar en una sola lista los archivos de esta carpeta y de todas sus subcarpetas "
                                   "(Ctrl+Shift+F). Vuelva a presionarlo para regresar a la vista normal."))
        self.flat_btn.toggled.connect(self._flat_toggled)
        frow.addWidget(self.flat_btn)
        lay.addLayout(frow)

        self.status = QLabel()
        self.status.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.status)

    # --- pestañas ---
    def tab(self):
        return self.tabs.currentWidget()

    def tab_list(self):
        return [self.tabs.widget(i) for i in range(self.tabs.count())]

    def add_tab(self, path, activate=True):
        t = FileTab(self, path, self.main.show_hidden)
        t.pathChanged.connect(lambda p, t=t: self._tab_path_changed(t, p))
        t.selectionChanged.connect(lambda t=t: self._selection_changed(t))
        v = t.view
        v.focused.connect(lambda: self.main.set_active(self))
        v.dropRequested.connect(lambda paths, tgt, mv: self.main.handle_drop(self, paths, tgt, mv))
        v.switchPane.connect(self.main.switch_pane)
        v.customContextMenuRequested.connect(lambda pos, v=v: self.main.context_menu(self, v, pos))
        i = self.tabs.addTab(t, self._tab_title(t.path))
        self.retitle_tab(t)
        if activate:
            self.tabs.setCurrentIndex(i)
            t.view.setFocus()
        return t

    def close_tab(self, i=None):
        if self.tabs.count() <= 1:
            return
        i = self.tabs.currentIndex() if i is None else i
        w = self.tabs.widget(i)
        if w.flat_worker:
            w.flat_worker.cancel()
            w.flat_worker.wait(2000)
        self.tabs.removeTab(i)
        w.deleteLater()

    def _tab_title(self, p):
        return os.path.basename(p.rstrip(os.sep)) or os.sep

    def _tab_path_changed(self, t, p):
        self.retitle_tab(t)
        self.main.audit(_("Panel {v}: navegó a {p}").format(v=1 if self is self.main.left else 2, p=p), p)
        if t is self.tab():
            self.path_edit.setText(p)
            self.flat_btn.blockSignals(True)
            self.flat_btn.setChecked(t.flat)
            self.flat_btn.blockSignals(False)
            self.refresh_lock()
            self.main.pane_path_changed(self)

    def _tab_changed(self, i):
        t = self.tab()
        if not t:
            return
        self.path_edit.setText(t.path)
        self.flat_btn.blockSignals(True)
        self.flat_btn.setChecked(t.flat)
        self.flat_btn.blockSignals(False)
        self.filter_edit.blockSignals(True)
        self.filter_edit.clear()
        self.filter_edit.blockSignals(False)
        t.set_name_filter("")
        self.refresh_lock()
        self.main.pane_path_changed(self)

    def retitle_tab(self, t):
        i = self.tabs.indexOf(t)
        if i < 0:
            return
        root = self.main.usb_root_for(t.path)
        self.tabs.setTabText(i, ("🔒 " if root else "") + self._tab_title(t.path))
        self.tabs.setTabToolTip(i, t.path + (_("\n(unidad externa protegida: solo lectura)") if root else ""))

    def _selection_changed(self, t):
        if t is self.tab():
            self.update_status()
            self.main.selection_changed(self)

    def _flat_toggled(self, on):
        self.tab().set_flat(on)
        self.tab().set_name_filter(self.filter_edit.text())

    def _path_entered(self):
        p = os.path.expanduser(self.path_edit.text().strip())
        if os.path.isdir(p):
            self.tab().navigate(p)
        elif os.path.lexists(p):
            self.tab().navigate(os.path.dirname(p), select=os.path.basename(p))
        else:
            QMessageBox.warning(self, APP_NAME, _("La ruta no existe:\n{p}").format(p=p))
            self.path_edit.setText(self.tab().path)
            return
        self.tab().view.setFocus()

    @property
    def path(self):
        return self.tab().path

    # --- protección ---
    def usb_root(self):
        return self.main.usb_root_for(self.tab().path) if self.tabs.count() else None

    def is_protected_view(self):
        if self.locked or self.usb_root():
            return True
        dev = self.main.usb_device_for(self.tab().path) if self.tabs.count() and hasattr(self.main, "usb") else None
        return bool(dev) and mount_is_ro(dev["mountpoint"])

    def _lock_clicked(self, on):
        dev = self.main.usb_device_for(self.tab().path) if self.tabs.count() else None
        if dev:
            # En una unidad externa el candado bloquea o desbloquea toda la unidad, en vivo
            self.locked = False
            self.main.usb_set_writable(dev, not on)
            return
        if on:
            self.set_locked(True)
            return
        root = self.usb_root()
        if root:
            self.main.protected_roots.discard(root)
            self.main.audit(_("Quitó la protección de la unidad {root}").format(root=root), root)
        self.set_locked(False)
        self.main.refresh_locks()

    def set_locked(self, on):
        self.locked = on
        self.refresh_lock()
        if hasattr(self.main, "acts"):
            self.main.set_active(self.main.active)

    def refresh_lock(self):
        on = self.is_protected_view()
        self.lock_btn.blockSignals(True)
        self.lock_btn.setChecked(on)
        self.lock_btn.blockSignals(False)
        self.lock_btn.setIcon(temas.icon("lock", "#d63031") if on else std_icon("lock-open"))
        dev = self.main.usb_device_for(self.tab().path) if self.tabs.count() and hasattr(self.main, "usb") else None
        if dev and on:
            tip = _("Unidad externa BLOQUEADA (solo lectura): {root}\nClic para desbloquearla y poder escribir").format(root=dev["mountpoint"])
        elif dev:
            tip = _("Unidad externa DESBLOQUEADA (se puede escribir): {root}\nClic para bloquearla en solo lectura").format(root=dev["mountpoint"])
        else:
            tip = _("Proteger este panel (solo lectura): bloquea cualquier operación que escriba en la carpeta mostrada")
        self.lock_btn.setToolTip(tip)
        self.update_status()
        self.main.update_active_style()

    def set_active_style(self, active):
        hl = CURRENT_THEME["colors"]["accent"]
        prot = self.is_protected_view()
        col = "#c0392b" if prot else hl
        if active:
            self.setStyleSheet(f"FilePane {{ border: 2px solid {col}; border-radius: 4px; }}")
        else:
            self.setStyleSheet("FilePane { border: 2px solid transparent; border-radius: 4px; }"
                               if not prot else
                               "FilePane { border: 2px dashed #c0392b; border-radius: 4px; }")

    # --- estado ---
    def update_status(self):
        t = self.tab()
        if not t:
            return
        n, d, f = t.row_count()
        sel = t.selected_paths()
        selsize = 0
        for p in sel:
            try:
                st = os.lstat(p)
                if not stat.S_ISDIR(st.st_mode):
                    selsize += st.st_size
            except OSError:
                pass
        try:
            du = shutil.disk_usage(t.path)
            free = _("Libre: {v} de {v2}").format(v=human_size(du.free), v2=human_size(du.total))
        except OSError:
            free = ""
        if t.flat:
            if t.flat_loading:
                txt = _("Buscando en subcarpetas… {n} archivos").format(n=n)
            elif t.flat_truncated:
                txt = _("Todas las subcarpetas: primeros {n} archivos (hay más; entre a una subcarpeta)").format(n=n)
            else:
                txt = _("Todas las subcarpetas: {n} archivos").format(n=n)
        else:
            txt = _("{d} carpetas, {f} archivos").format(d=d, f=f)
        if t.hidden_count and not t.show_hidden and not t.flat:
            txt += _(" ({hidden_count} ocultos sin mostrar · Ctrl+H)").format(hidden_count=t.hidden_count)
        if sel:
            txt += _("  |  {n} seleccionados ({v})").format(n=len(sel), v=human_size(selsize))
        txt += f"  |  {free}"
        root = self.usb_root()
        if root:
            txt = (_("🔒 UNIDAD PROTEGIDA") + (_(" · montada en solo lectura") if mount_is_ro(root) else "") + "  |  " + txt)
        elif self.locked:
            txt = _("🔒 PROTEGIDO (solo lectura)  |  ") + txt
        self.status.setText(txt)


# --------------------------------------------------------------------------------------
# Diálogos
# --------------------------------------------------------------------------------------


class HashDialog(QDialog):
    HEADERS = [_("Ruta"), _("Nombre"), _("Tipo"), _("Tamaño (bytes)"), _("Modificado (mtime)"), _("Último acceso (atime)"),
               _("Cambio metadatos (ctime)"), _("Permisos"), _("Propietario"), "MD5", "SHA-1", "SHA-256", _("Nota")]

    def __init__(self, main, paths, title=_("Hash y listado forense"), algos=("md5", "sha1", "sha256"),
                 recursive=True, autostart=True):
        super().__init__(main)
        self.main = main
        self.paths = list(paths)
        self.worker = None
        self.setWindowTitle(title)
        self.resize(1200, 600)
        lay = QVBoxLayout(self)

        top = QHBoxLayout()
        self.cbs = {}
        for a, label in (("md5", "MD5"), ("sha1", "SHA-1"), ("sha256", "SHA-256")):
            cb = QCheckBox(label)
            cb.setChecked(a in algos)
            self.cbs[a] = cb
            top.addWidget(cb)
        self.rec = QCheckBox(_("Incluir subcarpetas"))
        self.rec.setChecked(recursive)
        top.addWidget(self.rec)
        top.addStretch()
        self.start_btn = QPushButton(_("Calcular"))
        self.start_btn.clicked.connect(self.start)
        top.addWidget(self.start_btn)
        self.stop_btn = QPushButton(_("Detener"))
        self.stop_btn.clicked.connect(self.stop)
        self.stop_btn.setEnabled(False)
        top.addWidget(self.stop_btn)
        lay.addLayout(top)

        lay.addWidget(QLabel(_("Origen: ") + "; ".join(self.paths[:5]) + (" …" if len(self.paths) > 5 else "")))

        self.table = QTableWidget(0, len(self.HEADERS))
        self.table.setHorizontalHeaderLabels(self.HEADERS)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.setColumnHidden(0, True)
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        self.mono = mono
        lay.addWidget(self.table, 1)

        self.status = QLabel("")
        lay.addWidget(self.status)

        bot = QHBoxLayout()
        for text, slot in ((_("Exportar CSV…"), self.export_csv), (_("Exportar reporte HTML…"), self.export_html),
                           (_("Exportar .sha256 / .md5…"), self.export_sums), (_("Copiar seleccionados"), self.copy_sel)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            bot.addWidget(b)
        bot.addStretch()
        close = QPushButton(_("Cerrar"))
        close.clicked.connect(self.close)
        bot.addWidget(close)
        lay.addLayout(bot)
        if autostart:
            QTimer.singleShot(0, self.start)

    def algos(self):
        return [a for a, cb in self.cbs.items() if cb.isChecked()]

    def start(self):
        self.stop()
        self.table.setRowCount(0)
        self.rows = []
        self.started = datetime.datetime.now().astimezone()
        for i, a in enumerate(ALGOS):
            self.table.setColumnHidden(9 + i, a not in self.algos())
        self.worker = HashWorker(self.paths, self.algos(), self.rec.isChecked())
        self.worker.row.connect(self.add_row)
        self.worker.status.connect(lambda p: self.status.setText(_("Procesando: {p}").format(p=p)))
        self.worker.completed.connect(self._finished)
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.worker.start()

    def stop(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(5000)

    def add_row(self, row):
        self.rows.append(row)
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, v in enumerate(row):
            text = str(v)
            if c == 3 and v != "":
                text = f"{v:,}".replace(",", " ")
            it = QTableWidgetItem(text)
            if c >= 9:
                it.setFont(self.mono)
            if c == 3:
                it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            it.setToolTip(row[0])
            self.table.setItem(r, c, it)

    def _finished(self):
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        files = sum(1 for r in self.rows if r[2] == _("Archivo"))
        total = sum(r[3] for r in self.rows if isinstance(r[3], int) and r[2] == _("Archivo"))
        self.status.setText(_("Terminado: {n} elementos, {files} archivos, {v}").format(n=len(self.rows), files=files, v=human_size(total)))
        self.table.resizeColumnsToContents()
        if self.table.columnWidth(1) > 350:
            self.table.setColumnWidth(1, 350)

    def closeEvent(self, e):
        self.stop()
        super().closeEvent(e)

    def _ask_save(self, title, default, filt):
        start = os.path.join(self.main.other_pane().path, default)
        fn, _f = QFileDialog.getSaveFileName(self, title, start, filt)
        return fn

    def _header_lines(self):
        return [(_("Perito"), self.main.perito), (_("Herramienta"), f"{APP_NAME} v{APP_VERSION}"),
                (_("Fecha de generación"), self.started.strftime("%Y-%m-%d %H:%M:%S %z")),
                (_("Equipo"), socket.gethostname()), (_("Usuario del sistema"), getpass.getuser()),
                (_("Origen"), "; ".join(self.paths)),
                (_("Algoritmos"), ", ".join(a.upper() for a in self.algos()) or _("Ninguno"))]

    def _visible_cols(self):
        return [c for c in range(len(self.HEADERS)) if c == 0 or not self.table.isColumnHidden(c)]

    def export_csv(self):
        fn = self._ask_save(_("Exportar CSV"), "listado_forense.csv", _("CSV (*.csv)"))
        if not fn:
            return
        cols = self._visible_cols()
        with open(fn, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow([self.HEADERS[c] for c in cols])
            for r in self.rows:
                w.writerow([r[c] for c in cols])
        self._saved(fn)

    def export_html(self):
        fn = self._ask_save(_("Exportar reporte HTML"), "reporte_forense.html", _("HTML (*.html)"))
        if not fn:
            return
        cols = self._visible_cols()
        head = "".join(f"<tr><th>{html.escape(k)}</th><td>{html.escape(v)}</td></tr>" for k, v in self._header_lines())
        ths = "".join(f"<th>{html.escape(self.HEADERS[c])}</th>" for c in cols)
        trs = []
        for r in self.rows:
            tds = "".join(f"<td class='{'h' if c >= 9 else ''}'>{html.escape(str(r[c]))}</td>" for c in cols)
            trs.append(f"<tr>{tds}</tr>")
        titulo = html.escape(_("Reporte de hash y listado de archivos"))
        doc = f"""<!DOCTYPE html><html lang="{i18n.current.split('_')[0]}"><head><meta charset="utf-8">
<title>{titulo}</title>
<style>body{{font-family:Arial,sans-serif;font-size:11px;margin:20px}}h1{{font-size:16px}}
table{{border-collapse:collapse;margin-bottom:16px}}th,td{{border:1px solid #999;padding:3px 5px;vertical-align:top}}
th{{background:#e8e8e8;text-align:left}}td.h{{font-family:monospace;word-break:break-all}}</style></head><body>
<h1>{titulo}</h1><table>{head}</table>
<table><tr>{ths}</tr>{''.join(trs)}</table>
<p>{html.escape(_("Total de elementos: {n}").format(n=len(self.rows)))}</p></body></html>"""
        with open(fn, "w", encoding="utf-8") as f:
            f.write(doc)
        self._saved(fn)

    def export_sums(self):
        algos = self.algos()
        if not algos:
            return
        algo = algos[-1]
        if len(algos) > 1:
            algo, ok = QInputDialog.getItem(self, _("Formato"), _("Algoritmo:"), algos, len(algos) - 1, False)
            if not ok:
                return
        fn = self._ask_save(_("Exportar archivo de sumas"), f"hashes.{algo}", f"*.{algo}")
        if not fn:
            return
        col = 9 + ALGOS.index(algo)
        with open(fn, "w", encoding="utf-8") as f:
            for r in self.rows:
                if r[col]:
                    f.write(f"{r[col]}  {r[0]}\n")
        self._saved(fn, extra=_("\n\nVerificable con:  {algo}sum -c \"{v}\"").format(algo=algo, v=os.path.basename(fn)))

    def _saved(self, fn, extra=""):
        QMessageBox.information(self, APP_NAME, _("Guardado en:\n{fn}{extra}").format(fn=fn, extra=extra))

    def copy_sel(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()})
        cols = [c for c in self._visible_cols() if c != 0]
        lines = ["\t".join(self.HEADERS[c] for c in cols)]
        for r in rows:
            lines.append("\t".join(str(self.rows[r][c]) for c in cols))
        QApplication.clipboard().setText("\n".join(lines))


class VerifyDialog(QDialog):
    def __init__(self, parent, rows):
        super().__init__(parent)
        self.rows = rows
        self.setWindowTitle(_("Resultado de copia verificada (SHA-256)"))
        self.resize(1100, 500)
        lay = QVBoxLayout(self)
        bad = sum(1 for r in rows if not r[5])
        lab = QLabel(_("<b>{n}</b> archivos copiados — ").format(n=len(rows))
                     + (_("<span style='color:green'><b>todos los hashes coinciden</b></span>") if not bad
                        else _("<span style='color:red'><b>{bad} NO coinciden</b></span>").format(bad=bad)))
        lay.addWidget(lab)
        t = QTableWidget(len(rows), 5)
        t.setHorizontalHeaderLabels([_("Origen"), _("Destino"), _("Tamaño"), "SHA-256", _("Resultado")])
        t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        for i, (s, d, size, hs, hd, ok) in enumerate(rows):
            vals = [s, d, human_size(size), hs if ok else f"{hs} ≠ {hd}", _("Coincide") if ok else _("NO COINCIDE")]
            for c, v in enumerate(vals):
                it = QTableWidgetItem(v)
                if c == 3:
                    it.setFont(mono)
                if c == 4:
                    it.setForeground(QColor("green" if ok else "red"))
                t.setItem(i, c, it)
        t.resizeColumnsToContents()
        lay.addWidget(t, 1)
        b = QHBoxLayout()
        exp = QPushButton(_("Exportar CSV…"))
        exp.clicked.connect(self.export)
        b.addWidget(exp)
        b.addStretch()
        c = QPushButton(_("Cerrar"))
        c.clicked.connect(self.accept)
        b.addWidget(c)
        lay.addLayout(b)

    def export(self):
        fn, _f = QFileDialog.getSaveFileName(self, _("Exportar"), "copia_verificada.csv", _("CSV (*.csv)"))
        if not fn:
            return
        with open(fn, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow([_("Origen"), _("Destino"), _("Tamaño (bytes)"), _("SHA-256 origen"), _("SHA-256 destino"), _("Coincide")])
            for s, d, size, hs, hd, ok in self.rows:
                w.writerow([s, d, size, hs, hd, _("Sí") if ok else _("NO")])


class PermissionsDialog(QDialog):
    """Editor de permisos (chmod) y propietario (chown)."""

    def __init__(self, main, paths):
        super().__init__(main)
        self.main = main
        self.paths = paths
        self.setWindowTitle(_("Permisos y propietario"))
        self.setMinimumWidth(680)
        st0 = os.lstat(paths[0])
        mode = stat.S_IMODE(st0.st_mode)
        lay = QVBoxLayout(self)

        if len(paths) == 1:
            info = _("<b>{v}</b><br>Actual: <tt>{v2}  {mode:04o}</tt>  —  {v3}").format(v=html.escape(paths[0]), v2=stat.filemode(st0.st_mode), mode=mode, v3=owner_of(st0))
        else:
            info = _("<b>{n} elementos seleccionados</b> (se muestran los permisos del primero)").format(n=len(paths))
        il = QLabel(info)
        il.setWordWrap(True)
        lay.addWidget(il)

        gb = QGroupBox(_("Permisos"))
        g = QGridLayout(gb)
        for c, h in enumerate(["", _("Lectura"), _("Escritura"), _("Ejecución / Acceso")]):
            g.addWidget(QLabel(f"<b>{h}</b>"), 0, c)
        self.bits = {}
        spec = [(_("Propietario"), [stat.S_IRUSR, stat.S_IWUSR, stat.S_IXUSR]),
                (_("Grupo"), [stat.S_IRGRP, stat.S_IWGRP, stat.S_IXGRP]),
                (_("Otros"), [stat.S_IROTH, stat.S_IWOTH, stat.S_IXOTH])]
        for r, (name, bits) in enumerate(spec, 1):
            g.addWidget(QLabel(name), r, 0)
            for c, b in enumerate(bits, 1):
                cb = QCheckBox()
                cb.setChecked(bool(mode & b))
                cb.toggled.connect(self._bits_to_octal)
                self.bits[b] = cb
                g.addWidget(cb, r, c, Qt.AlignCenter)
        sp = QHBoxLayout()
        for b, label in ((stat.S_ISUID, "SetUID"), (stat.S_ISGID, "SetGID"), (stat.S_ISVTX, _("Sticky"))):
            cb = QCheckBox(label)
            cb.setChecked(bool(mode & b))
            cb.toggled.connect(self._bits_to_octal)
            self.bits[b] = cb
            sp.addWidget(cb)
        g.addLayout(sp, 4, 0, 1, 4)
        g.addWidget(QLabel(_("Octal:")), 5, 0)
        self.octal = QLineEdit(f"{mode:04o}")
        self.octal.setMaxLength(4)
        self.octal.setFixedWidth(70)
        self.octal.textEdited.connect(self._octal_to_bits)
        g.addWidget(self.octal, 5, 1)
        self.symbolic = QLabel()
        self.symbolic.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        g.addWidget(self.symbolic, 5, 2, 1, 2)
        lay.addWidget(gb)

        presets = QHBoxLayout()
        presets.addWidget(QLabel(_("Rápidos:")))
        for txt, val in (("644", 0o644), ("664", 0o664), ("600", 0o600), ("755", 0o755),
                         ("775", 0o775), ("700", 0o700), ("444", 0o444)):
            b = QPushButton(txt)
            b.clicked.connect(lambda _, v=val: self._set_mode(v))
            presets.addWidget(b)
        presets.addStretch()
        lay.addLayout(presets)

        go = QGroupBox(_("Propietario y grupo (cambiarlos normalmente requiere administrador)"))
        f = QFormLayout(go)
        self.owner = QComboBox()
        self.owner.setEditable(True)
        users = sorted({p.pw_name for p in plat.pwd.getpwall()})
        self.owner.addItems(users)
        self.group = QComboBox()
        self.group.setEditable(True)
        self.group.addItems(sorted({g.gr_name for g in plat.grp.getgrall()}))
        cur_o, cur_g = owner_of(st0).split(":", 1)
        self.owner.setCurrentText(cur_o)
        self.group.setCurrentText(cur_g)
        self.orig_owner = (cur_o, cur_g)
        f.addRow(_("Propietario:"), self.owner)
        f.addRow(_("Grupo:"), self.group)
        lay.addWidget(go)

        ga = QGroupBox(_("Aplicar a"))
        al = QVBoxLayout(ga)
        self.recursive = QCheckBox(_("Aplicar también a todo el contenido de las carpetas (recursivo)"))
        al.addWidget(self.recursive)
        self.scope = QComboBox()
        self.scope.addItems([_("Archivos y carpetas"), _("Solo archivos"), _("Solo carpetas")])
        self.scope.setEnabled(False)
        self.recursive.toggled.connect(self.scope.setEnabled)
        al.addWidget(self.scope)
        self.smart_x = QCheckBox(_("Ejecución inteligente: dar acceso (x) a carpetas, no a archivos"))
        al.addWidget(self.smart_x)
        lay.addWidget(ga)

        note = QLabel(_("<i>Nota pericial: cambiar permisos o propietario modifica la fecha ctime de cada elemento.</i>"))
        note.setWordWrap(True)
        lay.addWidget(note)

        bb = QDialogButtonBox(QDialogButtonBox.Cancel)
        self.apply_btn = bb.addButton(_("Aplicar"), QDialogButtonBox.AcceptRole)
        self.root_btn = bb.addButton(_("Aplicar como administrador"), QDialogButtonBox.ActionRole)
        self.apply_btn.clicked.connect(lambda: self.apply(False))
        self.root_btn.clicked.connect(lambda: self.apply(True))
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self._bits_to_octal()

    def mode(self):
        m = 0
        for b, cb in self.bits.items():
            if cb.isChecked():
                m |= b
        return m

    def _set_mode(self, v):
        for b, cb in self.bits.items():
            cb.blockSignals(True)
            cb.setChecked(bool(v & b))
            cb.blockSignals(False)
        self._bits_to_octal()

    def _bits_to_octal(self, *a):
        m = self.mode()
        self.octal.setText(f"{m:04o}")
        self.symbolic.setText(stat.filemode(stat.S_IFREG | m)[1:])

    def _octal_to_bits(self, t):
        try:
            v = int(t, 8)
        except ValueError:
            return
        if 0 <= v <= 0o7777:
            for b, cb in self.bits.items():
                cb.blockSignals(True)
                cb.setChecked(bool(v & b))
                cb.blockSignals(False)
            self.symbolic.setText(stat.filemode(stat.S_IFREG | v)[1:])

    def _targets(self):
        scope = self.scope.currentIndex() if self.recursive.isChecked() else 0
        out = []
        for p in self.paths:
            out.append(p)
            if self.recursive.isChecked() and os.path.isdir(p) and not os.path.islink(p):
                for root, dirs, files in os.walk(p, followlinks=False):
                    for d in dirs:
                        out.append(os.path.join(root, d))
                    for f in files:
                        out.append(os.path.join(root, f))
        res = []
        for p in out:
            if os.path.islink(p):
                continue
            isd = os.path.isdir(p)
            if p in self.paths or scope == 0 or (scope == 1 and not isd) or (scope == 2 and isd):
                res.append(p)
        return res

    def _mode_for(self, p):
        m = self.mode()
        if self.smart_x.isChecked():
            x = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH
            if os.path.isdir(p):
                for r, xb in ((stat.S_IRUSR, stat.S_IXUSR), (stat.S_IRGRP, stat.S_IXGRP), (stat.S_IROTH, stat.S_IXOTH)):
                    if m & r:
                        m |= xb
            else:
                m &= ~x
        return m

    def apply(self, as_root):
        targets = self._targets()
        if not targets:
            return
        if len(targets) > 1 and QMessageBox.question(
                self, APP_NAME, _("Se cambiarán los permisos de {n} elementos. ¿Continuar?").format(n=len(targets))) != QMessageBox.Yes:
            return
        o, g = self.owner.currentText().strip(), self.group.currentText().strip()
        chown = (o, g) != self.orig_owner
        errors = []
        if as_root:
            errors = self._apply_root(targets, chown, o, g)
        else:
            uid = gid = -1
            if chown:
                try:
                    uid = plat.pwd.getpwnam(o).pw_uid
                    gid = plat.grp.getgrnam(g).gr_gid
                except KeyError as e:
                    QMessageBox.warning(self, APP_NAME, _("Usuario o grupo inexistente: {e}").format(e=e))
                    return
            for p in targets:
                try:
                    os.chmod(p, self._mode_for(p))
                    if chown:
                        os.chown(p, uid, gid, follow_symlinks=False)
                except OSError as e:
                    errors.append(f"{p}: {e.strerror}")
        if errors:
            perm = any("Operation not permitted" in e or "Permission denied" in e or "no permitida" in e.lower()
                       for e in errors)
            msg = _("Algunos cambios no se aplicaron:\n\n") + "\n".join(errors[:20])
            if len(errors) > 20:
                msg += _("\n… y {v} más").format(v=len(errors) - 20)
            if perm and not as_root:
                msg += _("\n\n¿Reintentar como administrador?")
                if QMessageBox.question(self, APP_NAME, msg) == QMessageBox.Yes:
                    self.apply(True)
                return
            QMessageBox.warning(self, APP_NAME, msg)
        else:
            QMessageBox.information(self, APP_NAME, _("Permisos aplicados a {n} elementos.").format(n=len(targets)))
            self.accept()

    def _apply_root(self, targets, chown, o, g):
        if not shutil.which("pkexec"):
            return [_("No se encontró 'pkexec' para obtener privilegios de administrador.")]
        # Agrupar por modo para minimizar llamadas
        by_mode = {}
        for p in targets:
            by_mode.setdefault(self._mode_for(p), []).append(p)
        script = ["set -e"]
        import shlex
        for m, ps in by_mode.items():
            for i in range(0, len(ps), 200):
                script.append(f"chmod {m:04o} -- " + " ".join(shlex.quote(p) for p in ps[i:i + 200]))
        if chown:
            for i in range(0, len(targets), 200):
                script.append("chown -h " + shlex.quote(o + ':' + g) + " -- " +
                              " ".join(shlex.quote(p) for p in targets[i:i + 200]))
        r = subprocess.run(["pkexec", "sh", "-c", "\n".join(script)], capture_output=True, text=True)
        if r.returncode != 0:
            return [r.stderr.strip() or _("pkexec terminó con código {returncode} (¿cancelado?)").format(returncode=r.returncode)]
        return []


class PropertiesDialog(QDialog):
    def __init__(self, main, paths):
        super().__init__(main)
        self.main = main
        self.paths = paths
        self.worker = None
        self.setWindowTitle(_("Propiedades y metadatos"))
        self.setMinimumWidth(640)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.lines = []
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)

        def add(k, v):
            l = QLabel(str(v))
            l.setTextInteractionFlags(Qt.TextSelectableByMouse)
            l.setWordWrap(True)
            form.addRow(f"<b>{k}:</b>", l)
            self.lines.append((k, str(v)))
            return l

        if len(paths) == 1:
            p = paths[0]
            st = os.lstat(p)
            mime = QMimeDatabase().mimeTypeForFile(p)
            add(_("Nombre"), os.path.basename(p) or p)
            add(_("Ubicación"), os.path.dirname(p))
            add(_("Tipo"), f"{type_text(st)} — {mime.comment()} ({mime.name()})")
            if stat.S_ISLNK(st.st_mode):
                add(_("Destino del enlace"), os.readlink(p))
            if stat.S_ISDIR(st.st_mode):
                self.size_lbl = add(_("Tamaño"), _("calculando…"))
            else:
                add(_("Tamaño"), _("{v} ({st_size:,} bytes)").format(v=human_size(st.st_size), st_size=st.st_size).replace(",", " "))
            bt = birth_time(p)
            add(_("Creación (birth)"), fmt_time(bt) if bt else _("No registrada por el sistema de archivos"))
            add(_("Modificación (mtime)"), fmt_time(st.st_mtime))
            add(_("Último acceso (atime)"), fmt_time(st.st_atime))
            add(_("Cambio de metadatos (ctime)"), ctime_text(st))
            add(_("Permisos"), perm_text(st)).setFont(mono)
            add(_("Propietario:grupo"), owner_of(st, p) if IS_WINDOWS else _("{v}  (UID {st_uid}, GID {st_gid})").format(v=owner_of(st), st_uid=st.st_uid, st_gid=st.st_gid))
            add(_("Inodo / Enlaces duros"), f"{st.st_ino} / {st.st_nlink}")
            add(_("Dispositivo"), dev_text(st))
            acc = [n for n, f in (("lectura", os.R_OK), ("escritura", os.W_OK), (_("ejecución"), os.X_OK))
                   if plat.access(p, f)]
            add(_("Tu acceso"), ", ".join(acc) or "ninguno")
            if stat.S_ISDIR(st.st_mode):
                self._calc_size([p])
        else:
            add(_("Elementos"), len(paths))
            add(_("Ubicación"), os.path.dirname(paths[0]))
            self.size_lbl = add(_("Tamaño total"), _("calculando…"))
            self._calc_size(paths)
        lay.addLayout(form)

        b = QHBoxLayout()
        for text, slot in ((_("Editar permisos…"), self.edit_perms), (_("Calcular hash…"), self.do_hash),
                           (_("Copiar al portapapeles"), self.copy)):
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            b.addWidget(btn)
        b.addStretch()
        c = QPushButton(_("Cerrar"))
        c.clicked.connect(self.accept)
        b.addWidget(c)
        lay.addLayout(b)

    def _calc_size(self, paths):
        self.worker = SizeWorker(paths)
        self.worker.result.connect(self._size_done)
        self.worker.start()

    def _size_done(self, t, f, d):
        txt = _("{v} ({t:,} bytes) — {f} archivos, {d} carpetas").format(v=human_size(t), t=t, f=f, d=d).replace(",", " ")
        self.size_lbl.setText(txt)
        self.lines = [(k, txt if k.startswith(_("Tamaño")) else v) for k, v in self.lines]

    def done(self, r):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(3000)
        super().done(r)

    def edit_perms(self):
        self.main.edit_permissions(self.paths)

    def do_hash(self):
        self.main.open_cdh(self.paths)

    def copy(self):
        QApplication.clipboard().setText("\n".join(f"{k}: {v}" for k, v in self.lines))


class BatchRenameDialog(QDialog):
    def __init__(self, main, paths):
        super().__init__(main)
        self.paths = sorted(paths, key=lambda p: os.path.basename(p).lower())
        self.setWindowTitle(_("Renombrado masivo"))
        self.done_pairs = []
        self.resize(900, 560)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.tpl = QLineEdit("{nombre}{ext}")
        form.addRow(_("Plantilla:"), self.tpl)
        form.addRow("", QLabel(_("<small>Variables: {nombre} {ext} {n} (contador) {fecha} {hora} (de modificación) {carpeta}</small>")))
        self.find = QLineEdit()
        self.repl = QLineEdit()
        self.regex = QCheckBox(_("Expresión regular"))
        fr = QHBoxLayout()
        fr.addWidget(self.find)
        fr.addWidget(QLabel("→"))
        fr.addWidget(self.repl)
        fr.addWidget(self.regex)
        form.addRow(_("Buscar → reemplazar:"), fr)
        self.case = QComboBox()
        self.case.addItems([_("Sin cambio"), _("minúsculas"), _("MAYÚSCULAS"), _("Tipo Título")])
        form.addRow(_("Mayúsculas:"), self.case)
        nr = QHBoxLayout()
        self.start = QSpinBox()
        self.start.setRange(0, 999999)
        self.start.setValue(1)
        self.digits = QSpinBox()
        self.digits.setRange(1, 10)
        self.digits.setValue(3)
        nr.addWidget(QLabel(_("Inicio")))
        nr.addWidget(self.start)
        nr.addWidget(QLabel(_("Dígitos")))
        nr.addWidget(self.digits)
        nr.addStretch()
        form.addRow(_("Contador {n}:"), nr)
        lay.addLayout(form)
        self.table = QTableWidget(len(self.paths), 3)
        self.table.setHorizontalHeaderLabels([_("Nombre actual"), _("Nombre nuevo"), _("Estado")])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        lay.addWidget(self.table, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Cancel)
        self.ok = bb.addButton(_("Renombrar"), QDialogButtonBox.AcceptRole)
        self.ok.clicked.connect(self.apply)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        for w in (self.tpl, self.find, self.repl):
            w.textChanged.connect(self.preview)
        self.regex.toggled.connect(self.preview)
        self.case.currentIndexChanged.connect(self.preview)
        self.start.valueChanged.connect(self.preview)
        self.digits.valueChanged.connect(self.preview)
        self.preview()

    def compute(self):
        res = []
        for i, p in enumerate(self.paths):
            d, fn = os.path.split(p)
            isd = os.path.isdir(p) and not os.path.islink(p)
            base, ext = (fn, "") if isd else os.path.splitext(fn)
            try:
                mt = datetime.datetime.fromtimestamp(os.lstat(p).st_mtime)
            except OSError:
                mt = datetime.datetime.now()
            name = (self.tpl.text().replace("{nombre}", base).replace("{ext}", ext)
                    .replace("{n}", str(self.start.value() + i).zfill(self.digits.value()))
                    .replace("{fecha}", mt.strftime("%Y%m%d")).replace("{hora}", mt.strftime("%H%M%S"))
                    .replace("{carpeta}", os.path.basename(d)))
            f = self.find.text()
            if f:
                if self.regex.isChecked():
                    try:
                        name = re.sub(f, self.repl.text(), name)
                    except re.error as e:
                        return None, _("Expresión regular inválida: {e}").format(e=e)
                else:
                    name = name.replace(f, self.repl.text())
            c = self.case.currentIndex()
            if c == 1:
                name = name.lower()
            elif c == 2:
                name = name.upper()
            elif c == 3:
                name = name.title()
            res.append(name)
        return res, None

    def preview(self):
        names, err = self.compute()
        ok_all = err is None
        srcs = set(self.paths)
        seen = {}
        for i, p in enumerate(self.paths):
            self.table.setItem(i, 0, QTableWidgetItem(os.path.basename(p)))
            if names is None:
                self.table.setItem(i, 1, QTableWidgetItem(""))
                self.table.setItem(i, 2, QTableWidgetItem(err))
                continue
            n = names[i]
            d = os.path.dirname(p)
            target = os.path.join(d, n)
            state = _("Sin cambio") if n == os.path.basename(p) else "OK"
            if not plat.name_is_valid(n):
                state = _("Nombre inválido")
            elif target in seen:
                state = _("Duplicado")
            elif target != p and os.path.lexists(target) and target not in srcs:
                state = _("Ya existe")
            seen[target] = i
            if state not in ("OK", _("Sin cambio")):
                ok_all = False
            self.table.setItem(i, 1, QTableWidgetItem(n))
            it = QTableWidgetItem(state)
            it.setForeground(QColor("green" if state == "OK" else ("gray" if state == _("Sin cambio") else "red")))
            self.table.setItem(i, 2, it)
        self.names = names
        self.ok.setEnabled(ok_all)

    def apply(self):
        names = self.names
        jobs = [(p, os.path.join(os.path.dirname(p), n)) for p, n in zip(self.paths, names)
                if os.path.basename(p) != n]
        errors = []
        temps = []
        self.done_pairs = []
        for i, (src, dst) in enumerate(jobs):
            tmp = os.path.join(os.path.dirname(src), f".__renombrando_{os.getpid()}_{i}")
            try:
                os.rename(src, tmp)
                temps.append((src, tmp, dst))
            except OSError as e:
                errors.append(f"{src}: {e.strerror}")
        for src, tmp, dst in temps:
            try:
                os.rename(tmp, dst)
                self.done_pairs.append((dst, src))
            except OSError as e:
                errors.append(f"{dst}: {e.strerror}")
                try:
                    os.rename(tmp, src)
                except OSError:
                    pass
        if errors:
            QMessageBox.warning(self, APP_NAME, _("Errores:\n") + "\n".join(errors[:20]))
        self.accept()


class SearchDialog(QDialog):
    def __init__(self, main, root):
        super().__init__(main)
        self.main = main
        self.worker = None
        self.setWindowTitle(_("Buscar archivos"))
        self.resize(950, 560)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        rr = QHBoxLayout()
        self.root = QLineEdit(root)
        br = QPushButton("…")
        br.clicked.connect(self._browse)
        rr.addWidget(self.root)
        rr.addWidget(br)
        form.addRow(_("Buscar en:"), rr)
        self.pattern = QLineEdit("*")
        form.addRow(_("Nombre (comodines, separar con ;):"), self.pattern)
        self.text = QLineEdit()
        self.text.setPlaceholderText(_("opcional — busca dentro del contenido de los archivos"))
        form.addRow(_("Texto contenido:"), self.text)
        opts = QHBoxLayout()
        self.ci = QCheckBox(_("Ignorar mayúsculas"))
        self.ci.setChecked(True)
        self.hidden = QCheckBox(_("Incluir ocultos"))
        self.hidden.setChecked(main.show_hidden)
        opts.addWidget(self.ci)
        opts.addWidget(self.hidden)
        opts.addStretch()
        self.go = QPushButton(_("Buscar"))
        self.go.setDefault(True)
        self.go.clicked.connect(self.toggle)
        opts.addWidget(self.go)
        form.addRow("", opts)
        lay.addLayout(form)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([_("Nombre"), _("Carpeta"), _("Tamaño"), _("Modificado")])
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSortingEnabled(True)
        self.table.doubleClicked.connect(self._goto)
        lay.addWidget(self.table, 1)
        self.status = QLabel(_("Doble clic en un resultado para ir a él en el panel activo."))
        lay.addWidget(self.status)
        bot = QHBoxLayout()
        h = QPushButton(_("Certificación Digital Hash de resultados…"))
        h.clicked.connect(self._hash)
        bot.addWidget(h)
        bot.addStretch()
        c = QPushButton(_("Cerrar"))
        c.clicked.connect(self.close)
        bot.addWidget(c)
        lay.addLayout(bot)
        self.results = []

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, _("Carpeta"), self.root.text())
        if d:
            self.root.setText(d)

    def toggle(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            return
        root = self.root.text().strip()
        if not os.path.isdir(root):
            QMessageBox.warning(self, APP_NAME, _("La carpeta no existe."))
            return
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        self.results = []
        pats = [p.strip() for p in self.pattern.text().split(";") if p.strip()] or ["*"]
        pats = [p if any(c in p for c in "*?[") else f"*{p}*" for p in pats]
        self.worker = SearchWorker(root, pats, self.text.text(), self.ci.isChecked(), self.hidden.isChecked())
        self.worker.found.connect(self._found)
        self.worker.status.connect(lambda p: self.status.setText(_("Buscando en: {p}").format(p=p)))
        self.worker.completed.connect(self._done)
        self.go.setText(_("Detener"))
        self.worker.start()

    def _found(self, p):
        self.results.append(p)
        r = self.table.rowCount()
        self.table.insertRow(r)
        try:
            st = os.lstat(p)
            size = "" if stat.S_ISDIR(st.st_mode) else human_size(st.st_size)
            mt = datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        except OSError:
            size = mt = ""
        it = QTableWidgetItem(os.path.basename(p))
        it.setData(Qt.UserRole, p)
        self.table.setItem(r, 0, it)
        self.table.setItem(r, 1, QTableWidgetItem(os.path.dirname(p)))
        self.table.setItem(r, 2, QTableWidgetItem(size))
        self.table.setItem(r, 3, QTableWidgetItem(mt))

    def _done(self, n):
        self.go.setText(_("Buscar"))
        self.table.setSortingEnabled(True)
        self.status.setText(_("{n} resultados. Doble clic para ir al archivo.").format(n=n))

    def _goto(self, idx):
        p = self.table.item(idx.row(), 0).data(Qt.UserRole)
        self.main.goto_file(p)

    def _hash(self):
        rows = sorted({i.row() for i in self.table.selectedIndexes()})
        paths = [self.table.item(r, 0).data(Qt.UserRole) for r in rows] or list(self.results)
        if paths:
            self.main.open_cdh(paths)

    def closeEvent(self, e):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(3000)
        super().closeEvent(e)


class FavoritesDialog(QDialog):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setWindowTitle(_("Administrar favoritos"))
        self.resize(500, 350)
        lay = QVBoxLayout(self)
        self.lst = QListWidget()
        self.lst.addItems(main.favorites)
        lay.addWidget(self.lst)
        b = QHBoxLayout()
        for text, slot in ((_("Subir"), lambda: self._move(-1)), (_("Bajar"), lambda: self._move(1)), (_("Quitar"), self._remove)):
            btn = QPushButton(text)
            btn.clicked.connect(slot)
            b.addWidget(btn)
        b.addStretch()
        ok = QPushButton(_("Aceptar"))
        ok.clicked.connect(self._ok)
        b.addWidget(ok)
        lay.addLayout(b)

    def _move(self, d):
        r = self.lst.currentRow()
        if r < 0 or not (0 <= r + d < self.lst.count()):
            return
        it = self.lst.takeItem(r)
        self.lst.insertItem(r + d, it)
        self.lst.setCurrentRow(r + d)

    def _remove(self):
        r = self.lst.currentRow()
        if r >= 0:
            self.lst.takeItem(r)

    def _ok(self):
        self.main.set_favorites([self.lst.item(i).text() for i in range(self.lst.count())])
        self.accept()


# --------------------------------------------------------------------------------------
# Favoritos
# --------------------------------------------------------------------------------------


class FavList(QListWidget):
    def __init__(self, fw):
        super().__init__()
        self.fw = fw
        self.setDragDropMode(QAbstractItemView.DragDrop)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setAcceptDrops(True)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.setUniformItemSizes(True)

    def dragEnterEvent(self, e):
        if e.source() is self:
            super().dragEnterEvent(e)
        elif e.mimeData().hasUrls():
            e.setDropAction(Qt.LinkAction)
            e.accept()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        if e.source() is self:
            super().dragMoveEvent(e)
        elif e.mimeData().hasUrls():
            e.setDropAction(Qt.LinkAction)
            e.accept()
        else:
            e.ignore()

    def dropEvent(self, e):
        if e.source() is self:
            super().dropEvent(e)
            QTimer.singleShot(0, self.fw.sync_order)
            return
        added = 0
        for u in e.mimeData().urls():
            p = u.toLocalFile()
            if p and os.path.isdir(p):
                self.fw.main.add_favorite(p)
                added += 1
        e.setDropAction(Qt.LinkAction)
        e.accept()


class FavoritesWidget(QWidget):
    """Lista de favoritos (se usa en el panel Favoritos y dentro del árbol de carpetas)."""

    def __init__(self, main, compact=False):
        super().__init__()
        self.main = main
        lay = QVBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(2)
        if not compact:
            bar = QHBoxLayout()
            bar.setSpacing(2)
            for text, tip, slot in (("♥ +", _("Agregar la carpeta actual del panel activo (Ctrl+D)"), lambda: self.main.add_favorite(self.main.active.path)),
                                    ("✎", _("Renombrar: poner un nombre corto al favorito"), self.rename_current),
                                    ("▲", _("Subir"), lambda: self.move_current(-1)),
                                    ("▼", _("Bajar"), lambda: self.move_current(1)),
                                    ("✕", _("Quitar de favoritos"), self.remove_current)):
                b = QToolButton()
                b.setText(text)
                b.setToolTip(tip)
                b.setAutoRaise(True)
                b.clicked.connect(slot)
                bar.addWidget(b)
            bar.addStretch()
            lay.addLayout(bar)
        self.list = FavList(self)
        self.list.setObjectName("lista_favoritos")
        self.list.itemClicked.connect(self._clicked)
        self.list.itemActivated.connect(lambda it: self.open(it, "activo"))
        self.list.customContextMenuRequested.connect(self._menu)
        lay.addWidget(self.list, 1)
        main.favoritesChanged.connect(self.refresh)
        self.refresh()

    def _path(self, it):
        return it.data(Qt.UserRole) if it else None

    def refresh(self):
        cur = self._path(self.list.currentItem())
        self.list.clear()
        if not self.main.favorites:
            it = QListWidgetItem(_("Clic en ♡ junto a una carpeta,\no arrastre carpetas aquí"))
            it.setFlags(Qt.NoItemFlags)
            self.list.addItem(it)
            return
        mono = QApplication.palette().color(QPalette.Disabled, QPalette.Text)
        for p in self.main.favorites:
            name = self.main.fav_names.get(p) or os.path.basename(p.rstrip(os.sep)) or p
            ext = p.startswith(("/media/", "/run/media/", "/mnt/"))
            icon = std_icon("drive-removable-media" if ext else "folder", QStyle.SP_DriveHDIcon if ext else QStyle.SP_DirIcon)
            it = QListWidgetItem(icon, name)
            it.setData(Qt.UserRole, p)
            ok = os.path.isdir(p)
            it.setToolTip(p + ("" if ok else _("\n(no disponible: ¿unidad desconectada?)")))
            if not ok:
                it.setForeground(mono)
                f = it.font()
                f.setItalic(True)
                it.setFont(f)
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled)
            self.list.addItem(it)
            if p == cur:
                self.list.setCurrentItem(it)

    def sync_order(self):
        order = [self._path(self.list.item(i)) for i in range(self.list.count())]
        order = [p for p in order if p]
        if order and order != self.main.favorites:
            self.main.set_favorites(order)

    def _clicked(self, it):
        if self.main.prefs["fav_click_opens"] and QApplication.mouseButtons() != Qt.RightButton:
            self.open(it, "activo")

    def open(self, it, where):
        p = self._path(it)
        if not p:
            return
        if not os.path.isdir(p):
            QMessageBox.information(self, APP_NAME, _("La carpeta no está disponible:\n{p}\n\nPuede que la unidad esté desconectada.").format(p=p))
            return
        if where == "pestaña":
            self.main.active.add_tab(p)
        elif where == "otro":
            o = self.main.other_pane()
            if not o.isVisible():
                o = self.main.active
            o.tab().navigate(p)
            self.main.set_active(o)
        else:
            self.main.active.tab().navigate(p)
            self.main.active.tab().view.setFocus()

    def rename_current(self, it=None):
        it = it or self.list.currentItem()
        p = self._path(it)
        if not p:
            return
        cur = self.main.fav_names.get(p) or os.path.basename(p.rstrip(os.sep)) or p
        name, ok = QInputDialog.getText(self, _("Renombrar favorito"),
                                        _("Nombre para mostrar (la carpeta no se renombra):\n{p}").format(p=p), text=cur)
        if ok:
            self.main.set_fav_name(p, name.strip())

    def move_current(self, d):
        r = self.list.currentRow()
        favs = list(self.main.favorites)
        if 0 <= r < len(favs) and 0 <= r + d < len(favs):
            favs[r], favs[r + d] = favs[r + d], favs[r]
            self.main.set_favorites(favs)
            self.list.setCurrentRow(r + d)

    def remove_current(self, it=None):
        p = self._path(it or self.list.currentItem())
        if p:
            self.main.remove_favorite(p)

    def _menu(self, pos):
        it = self.list.itemAt(pos)
        p = self._path(it)
        m = QMenu(self)
        if p:
            m.addAction(_("Abrir en el panel activo")).triggered.connect(lambda: self.open(it, "activo"))
            m.addAction(_("Abrir en una pestaña nueva")).triggered.connect(lambda: self.open(it, "pestaña"))
            m.addAction(_("Abrir en el otro panel")).triggered.connect(lambda: self.open(it, "otro"))
            m.addSeparator()
            m.addAction(_("Renombrar…")).triggered.connect(lambda: self.rename_current(it))
            m.addAction(_("Copiar ruta")).triggered.connect(lambda: QApplication.clipboard().setText(p))
            m.addSeparator()
            m.addAction(_("Quitar de favoritos")).triggered.connect(lambda: self.remove_current(it))
            m.addSeparator()
        m.addAction(_("Agregar carpeta actual del panel activo")).triggered.connect(
            lambda: self.main.add_favorite(self.main.active.path))
        m.exec_(self.list.viewport().mapToGlobal(pos))


# --------------------------------------------------------------------------------------
# Vista previa
# --------------------------------------------------------------------------------------


class PreviewWidget(QWidget):
    def __init__(self, main=None):
        super().__init__()
        self.main = main
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        nav = QHBoxLayout()
        nav.setSpacing(2)
        self.prev_btn = QToolButton()
        self.prev_btn.setArrowType(Qt.LeftArrow)
        self.prev_btn.setToolTip(_("Archivo anterior del panel activo"))
        self.next_btn = QToolButton()
        self.next_btn.setArrowType(Qt.RightArrow)
        self.next_btn.setToolTip(_("Archivo siguiente del panel activo"))
        self.only_img = QCheckBox(_("Solo imágenes"))
        self.only_img.setToolTip(_("Al usar anterior/siguiente, saltar los archivos que no son imagen"))
        open_btn = QToolButton()
        open_btn.setText(_("Abrir"))
        open_btn.setToolTip(_("Abrir con la aplicación predeterminada"))
        open_btn.clicked.connect(lambda: self.current and QDesktopServices.openUrl(QUrl.fromLocalFile(self.current)))
        if main:
            self.prev_btn.clicked.connect(lambda: main.step_file(-1, self.only_img.isChecked()))
            self.next_btn.clicked.connect(lambda: main.step_file(1, self.only_img.isChecked()))
        for wdg in (self.prev_btn, self.next_btn, self.only_img):
            nav.addWidget(wdg)
        nav.addStretch()
        nav.addWidget(open_btn)
        lay.addLayout(nav)
        self.title = QLabel()
        self.title.setWordWrap(True)
        self.title.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.title)
        self.stack = QStackedWidget()
        self.img = QLabel()
        self.img.setAlignment(Qt.AlignCenter)
        self.img.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Ignored)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.info = QLabel()
        self.info.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.info.setWordWrap(True)
        self.stack.addWidget(self.img)
        self.stack.addWidget(self.text)
        self.stack.addWidget(self.info)
        lay.addWidget(self.stack, 1)
        self.meta = QLabel()
        self.meta.setWordWrap(True)
        self.meta.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.meta)
        self.pix = None
        self.current = None

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._scale()

    def _scale(self):
        if self.pix and not self.pix.isNull():
            self.img.setPixmap(self.pix.scaled(self.img.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def show_path(self, p):
        if p == self.current:
            return
        self.current = p
        self.pix = None
        if not p:
            self.title.setText("")
            self.info.setText(_("Seleccione un archivo para ver su vista previa."))
            self.meta.setText("")
            self.stack.setCurrentWidget(self.info)
            return
        try:
            st = os.lstat(p)
        except OSError as e:
            self.info.setText(str(e))
            self.stack.setCurrentWidget(self.info)
            return
        self.title.setText(f"<b>{html.escape(os.path.basename(p) or p)}</b>")
        self.meta.setText(_("<small>{v} · {v2}<br>Modificado: {v3}<br>Permisos: <tt>{v4}</tt> · {v5}</small>").format(v=type_text(st), v2=human_size(st.st_size) if not stat.S_ISDIR(st.st_mode) else '', v3=fmt_time(st.st_mtime), v4=perm_text(st), v5=owner_of(st)))
        if stat.S_ISDIR(st.st_mode):
            try:
                ents = os.listdir(p)
                d = sum(1 for e in ents if os.path.isdir(os.path.join(p, e)))
                self.info.setText(_("Carpeta con {d} subcarpetas y {v} archivos.").format(d=d, v=len(ents) - d))
            except OSError as e:
                self.info.setText(_("No se puede leer: {strerror}").format(strerror=e.strerror))
            self.stack.setCurrentWidget(self.info)
            return
        if not stat.S_ISREG(st.st_mode):
            self.info.setText(_("Sin vista previa para este tipo de elemento."))
            self.stack.setCurrentWidget(self.info)
            return
        if self.main and self.main.preview_excluded(p):
            self.info.setText(_("Este tipo de archivo o ruta está en la lista de exclusión del visor\n"
                              "(Preferencias → Visor). Se omite la lectura."))
            self.stack.setCurrentWidget(self.info)
            return
        reader = QImageReader(p)
        if reader.canRead() and st.st_size < 200 * CHUNK:
            reader.setAutoTransform(True)
            img = reader.read()
            if not img.isNull():
                self.pix = QPixmap.fromImage(img)
                self.meta.setText(self.meta.text().replace("<br>", f" · {img.width()}×{img.height()} px<br>", 1))
                self.stack.setCurrentWidget(self.img)
                self._scale()
                return
        mime = QMimeDatabase().mimeTypeForFile(p)
        try:
            with open_noatime(p) as f:
                data = f.read(256 * 1024)
        except OSError as e:
            self.info.setText(_("No se puede leer: {strerror}").format(strerror=e.strerror))
            self.stack.setCurrentWidget(self.info)
            return
        is_text = mime.inherits("text/plain") or (b"\0" not in data[:8192] and self._decodes(data))
        if is_text:
            self.text.setPlainText(data.decode("utf-8", errors="replace") +
                                   (_("\n\n[… vista previa limitada a 256 KB …]") if st.st_size > len(data) else ""))
        else:
            self.text.setPlainText(_("[{v} — {v2}]  Vista hexadecimal (primeros 4 KB)\n\n").format(v=mime.comment(), v2=mime.name())
                                   + self._hex(data[:4096]))
        self.stack.setCurrentWidget(self.text)

    @staticmethod
    def _decodes(b):
        try:
            b.decode("utf-8")
            return True
        except UnicodeDecodeError as e:
            return e.start > len(b) - 4  # corte de carácter al final

    @staticmethod
    def _hex(b):
        out = []
        for i in range(0, len(b), 16):
            c = b[i:i + 16]
            hx = " ".join(f"{x:02x}" for x in c)
            asc = "".join(chr(x) if 32 <= x < 127 else "." for x in c)
            out.append(f"{i:08x}  {hx:<48}  {asc}")
        return "\n".join(out)

# --------------------------------------------------------------------------------------
# Paneles de la tercera columna: Propiedades, Metadatos y Hash
# --------------------------------------------------------------------------------------


class ExifWorker(QThread):
    result = pyqtSignal(int, list)

    def __init__(self, token, path):
        super().__init__()
        self.token, self.path = token, path

    def run(self):
        rows = []
        exe = shutil.which("exiftool")
        try:
            if exe:
                r = subprocess.run([exe, "-G", "-a", "-s", "-charset", "filename=utf8", "--", self.path],
                                   capture_output=True, text=True, timeout=30, errors="replace",
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                for line in r.stdout.splitlines():
                    m = re.match(r"^\[(.*?)\]\s+(\S+)\s*:\s?(.*)$", line)
                    if m and m.group(1) not in ("ExifTool",):
                        if m.group(1) == "System" and m.group(2) in ("Directory", "FileName"):
                            continue
                        rows.append((f"{m.group(1)}: {m.group(2)}", m.group(3)))
            else:
                try:
                    from PIL import Image, ExifTags
                    with Image.open(self.path) as im:
                        rows.append((_("Imagen: formato"), f"{im.format} {im.size[0]}×{im.size[1]} {im.mode}"))
                        for k, v in (im.getexif() or {}).items():
                            rows.append((_("EXIF: {v}").format(v=ExifTags.TAGS.get(k, k)), str(v)[:300]))
                except Exception:
                    pass
                rows.append((_("Aviso"), _("Para ver todos los metadatos internos instale exiftool (exiftool.org) y "
                                           "agréguelo al PATH de Windows.") if IS_WINDOWS else
                             _("Para ver todos los metadatos internos instale exiftool:\n"
                               "sudo apt install libimage-exiftool-perl")))
        except Exception as e:  # noqa
            rows.append((_("Error"), str(e)))
        self.result.emit(self.token, rows)


class SingleHashWorker(QThread):
    progress = pyqtSignal("qint64", "qint64")
    result = pyqtSignal(int, dict)

    def __init__(self, token, path, algos):
        super().__init__()
        self.token, self.path, self.algos = token, path, algos
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        hs = {a: hashlib.new(a) for a in self.algos}
        try:
            total = max(1, os.path.getsize(self.path))
            done = 0
            last = 0
            with open_noatime(self.path) as f:
                while not self._cancel:
                    b = f.read(CHUNK)
                    if not b:
                        break
                    for h in hs.values():
                        h.update(b)
                    done += len(b)
                    pct = int(done * 100 / total)
                    if pct != last:
                        last = pct
                        self.progress.emit(self.token, pct)
            if not self._cancel:
                self.result.emit(self.token, {a: h.hexdigest() for a, h in hs.items()})
        except OSError as e:
            self.result.emit(self.token, {"error": e.strerror or str(e)})


class _PanelBase(QWidget):
    """Mantiene vivos los hilos que ya no interesan hasta que terminen."""

    def __init__(self, main):
        super().__init__()
        self.main = main
        self.token = 0
        self._threads = []

    def _track(self, th):
        self._threads = [t for t in self._threads if t.isRunning()]
        self._threads.append(th)
        th.start()

    def stop_all(self):
        for t in self._threads:
            if hasattr(t, "cancel"):
                t.cancel()
            t.wait(2000)


class PropsPanel(_PanelBase):
    def __init__(self, main):
        super().__init__(main)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        self.form = QFormLayout()
        self.form.setLabelAlignment(Qt.AlignRight)
        lay.addLayout(self.form)
        lay.addStretch()
        b = QHBoxLayout()
        e = QPushButton(_("Editar permisos…"))
        e.clicked.connect(lambda: self.main.edit_permissions(self.paths))
        f = QPushButton(_("Completo…"))
        f.setToolTip(_("Propiedades y metadatos en ventana (Alt+Enter)"))
        f.clicked.connect(lambda: self.paths and PropertiesDialog(self.main, self.paths).exec_())
        b.addWidget(e)
        b.addWidget(f)
        lay.addLayout(b)
        self.paths = []
        self.size_lbl = None

    def _clear(self):
        while self.form.rowCount():
            self.form.removeRow(0)
        self.size_lbl = None

    def _add(self, k, v, mono=False):
        lab = QLabel(str(v))
        lab.setWordWrap(True)
        lab.setTextInteractionFlags(Qt.TextSelectableByMouse)
        if mono:
            lab.setFont(QFontDatabase.systemFont(QFontDatabase.FixedFont))
        self.form.addRow(f"<b>{k}:</b>", lab)
        return lab

    def show_paths(self, paths, folder):
        self.token += 1
        self._clear()
        self.paths = paths or ([folder] if folder else [])
        if not self.paths:
            return
        if len(self.paths) == 1:
            p = self.paths[0]
            try:
                st = os.lstat(p)
            except OSError as e:
                self._add(_("Error"), e.strerror)
                return
            mime = QMimeDatabase().mimeTypeForFile(p)
            self._add(_("Nombre"), os.path.basename(p) or p)
            self._add(_("Ubicación"), os.path.dirname(p) or "/")
            self._add(_("Tipo"), f"{type_text(st)} — {mime.comment()}")
            if stat.S_ISLNK(st.st_mode):
                self._add(_("Apunta a"), os.readlink(p))
            if stat.S_ISDIR(st.st_mode):
                self.size_lbl = self._add(_("Tamaño"), _("calculando…"))
            else:
                self._add(_("Tamaño"), _("{v}  ({st_size:,} bytes)").format(v=human_size(st.st_size), st_size=st.st_size).replace(",", " "))
            self._add(_("Modificado"), fmt_time(st.st_mtime))
            self._add(_("Permisos"), perm_text(st), mono=True)
            self._add(_("Propietario"), owner_of(st, p))
            acc = [n for n, f in (("lectura", os.R_OK), ("escritura", os.W_OK), (_("ejecución"), os.X_OK))
                   if plat.access(p, f)]
            self._add(_("Tu acceso"), ", ".join(acc) or "ninguno")
            self._add(_("Protegido"), _("Sí (panel en solo lectura)") if self.main.protected(p) else _("No"))
            if stat.S_ISDIR(st.st_mode):
                self._size([p])
        else:
            self._add(_("Elementos"), len(self.paths))
            self._add(_("Ubicación"), os.path.dirname(self.paths[0]))
            self.size_lbl = self._add(_("Tamaño total"), _("calculando…"))
            self._size(self.paths)

    def _size(self, paths):
        tok = self.token
        w = SizeWorker(paths)
        w.result.connect(lambda t, f, d, tok=tok: self._size_done(tok, t, f, d))
        self._track(w)

    def _size_done(self, tok, t, f, d):
        if tok == self.token and self.size_lbl:
            self.size_lbl.setText(_("{v}  ({t:,} bytes)\n{f} archivos, {d} carpetas").format(v=human_size(t), t=t, f=f, d=d).replace(",", " "))


class MetaPanel(_PanelBase):
    def __init__(self, main):
        super().__init__(main)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels([_("Campo"), _("Valor")])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.setColumnWidth(0, 170)
        self.table.setTextElideMode(Qt.ElideMiddle)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setWordWrap(True)
        self.table.setAlternatingRowColors(True)
        lay.addWidget(self.table, 1)
        b = QHBoxLayout()
        self.exif_cb = QCheckBox(_("Metadatos internos (exiftool)"))
        self.exif_cb.setChecked(True)
        self.exif_cb.toggled.connect(lambda: self.show_path(self.path, force=True))
        b.addWidget(self.exif_cb)
        b.addStretch()
        c = QPushButton(_("Copiar"))
        c.clicked.connect(self.copy)
        x = QPushButton(_("Exportar TXT…"))
        x.clicked.connect(self.export)
        b.addWidget(c)
        b.addWidget(x)
        lay.addLayout(b)
        self.path = None
        self.rows = []

    def _row(self, k, v, color=None, section=False):
        r = self.table.rowCount()
        self.table.insertRow(r)
        a = QTableWidgetItem(k)
        bv = QTableWidgetItem(str(v))
        bv.setToolTip(str(v))
        if section:
            f = QApplication.font()
            f.setBold(True)
            a.setFont(f)
            self.table.setSpan(r, 0, 1, 2)
        if color:
            bv.setForeground(QColor(color))
        self.table.setItem(r, 0, a)
        self.table.setItem(r, 1, bv)
        self.rows.append((k, str(v)))

    def show_path(self, p, force=False):
        if p == self.path and not force:
            return
        self.token += 1
        self.path = p
        self.table.setRowCount(0)
        self.table.clearSpans()
        self.rows = []
        if not p:
            return
        try:
            st = os.lstat(p)
        except OSError as e:
            self._row(_("Error"), e.strerror)
            return
        self._row(_("Sistema de archivos"), "", section=True)
        self._row(_("Archivo"), p)
        bt = birth_time(p)
        self._row(_("Creación (birth)"), fmt_time(bt) if bt else _("No registrada"))
        self._row(_("Modificación (mtime)"), fmt_time(st.st_mtime))
        self._row(_("Último acceso (atime)"), fmt_time(st.st_atime))
        self._row(_("Cambio de metadatos (ctime)"), ctime_text(st))
        if not stat.S_ISDIR(st.st_mode):
            self._row(_("Tamaño (bytes)"), f"{st.st_size:,}".replace(",", " "))
        self._row(_("Permisos"), perm_text(st))
        self._row(_("Propietario (UID:GID)"), owner_of(st, p) if IS_WINDOWS else f"{owner_of(st)} ({st.st_uid}:{st.st_gid})")
        self._row(_("Inodo / enlaces duros"), f"{st.st_ino} / {st.st_nlink}")
        self._row(_("Dispositivo"), dev_text(st))
        if stat.S_ISLNK(st.st_mode):
            self._row(_("Destino del enlace"), os.readlink(p))
        if stat.S_ISREG(st.st_mode):
            db = QMimeDatabase()
            by_content = db.mimeTypeForFile(p, QMimeDatabase.MatchContent)
            by_ext = db.mimeTypeForFile(p, QMimeDatabase.MatchExtension)
            self._row(_("Firma del archivo"), "", section=True)
            self._row(_("Tipo por contenido"), f"{by_content.comment()} ({by_content.name()})")
            self._row(_("Tipo por extensión"), f"{by_ext.comment()} ({by_ext.name()})")
            ext = os.path.splitext(p)[1]
            if ext and by_content.name() != "application/octet-stream" and not (
                    by_content.inherits(by_ext.name()) or by_ext.inherits(by_content.name())):
                self._row(_("Coincidencia"), _("⚠ La extensión NO coincide con el contenido"), color="#d35400")
            else:
                self._row(_("Coincidencia"), _("Correcta / sin discrepancia detectada"), color="#27ae60")
            try:
                with open_noatime(p) as f:
                    head = f.read(16)
                self._row(_("Primeros 16 bytes"), " ".join(f"{x:02x}" for x in head))
            except OSError:
                pass
            if self.exif_cb.isChecked() and not self.main.preview_excluded(p):
                self._row(_("Metadatos internos"), "", section=True)
                self._row("…", _("leyendo…"))
                tok = self.token
                w = ExifWorker(tok, p)
                w.result.connect(self._exif)
                self._track(w)

    def _exif(self, tok, rows):
        if tok != self.token:
            return
        last = self.table.rowCount() - 1
        if last >= 0 and self.table.item(last, 0).text() == "…":
            self.table.removeRow(last)
            self.rows.pop()
        if not rows:
            self._row(_("(sin metadatos internos)"), "")
        for k, v in rows:
            self._row(k, v)

    def copy(self):
        QApplication.clipboard().setText("\n".join(f"{k}: {v}" if v else f"== {k} ==" for k, v in self.rows))

    def export(self):
        if not self.path:
            return
        fn, _f = QFileDialog.getSaveFileName(self, _("Exportar metadatos"),
                                            os.path.join(self.main.other_pane().path, os.path.basename(self.path) + "_metadatos.txt"),
                                            _("Texto (*.txt)"))
        if fn:
            with open(fn, "w", encoding="utf-8") as f:
                f.write(_("Metadatos generados por {APP_NAME} — {perito}\n").format(APP_NAME=APP_NAME, perito=self.main.perito))
                f.write(_("Fecha: {v}\n\n").format(v=datetime.datetime.now().astimezone().strftime('%Y-%m-%d %H:%M:%S %z')))
                f.write("\n".join(f"{k}: {v}" if v else f"\n== {k} ==" for k, v in self.rows) + "\n")


class HashPanel(_PanelBase):
    def __init__(self, main):
        super().__init__(main)
        self.path = None
        self.worker = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        self.name = QLabel(_("Seleccione un archivo"))
        self.name.setWordWrap(True)
        lay.addWidget(self.name)
        opts = QHBoxLayout()
        self.cbs = {}
        for a, label in (("md5", "MD5"), ("sha1", "SHA-1"), ("sha256", "SHA-256")):
            cb = QCheckBox(label)
            cb.setChecked(True)
            self.cbs[a] = cb
            opts.addWidget(cb)
        opts.addStretch()
        lay.addLayout(opts)
        self.auto = QCheckBox(_("Calcular automáticamente al seleccionar"))
        self.auto.setToolTip(_("Solo archivos hasta el tamaño fijado en Preferencias"))
        self.auto.setChecked(True)
        lay.addWidget(self.auto)
        self.go = QPushButton(_("Calcular"))
        self.go.clicked.connect(lambda: self.calc(self.path))
        lay.addWidget(self.go)
        self.bar = QProgressBar_()
        lay.addWidget(self.bar)
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        f = QFormLayout()
        self.out = {}
        for a, label in (("md5", "MD5"), ("sha1", "SHA-1"), ("sha256", "SHA-256")):
            le = QLineEdit()
            le.setReadOnly(True)
            le.setFont(mono)
            self.out[a] = le
            f.addRow(label + ":", le)
        self.cmp = QLineEdit()
        self.cmp.setPlaceholderText(_("Pegue un hash para compararlo"))
        self.cmp.textChanged.connect(self._compare)
        f.addRow(_("Comparar:"), self.cmp)
        self.cmp_lbl = QLabel("")
        f.addRow("", self.cmp_lbl)
        lay.addLayout(f)
        b = QHBoxLayout()
        c = QPushButton(_("Copiar"))
        c.clicked.connect(self.copy)
        m = QPushButton(_("Certificación Digital Hash…"))
        m.setToolTip(_("Abrir la selección en Certificación Digital Hash (todas sus funciones y exportaciones)"))
        m.clicked.connect(self.main.hash_selected)
        b.addWidget(c)
        b.addWidget(m)
        lay.addLayout(b)
        lay.addStretch()

    def show_path(self, p):
        if p == self.path:
            return
        self.path = p
        self.token += 1
        if self.worker:
            self.worker.cancel()
        for le in self.out.values():
            le.clear()
        self.bar.setValue(0)
        self._compare()
        is_file = bool(p) and os.path.isfile(p) and not os.path.islink(p)
        self.go.setEnabled(is_file)
        if not p:
            self.name.setText(_("Seleccione un archivo"))
            return
        try:
            size = os.path.getsize(p) if is_file else 0
        except OSError:
            size = 0
        self.name.setText(f"<b>{html.escape(os.path.basename(p))}</b>  {human_size(size) if is_file else _('(no es un archivo)')}")
        if is_file and self.auto.isChecked() and size <= self.main.prefs["auto_hash_mb"] * CHUNK \
                and not self.main.preview_excluded(p):
            self.calc(p)

    def calc(self, p):
        if not p or not os.path.isfile(p):
            return
        algos = [a for a, cb in self.cbs.items() if cb.isChecked()]
        if not algos:
            return
        self.token += 1
        if self.worker:
            self.worker.cancel()
        for le in self.out.values():
            le.clear()
        self.worker = SingleHashWorker(self.token, p, algos)
        self.worker.progress.connect(lambda t, v: t == self.token and self.bar.setValue(v))
        self.worker.result.connect(self._done)
        self._track(self.worker)

    def _done(self, tok, res):
        if tok != self.token:
            return
        if "error" in res:
            self.name.setText(self.name.text() + _("<br><span style='color:red'>{v}</span>").format(v=html.escape(res['error'])))
            return
        self.bar.setValue(100)
        for a, v in res.items():
            self.out[a].setText(v)
            self.out[a].setCursorPosition(0)
        self._compare()

    def _compare(self, *a):
        t = self.cmp.text().strip().lower()
        if not t:
            self.cmp_lbl.setText("")
            return
        hit = [a.upper() for a, le in self.out.items() if le.text() and le.text().lower() == t]
        if hit:
            self.cmp_lbl.setText(_("<span style='color:#27ae60'><b>✔ Coincide ({v})</b></span>").format(v=hit[0]))
        elif any(le.text() for le in self.out.values()):
            self.cmp_lbl.setText(_("<span style='color:#c0392b'><b>✘ No coincide</b></span>"))
        else:
            self.cmp_lbl.setText(_("Calcule el hash para comparar"))

    def copy(self):
        if self.path:
            lines = [self.path] + [f"{a.upper()}: {le.text()}" for a, le in self.out.items() if le.text()]
            QApplication.clipboard().setText("\n".join(lines))


def QProgressBar_():
    from PyQt5.QtWidgets import QProgressBar
    b = QProgressBar()
    b.setRange(0, 100)
    b.setTextVisible(True)
    return b


class WrapCheck(QWidget):
    """Casilla cuyo texto se ajusta en varias líneas (los idiomas largos no cortan el diálogo)."""
    toggled = pyqtSignal(bool)

    def __init__(self, text, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.box = QCheckBox()
        self.label = QLabel(text)
        self.label.setWordWrap(True)
        self.label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        lay.addWidget(self.box, 0, Qt.AlignTop)
        lay.addWidget(self.label, 1)
        self.box.toggled.connect(self.toggled)
        self.label.mousePressEvent = lambda ev: self.box.toggle() if self.isEnabled() else None

    def isChecked(self):
        return self.box.isChecked()

    def setChecked(self, on):
        self.box.setChecked(on)

    def text(self):
        return self.label.text()

    def setText(self, text):
        self.label.setText(text)

    def setToolTip(self, tip):
        super().setToolTip(tip)
        self.box.setToolTip(tip)
        self.label.setToolTip(tip)


class PreferencesDialog(QDialog):
    def __init__(self, main):
        super().__init__(main)
        self.main = main
        p = main.prefs
        self.setWindowTitle(_("Preferencias"))
        self.setMinimumWidth(700)
        self.resize(900, 780)
        from PyQt5.QtWidgets import QScrollArea
        outer = QVBoxLayout(self)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        inner = QWidget()
        sc.setWidget(inner)
        outer.addWidget(sc, 1)
        lay = QVBoxLayout(inner)

        g0 = QGroupBox(_("Idioma") + " / Language")
        f0 = QFormLayout(g0)
        self.language = QComboBox()
        self.language.addItem(_("Automático (idioma del sistema)"), "auto")
        for code, (native, _base) in i18n.LANGUAGES.items():
            self.language.addItem(native, code)
        i = self.language.findData(main.settings.value("language", "auto") or "auto")
        self.language.setCurrentIndex(max(i, 0))
        f0.addRow(_("Idioma de la interfaz:"), self.language)
        lay.addWidget(g0)

        g1 = QGroupBox(_("Listas de archivos"))
        f1 = QFormLayout(g1)
        self.expandable = WrapCheck(_("Carpetas expandibles dentro de los paneles"))
        self.expandable.setChecked(p["expandable"])
        f1.addRow(self.expandable)
        self.expand_indent = QSpinBox()
        self.expand_indent.setRange(8, 60)
        self.expand_indent.setValue(p["expand_indent"])
        self.expand_indent.setSuffix(" px")
        f1.addRow(_("Sangría de carpetas expandibles:"), self.expand_indent)
        self.row_spacing = QComboBox()
        fill_combo(self.row_spacing, [N_("Compacto"), N_("Normal"), N_("Amplio")], p["row_spacing"])
        f1.addRow(_("Espaciado de filas:"), self.row_spacing)
        self.bold_links = WrapCheck(_("Mostrar enlaces simbólicos en negrita"))
        self.bold_links.setChecked(p["bold_links"])
        f1.addRow(self.bold_links)
        self.dim_hidden = WrapCheck(_("Atenuar archivos ocultos (los que empiezan con «.»)"))
        self.dim_hidden.setChecked(p["dim_hidden"])
        f1.addRow(self.dim_hidden)
        lay.addWidget(g1)

        g6 = QGroupBox(_("Favoritos"))
        f6 = QFormLayout(g6)
        self.fav_heart = QComboBox()
        fill_combo(self.fav_heart, FAV_HEART_MODES, p["fav_heart"])
        f6.addRow(_("Corazón ♡ junto a las carpetas:"), self.fav_heart)
        self.fav_click = WrapCheck(_("Abrir el favorito con un solo clic"))
        self.fav_click.setChecked(p["fav_click_opens"])
        f6.addRow(self.fav_click)
        f6.addRow(self._hint(_("Favoritos es un panel como los demás: ciérrelo con su ✕, muéstrelo con Ctrl+4 y arrástrelo "
                             "por su título para ponerlo arriba, abajo, a la izquierda, a la derecha o flotante. "
                             "Ver → Diseño de columnas → «Restablecer diseño actual» lo regresa a su lugar.")))
        lay.addWidget(g6)

        g2 = QGroupBox(_("Árbol de carpetas"))
        f2 = QFormLayout(g2)
        self.tree_indent = QSpinBox()
        self.tree_indent.setRange(8, 60)
        self.tree_indent.setValue(p["tree_indent"])
        self.tree_indent.setSuffix(" px")
        f2.addRow(_("Sangría:"), self.tree_indent)
        lay.addWidget(g2)

        g3 = QGroupBox(_("Visor y metadatos — lista de exclusión"))
        v3 = QVBoxLayout(g3)
        v3.addWidget(self._hint(_("Un patrón por línea. Se aplica al nombre o a la ruta completa "
                                "(ej. *.iso, *.E01, *.vmdk, /mnt/evidencia/*). Los archivos excluidos "
                                "no se leen en el visor, metadatos ni hash automático.")))
        self.excl = QPlainTextEdit("\n".join(p["exclusions"]))
        self.excl.setFixedHeight(100)
        v3.addWidget(self.excl)
        lay.addWidget(g3)

        g5 = QGroupBox(_("Unidades externas: memorias USB, CD/DVD, discos duros y tarjetas"))
        f5 = QFormLayout(g5)
        self.usb_detect = WrapCheck(_("Detectar unidades externas al conectarlas y abrirlas aquí"))
        self.usb_detect.setChecked(p["usb_detect"])
        f5.addRow(self.usb_detect)
        self.usb_target = QComboBox()
        fill_combo(self.usb_target, USB_TARGETS, p["usb_target"])
        f5.addRow(_("Abrir en (pestaña nueva):"), self.usb_target)
        self.usb_ask = WrapCheck(_("Preguntar qué hacer al conectar una unidad (solo lectura, lectura y escritura, extracción o copia forense)"))
        self.usb_ask.setChecked(p["usb_ask"])
        f5.addRow(self.usb_ask)
        f5.addRow(self._hint(_("Si no pregunta, la unidad se abre directamente en solo lectura en el panel elegido arriba.")))
        self.usb_protect = WrapCheck(_("Proteger la unidad como SOLO LECTURA (predeterminado)"))
        self.usb_protect.setChecked(p["usb_protect"])
        f5.addRow(self.usb_protect)
        f5.addRow(self._hint(_("Bloquea dentro de la aplicación cualquier escritura, borrado, renombrado o cambio de "
                             "permisos en la unidad. Copiar desde la unidad hacia otra carpeta sí se permite.")))
        self.usb_ro = WrapCheck(_("Montar en solo lectura a nivel sistema (evidencia)"))
        self.usb_ro.setChecked(p["usb_ro_mount"])
        f5.addRow(self.usb_ro)
        f5.addRow(self._hint(_("Monta la unidad con la opción «ro» del sistema, así ningún programa puede escribir en ella.")))
        self.usb_bg = WrapCheck(_("Vigilar en segundo plano (iniciar con la sesión)"))
        self.usb_bg.setToolTip(_("Así la aplicación se abre sola al conectar un USB aunque no la tenga abierta.\n"
                               "Queda un ícono en la bandeja; para cerrarla del todo use Archivo → Salir (Ctrl+Q)."))
        self.usb_bg.setChecked(p["usb_background"])
        f5.addRow(self.usb_bg)
        f5.addRow(self._hint(_("Se abre sola al conectar un USB aunque no tenga la ventana abierta. Al cerrar la ventana "
                             "sigue activa (ícono en la bandeja); para cerrarla por completo use Archivo → Salir.")))
        self.usb_nonaut = WrapCheck(_("No abrir también el explorador de Ubuntu"))
        self.usb_nonaut.setChecked(p["usb_no_nautilus"])
        f5.addRow(self.usb_nonaut)
        self.automount_lbl = QLabel()
        self.automount_lbl.setWordWrap(True)
        self.automount_lbl.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.MinimumExpanding)
        self.automount_btn = QPushButton()
        self.automount_btn.clicked.connect(self._toggle_automount)
        f5.addRow(self.automount_lbl)
        am = QHBoxLayout()
        am.addStretch()
        am.addWidget(self.automount_btn)
        f5.addRow(am)
        self._refresh_automount()
        lay.insertWidget(1, g5)
        g5.setVisible(not IS_WINDOWS)     # la protección de unidades en Windows llegará en la etapa 2

        g7 = QGroupBox(_("Adquisición forense y bitácoras"))
        f7 = QFormLayout(g7)
        self.log_general = WrapCheck(_("Registrar bitácora general de toda la actividad"))
        self.log_general.setChecked(p["log_general"])
        f7.addRow(self.log_general)
        f7.addRow(self._hint(_("La bitácora general registra navegación, apertura de archivos, copias, movimientos, "
                             "renombrados, eliminaciones, hashes, unidades conectadas y cambios de protección, con "
                             "fecha, hora y zona horaria. Al cerrarse se guarda su SHA-256.")))
        lr = QHBoxLayout()
        self.log_dir = QLineEdit(p["log_dir"])
        lb = QPushButton("…")
        lb.clicked.connect(lambda: self.log_dir.setText(QFileDialog.getExistingDirectory(self, _("Carpeta de bitácoras"),
                                                                                          self.log_dir.text()) or self.log_dir.text()))
        lr.addWidget(self.log_dir)
        lr.addWidget(lb)
        f7.addRow(_("Carpeta de bitácoras:"), lr)
        lay.insertWidget(2, g7)

        g4 = QGroupBox(_("Hash"))
        f4 = QFormLayout(g4)
        self.auto_mb = QSpinBox()
        self.auto_mb.setRange(0, 100000)
        self.auto_mb.setValue(p["auto_hash_mb"])
        self.auto_mb.setSuffix(" MB")
        f4.addRow(_("Cálculo automático hasta:"), self.auto_mb)
        lay.addWidget(g4)

        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        outer.addWidget(bb)

    @staticmethod
    def _hint(text):
        lab = QLabel(_("<small>{text}</small>").format(text=text))
        lab.setWordWrap(True)
        lab.setContentsMargins(22, 0, 0, 4)
        return lab

    def _refresh_automount(self):
        v = gsettings_get(MEDIA_SCHEMA, "automount")
        if v is None:
            self.automount_lbl.setText(_("<small>Automontaje del sistema: no disponible (no es GNOME).</small>"))
            self.automount_btn.hide()
            return
        on = v == "true"
        self.automount_lbl.setText(
            _("<small>Automontaje de Ubuntu: <b>") + (_("activado") if on else _("DESACTIVADO")) + "</b>. "
            + (_("Ubuntu monta el USB en lectura/escritura antes que esta aplicación; si eligió solo lectura "
               "a nivel sistema, la aplicación lo vuelve a montar enseguida. Para máxima garantía desactívelo: "
               "así la unidad solo se monta en solo lectura desde aquí.")
               if on else _("Las unidades no se montan solas; esta aplicación las monta (en solo lectura si así lo eligió)."))
            + "</small>")
        self.automount_btn.setText(_("Desactivar automontaje") if on else _("Reactivar automontaje"))

    def _toggle_automount(self):
        on = gsettings_get(MEDIA_SCHEMA, "automount") == "true"
        gsettings_set(MEDIA_SCHEMA, "automount", "false" if on else "true")
        self._refresh_automount()

    def _ok(self):
        p = self.main.prefs
        old_bg, old_nonaut = p["usb_background"], p["usb_no_nautilus"]
        p["usb_ask"] = self.usb_ask.isChecked()
        p["log_dir"] = self.log_dir.text().strip() or p["log_dir"]
        if self.log_general.isChecked() != p["log_general"]:
            self.main.set_general_log(self.log_general.isChecked())
        p["usb_detect"] = self.usb_detect.isChecked()
        p["usb_target"] = self.usb_target.currentData()
        p["usb_protect"] = self.usb_protect.isChecked()
        p["usb_ro_mount"] = self.usb_ro.isChecked()
        p["usb_background"] = self.usb_bg.isChecked()
        p["usb_no_nautilus"] = self.usb_nonaut.isChecked()
        if p["usb_background"] != old_bg:
            set_autostart(p["usb_background"])
        if p["usb_no_nautilus"] != old_nonaut:
            gsettings_set(MEDIA_SCHEMA, "automount-open", "false" if p["usb_no_nautilus"] else "true")
        self.main.apply_usb_prefs()
        p["expandable"] = self.expandable.isChecked()
        p["expand_indent"] = self.expand_indent.value()
        p["row_spacing"] = self.row_spacing.currentData()
        p["bold_links"] = self.bold_links.isChecked()
        p["dim_hidden"] = self.dim_hidden.isChecked()
        p["tree_indent"] = self.tree_indent.value()
        p["fav_heart"] = self.fav_heart.currentData()
        p["fav_click_opens"] = self.fav_click.isChecked()
        p["exclusions"] = [x.strip() for x in self.excl.toPlainText().splitlines() if x.strip()]
        p["auto_hash_mb"] = self.auto_mb.value()
        self.main.apply_prefs()
        lang = self.language.currentData()
        if lang != (self.main.settings.value("language", "auto") or "auto"):
            self.main.set_language(lang)
        self.accept()



# --------------------------------------------------------------------------------------
# Ventana principal
# --------------------------------------------------------------------------------------


class DrivesWidget(QWidget):
    """Panel «Unidades»: discos, memorias USB, CD/DVD y tarjetas siempre a la vista.
    Se actualiza solo al conectar, montar, desmontar o quitar una unidad."""

    def __init__(self, main):
        super().__init__()
        self.main = main
        self._sig = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(2)
        bar = QHBoxLayout()
        bar.setSpacing(2)
        self.info = QLabel()
        self.info.setStyleSheet("font-size: 11px;")
        lay.addWidget(self.info)
        self.lock_btn = QToolButton()
        self.lock_btn.setIcon(std_icon("lock"))
        self.lock_btn.setText(_("Bloquear"))
        self.lock_btn.setIconSize(QSize(18, 18))
        self.lock_btn.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.lock_btn.setAutoRaise(True)
        self.lock_btn.setEnabled(False)
        self.lock_btn.clicked.connect(self._toggle_lock)
        bar.addWidget(self.lock_btn)
        bar.addStretch(1)
        b = QToolButton()
        b.setIcon(std_icon("view-refresh"))
        b.setToolTip(_("Actualizar la lista de unidades"))
        b.setAutoRaise(True)
        b.clicked.connect(lambda: self.refresh(force=True))
        bar.addWidget(b)
        lay.addLayout(bar)
        self.list = QListWidget()
        self.list.setObjectName("lista_unidades")
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setTextElideMode(Qt.ElideRight)
        self.list.setIconSize(QSize(22, 22))
        self.list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self._menu)
        self.list.itemClicked.connect(self._clicked)
        self.list.itemActivated.connect(self._clicked)
        self.list.currentItemChanged.connect(lambda *_a: self._update_lock_btn())
        lay.addWidget(self.list, 1)
        self.timer = QTimer(self)
        self.timer.setInterval(3000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        for sig in (main.usb.inserted, main.usb.mounted, main.usb.removed, main.usb.gone):
            sig.connect(lambda *_: QTimer.singleShot(300, lambda: self.refresh(force=True)))
        self.refresh(force=True)

    # --- datos ---
    def entries(self):
        """Lista de unidades: dict(kind, label, detail, path, dev, tip, warn)."""
        out = []
        if IS_WINDOWS:
            for v in QStorageInfo.mountedVolumes():
                if not v.isValid() or not v.isReady():
                    continue
                root = QDir.toNativeSeparators(v.rootPath())
                name = v.displayName() if v.displayName() != v.rootPath() else _("Disco local")
                detail = _("Libre: {v} de {v2}").format(v=human_size(v.bytesAvailable()), v2=human_size(v.bytesTotal()))
                if v.isReadOnly():
                    detail += _(", SOLO LECTURA")
                out.append({"kind": "disk", "label": f"{name} ({root.rstrip(chr(92))})", "detail": detail,
                            "path": v.rootPath(), "dev": None, "tip": f"{root}\n{v.fileSystemType().data().decode(errors='replace')}",
                            "warn": False})
            return out
        mon = self.main.usb
        usb = mon.known if mon.timer.isActive() else (read_usb_devices() or {})
        for d in sorted(usb.values(), key=lambda x: x["path"]):
            mp = d["mountpoint"]
            name = d.get("label") or d.get("model") or os.path.basename(d["path"])
            bits = [d.get("kind", _("Unidad externa")), human_size(d["size"]), d["fstype"]]
            locked = None
            if not mp:
                bits.append(_("sin montar"))
            else:
                locked = self.main.usb_is_locked(d)
                bits.append(_("bloqueada") if locked else _("se puede escribir"))
                name = ("🔒 " if locked else "🔓 ") + name
            out.append({"kind": "usb", "label": name, "locked": locked, "detail": " · ".join(bits), "path": mp, "dev": d,
                        "tip": usb_label(d) + (f"\n{mp}" if mp else _("\nSin montar: clic para montarla y abrirla")),
                        "warn": bool(mp) and mp not in self.main.protected_roots and not mount_is_ro(mp)})
        seen = {d["mountpoint"] for d in usb.values()}
        for mp, dev, fs, ro in list_mounts():
            if mp in seen:
                continue
            try:
                cap = human_size(shutil.disk_usage(mp).total)
            except OSError:
                cap = "?"
            out.append({"kind": "disk", "label": os.path.basename(mp) or mp,
                        "detail": f"{cap} · {fs}" + (_(" · solo lectura") if ro else ""), "path": mp, "dev": None,
                        "tip": f"{mp}\n{dev}", "warn": False})
        out.append({"kind": "root", "label": _("Sistema  /"), "detail": _("Raíz del sistema"), "path": "/", "dev": None,
                    "tip": "/", "warn": False})
        return out

    def refresh(self, force=False):
        if not force and not self.isVisible():
            return
        ents = self.entries()
        sig = repr([(e["label"], e["detail"], e["path"]) for e in ents]) + repr(CURRENT_THEME["id"])
        if sig == self._sig and not force:
            return
        self._sig = sig
        cur = self.list.currentRow()
        self.list.clear()
        n_ext = 0
        for e in ents:
            icon = {"usb": "drive-removable-media", "disk": "drive-harddisk", "root": "drive-harddisk"}[e["kind"]]
            it = QListWidgetItem(std_icon(icon), f"{e['label']}\n{e['detail']}")
            it.setData(Qt.UserRole, e)
            it.setToolTip(e["tip"])
            if e["kind"] == "usb":
                n_ext += 1
                f = it.font()
                f.setBold(True)
                it.setFont(f)
                if not e["path"]:
                    it.setForeground(QColor(CURRENT_THEME["colors"]["hidden_text"]))
            self.list.addItem(it)
        if 0 <= cur < self.list.count():
            self.list.setCurrentRow(cur)
        self.info.setText(_("Unidades externas: {n}").format(n=n_ext) if not IS_WINDOWS
                          else _("Unidades: {n}").format(n=len(ents)))
        self._update_lock_btn()

    def _current_usb(self):
        it = self.list.currentItem()
        e = it.data(Qt.UserRole) if it else None
        return e if e and e["dev"] and e["path"] else None

    def _update_lock_btn(self):
        e = self._current_usb()
        self.lock_btn.setEnabled(bool(e))
        if not e:
            self.lock_btn.setIcon(std_icon("lock"))
            self.lock_btn.setText(_("Bloquear"))
            self.lock_btn.setToolTip(_("Elija una unidad externa para bloquearla o desbloquearla"))
        elif e["locked"]:
            self.lock_btn.setIcon(std_icon("lock-open"))
            self.lock_btn.setText(_("Desbloquear"))
            self.lock_btn.setToolTip(_("Permitir escribir en la unidad (se puede volver a bloquear cuando quiera)"))
        else:
            self.lock_btn.setIcon(temas.icon("lock", "#d63031"))
            self.lock_btn.setText(_("Bloquear"))
            self.lock_btn.setToolTip(_("Bloquear la unidad en solo lectura"))

    def _toggle_lock(self):
        e = self._current_usb()
        if e:
            self.main.usb_set_writable(e["dev"], bool(e["locked"]))

    # --- acciones ---
    def _clicked(self, it):
        e = it.data(Qt.UserRole) if it else None
        if not e or QApplication.mouseButtons() == Qt.RightButton:
            return
        if e["path"]:
            self.main.show_window()
            self.main.active.tab().navigate(e["path"])
            self.main.active.tab().view.setFocus()
        elif e["dev"] and e["dev"]["fstype"] not in UNMOUNTABLE_FS:
            box = QMessageBox(QMessageBox.Question, APP_NAME, _("La unidad no está montada:\n{u}\n\n¿Cómo desea abrirla?")
                              .format(u=usb_label(e["dev"])), QMessageBox.Cancel, self)
            b_ro = box.addButton(_("Solo lectura"), QMessageBox.AcceptRole)
            b_rw = box.addButton(_("Lectura y escritura"), QMessageBox.AcceptRole)
            box.setDefaultButton(b_ro)
            box.exec_()
            if box.clickedButton() in (b_ro, b_rw):
                self.main.usb_mount(e["dev"], writable=box.clickedButton() is b_rw)
                QTimer.singleShot(1500, lambda: self.refresh(force=True))

    def _menu(self, pos):
        it = self.list.itemAt(pos)
        e = it.data(Qt.UserRole) if it else None
        m = QMenu(self)
        if e and e["path"]:
            p = e["path"]
            m.addAction(_("Abrir en el panel activo")).triggered.connect(lambda: self._clicked(it))
            m.addAction(_("Abrir en una pestaña nueva")).triggered.connect(lambda: self.main.active.add_tab(p))
            m.addAction(_("Abrir en el otro panel")).triggered.connect(
                lambda: (self.main.other_pane().tab().navigate(p), self.main.set_active(self.main.other_pane())))
            m.addAction(_("Copiar ruta")).triggered.connect(lambda: QApplication.clipboard().setText(QDir.toNativeSeparators(p)))
            m.addAction(_("♥ Agregar a favoritos")).triggered.connect(lambda: self.main.add_favorite(p))
        if e and e["dev"]:
            m.addSeparator()
            self.main.fill_usb_menu(m, e["dev"])
        if m.actions():
            m.addSeparator()
        m.addAction(_("Actualizar")).triggered.connect(lambda: self.refresh(force=True))
        m.exec_(self.list.viewport().mapToGlobal(pos))


class ThemeEditor(QDialog):
    """Editor de un tema: nombre, claro/oscuro, colores y fuente de la lista de archivos."""

    def __init__(self, parent, theme):
        super().__init__(parent)
        self.setWindowTitle(_("Editar tema"))
        self.theme = json.loads(json.dumps(theme))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.name = QLineEdit(self.theme.get("name", ""))
        form.addRow(_("Nombre:"), self.name)
        self.author = QLineEdit(self.theme.get("author", ""))
        form.addRow(_("Autor:"), self.author)
        self.dark = QCheckBox(_("Tema oscuro (usa casillas y valores por omisión oscuros)"))
        self.dark.setChecked(bool(self.theme.get("dark")))
        form.addRow(self.dark)
        fl = QHBoxLayout()
        self.font_lbl = QLabel()
        self.font_btn = QPushButton(_("Elegir fuente…"))
        self.font_btn.clicked.connect(self._pick_font)
        self.font_clear = QPushButton(_("Usar la del sistema"))
        self.font_clear.clicked.connect(lambda: (self.theme.__setitem__("font", {}), self._show_font()))
        fl.addWidget(self.font_lbl, 1)
        fl.addWidget(self.font_btn)
        fl.addWidget(self.font_clear)
        form.addRow(_("Fuente de la lista:"), fl)
        lay.addLayout(form)
        self._show_font()
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.preview)
        self.table = QTableWidget(len(temas.ROLES), 2)
        self.table.setHorizontalHeaderLabels([_("Elemento"), _("Color")])
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        for r, (k, label) in enumerate(temas.ROLES):
            self.table.setItem(r, 0, QTableWidgetItem(_(label)))
            b = QPushButton()
            b.clicked.connect(lambda _, k=k: self._pick(k))
            self.table.setCellWidget(r, 1, b)
        self.table.setMinimumHeight(320)
        lay.addWidget(self.table, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.resize(560, 720)
        self._update()

    def _show_font(self):
        f = self.theme.get("font") or {}
        self.font_lbl.setText(f"{f['family']} {f['size']} pt" if f.get("family") else _("(la del sistema)"))

    def _pick_font(self):
        from PyQt5.QtWidgets import QFontDialog
        from PyQt5.QtGui import QFont
        f = self.theme.get("font") or {}
        cur = QFont(f["family"], int(f["size"])) if f.get("family") else QApplication.font()
        font, ok = QFontDialog.getFont(cur, self, _("Fuente de la lista de archivos"))
        if ok:
            self.theme["font"] = {"family": font.family(), "size": max(6, font.pointSize()), "bold": font.bold()}
            self._show_font()

    def _pick(self, key):
        from PyQt5.QtWidgets import QColorDialog
        c = QColorDialog.getColor(QColor(self.theme["colors"][key]), self, _("Elegir color"))
        if c.isValid():
            self.theme["colors"][key] = c.name()
            self._update()

    def _update(self):
        cols = self.theme["colors"]
        for r, (k, _l) in enumerate(temas.ROLES):
            b = self.table.cellWidget(r, 1)
            col = cols[k]
            fg = "#000000" if temas.luminance(col) > 0.35 else "#ffffff"
            b.setText(col)
            b.setStyleSheet(f"QPushButton {{ background: {col}; color: {fg}; border: 1px solid #888; border-radius: 4px; }}")
        self.preview.setPixmap(temas.preview_pixmap(self.result_theme(normalize=False), 300, 120))

    def result_theme(self, normalize=True):
        t = dict(self.theme)
        t["name"] = self.name.text().strip() or _("Tema sin nombre")
        t["author"] = self.author.text().strip()
        t["dark"] = self.dark.isChecked()
        return temas.normalize(t) if normalize else t


class ThemeManager(QDialog):
    """Administrador de temas: aplicar, crear, editar, importar (Directory Opus .dlt) y exportar."""

    def __init__(self, main):
        super().__init__(main)
        self.main = main
        self.setWindowTitle(_("Administrar temas"))
        lay = QHBoxLayout(self)
        self.list = QListWidget()
        self.list.setIconSize(QSize(220, 96))
        self.list.setSpacing(4)
        self.list.setWordWrap(True)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setMinimumWidth(470)
        self.list.currentItemChanged.connect(self._sel)
        self.list.itemDoubleClicked.connect(lambda *_: self.apply())
        lay.addWidget(self.list, 1)
        col = QVBoxLayout()
        self.btns = {}
        for key, text, icon, slot in (
                ("apply", _("Aplicar"), "check", self.apply),
                ("new", _("Duplicar y editar…"), "content-duplicate", self.duplicate),
                ("edit", _("Editar…"), "pencil", self.edit),
                ("delete", _("Eliminar"), "delete", self.delete),
                (None, None, None, None),
                ("import", _("Importar archivo…"), "download", self.import_file),
                ("url", _("Importar desde enlace…"), "link", self.import_link),
                ("export", _("Exportar…"), "upload", self.export),
                (None, None, None, None),
                ("web", _("Buscar temas en internet"), "web", self.browse)):
            if key is None:
                col.addSpacing(12)
                continue
            b = QPushButton(std_icon(icon), text)
            b.clicked.connect(slot)
            col.addWidget(b)
            self.btns[key] = b
        col.addStretch()
        self.note = QLabel(_("Los temas de Directory Opus (.dlt) se convierten "
                             "automáticamente: se toman sus colores y la fuente de la lista de archivos. "
                             "Los iconos y botones de Opus no se importan."))
        self.note.setWordWrap(True)
        self.note.setMaximumWidth(240)
        self.note.setStyleSheet("font-size: 11px;")
        col.addWidget(self.note)
        close = QPushButton(_("Cerrar"))
        close.clicked.connect(self.accept)
        col.addWidget(close)
        lay.addLayout(col)
        self.resize(780, 560)
        self.reload(self.main.theme)

    def reload(self, select=None):
        self.list.clear()
        items = [(temas.SYSTEM_ID, _("Sistema (claro u oscuro según el equipo)"), self.main.resolve_theme(temas.SYSTEM_ID), True)]
        items += [(t["id"], (_(t["name"]) if t.get("builtin") else t["name"]), t, t.get("builtin")) for t in temas.all_themes()]
        for tid, name, t, builtin in items:
            extra = [(_("incluido") if builtin else _("mío"))]
            if t.get("author") and not builtin:
                extra.append(t["author"])
            if tid == self.main.theme:
                extra.append(_("EN USO"))
            it = QListWidgetItem(QIcon(temas.preview_pixmap(t)), f"{name}\n" + " · ".join(extra))
            it.setData(Qt.UserRole, (tid, t, builtin))
            if t.get("notes"):
                it.setToolTip(t["notes"] + (f"\n{t['source']}" if t.get("source") else ""))
            self.list.addItem(it)
            if tid == select:
                self.list.setCurrentItem(it)
        if not self.list.currentItem() and self.list.count():
            self.list.setCurrentRow(0)

    def _cur(self):
        it = self.list.currentItem()
        return it.data(Qt.UserRole) if it else (None, None, True)

    def _sel(self, *_a):
        tid, t, builtin = self._cur()
        self.btns["edit"].setEnabled(bool(tid) and not builtin)
        self.btns["delete"].setEnabled(bool(tid) and not builtin)
        self.btns["export"].setEnabled(bool(tid))
        self.btns["new"].setEnabled(bool(tid))

    def apply(self):
        tid, t, _b = self._cur()
        if tid:
            self.main.apply_theme(tid)
            self.reload(tid)

    def duplicate(self):
        tid, t, _b = self._cur()
        if not t:
            return
        t = dict(t)
        t["name"] = _("Copia de {n}").format(n=_(t["name"]) if t.get("builtin") else t["name"])
        t["builtin"] = False
        dlg = ThemeEditor(self, t)
        if dlg.exec_() == QDialog.Accepted:
            new = temas.save_user_theme(dlg.result_theme())
            self.main.apply_theme(new)
            self.reload(new)

    def edit(self):
        tid, t, builtin = self._cur()
        if not t or builtin:
            return
        dlg = ThemeEditor(self, t)
        if dlg.exec_() == QDialog.Accepted:
            temas.save_user_theme(dlg.result_theme(), tid)
            if tid == self.main.theme:
                self.main.apply_theme(tid)
            self.reload(tid)

    def delete(self):
        tid, t, builtin = self._cur()
        if not t or builtin:
            return
        if QMessageBox.question(self, APP_NAME, _("¿Eliminar el tema «{n}»?").format(n=t["name"])) != QMessageBox.Yes:
            return
        temas.delete_user_theme(tid)
        if tid == self.main.theme:
            self.main.apply_theme(temas.SYSTEM_ID)
        self.reload(self.main.theme)

    def _imported(self, t):
        new = temas.save_user_theme(t)
        self.reload(new)
        if QMessageBox.question(self, APP_NAME, _("Tema «{n}» importado.\n{notes}\n\n¿Aplicarlo ahora?")
                                .format(n=t["name"], notes=t.get("notes", ""))) == QMessageBox.Yes:
            self.main.apply_theme(new)
            self.reload(new)

    def import_file(self):
        fn, _f = QFileDialog.getOpenFileName(self, _("Importar tema"), os.path.expanduser("~"),
                                             _("Temas (*.dlt *.hftema *.json);;Directory Opus (*.dlt);;HF File Explorer (*.hftema)"))
        if not fn:
            return
        try:
            self._imported(temas.import_file(fn))
        except (temas.ThemeError, OSError) as e:
            QMessageBox.warning(self, APP_NAME, str(e))

    def import_link(self):
        url, ok = QInputDialog.getText(self, _("Importar desde enlace"),
                                       _("Pegue el enlace directo al archivo del tema (.dlt de Directory Opus o .hftema).\n"
                                         "En resource.dopus.com: clic derecho sobre el archivo adjunto → Copiar enlace."))
        if not ok or not url.strip():
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            t = temas.import_url(url)
        except temas.ThemeError as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, APP_NAME, str(e))
            return
        QApplication.restoreOverrideCursor()
        self._imported(t)

    def export(self):
        tid, t, _b = self._cur()
        if not t:
            return
        name = _(t["name"]) if t.get("builtin") else t["name"]
        fn, _f = QFileDialog.getSaveFileName(self, _("Exportar tema"),
                                             os.path.join(os.path.expanduser("~"), temas.slug(name) + temas.EXT),
                                             _("Tema de HF File Explorer (*.hftema)"))
        if fn:
            if not fn.endswith(temas.EXT):
                fn += temas.EXT
            try:
                temas.export_theme(dict(t, name=name), fn)
            except OSError as e:
                QMessageBox.warning(self, APP_NAME, str(e))

    def browse(self):
        QDesktopServices.openUrl(QUrl(OPUS_THEMES_URL))
        QMessageBox.information(self, APP_NAME, _(
            "Se abrió la galería de temas de Directory Opus en el navegador.\n\n"
            "1. Abra el tema que le guste y descargue el archivo .dlt adjunto.\n"
            "2. Aquí, use «Importar archivo…» y elija el .dlt descargado\n"
            "   (o copie el enlace del archivo y use «Importar desde enlace…»).\n\n"
            "El tema queda guardado en su lista de temas."))


class SpeedGraph(QWidget):
    """Gráfica de la velocidad de copia: el fondo se va llenando con el avance total
    y la línea muestra los MB/s de cada momento (como en el Explorador de Windows)."""

    def __init__(self):
        super().__init__()
        self.samples = []      # (fracción del total, bytes/s)
        self.frac = 0.0
        self.setMinimumHeight(110)

    def add(self, frac, speed):
        self.frac = max(0.0, min(1.0, frac))
        self.samples.append((self.frac, max(0.0, speed)))
        self.update()

    def paintEvent(self, e):
        c = CURRENT_THEME["colors"]
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width() - 1, self.height() - 1
        p.fillRect(0, 0, w + 1, h + 1, QColor(c["base"]))
        acc = QColor(c["accent"])
        done = QColor(acc)
        done.setAlpha(45)
        p.fillRect(0, 0, int(w * self.frac), h + 1, done)
        grid = QColor(c["border"])
        grid.setAlpha(90)
        p.setPen(grid)
        for i in range(1, 4):
            p.drawLine(0, int(h * i / 4), w, int(h * i / 4))
        if self.samples:
            top = max(s for _f, s in self.samples) * 1.15 or 1
            path = QPainterPath()
            path.moveTo(0, h)
            for f, s in self.samples:
                path.lineTo(w * f, h - (h - 4) * s / top)
            path.lineTo(w * self.samples[-1][0], h)
            path.closeSubpath()
            fill = QColor(acc)
            fill.setAlpha(110)
            p.fillPath(path, fill)
            pen = QPen(acc)
            pen.setWidthF(1.8)
            p.setPen(pen)
            pts = [(w * f, h - (h - 4) * s / top) for f, s in self.samples]
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                p.drawLine(QPointF(x1, y1), QPointF(x2, y2))
            p.setPen(QColor(c["file_text"]))
            f = p.font()
            f.setBold(True)
            p.setFont(f)
            p.drawText(QRectF(6, 4, w - 12, 20), Qt.AlignRight | Qt.AlignTop,
                       _("Velocidad: {v}/s").format(v=human_size(self.samples[-1][1])))
        p.setPen(QColor(c["border"]))
        p.drawRect(0, 0, w, h)
        p.end()


class OpProgressDialog(QDialog):
    """Ventana de progreso de copiar, mover, papelera y eliminar: gráfica de velocidad,
    avance total y del archivo, tiempo restante, aviso si la unidad no responde y la
    lista de archivos con su estado."""

    STATES = {"pendiente": ("", N_("Pendiente")), "copiando": ("▶", N_("Copiando…")), "listo": ("✓", N_("Listo")),
              "error": ("✗", N_("Error")), "omitido": ("–", N_("Omitido (ya existía)")), "cancelado": ("✗", N_("Cancelado"))}

    def __init__(self, parent, worker, op, title, dest):
        super().__init__(parent)
        self.w, self.op = worker, op
        self.setWindowTitle(APP_NAME)
        self.setWindowModality(Qt.WindowModal)
        self.setMinimumWidth(680)
        lay = QVBoxLayout(self)
        head = QLabel(f"<b>{html.escape(title)}</b>" + (f"<br>→ {html.escape(dest)}" if dest else ""))
        head.setTextInteractionFlags(Qt.TextSelectableByMouse)
        head.setWordWrap(True)
        lay.addWidget(head)
        self.graph = SpeedGraph()
        lay.addWidget(self.graph)
        self.total_bar = QProgressBar()
        self.total_bar.setRange(0, 1000)
        self.total_bar.setFormat("%p %")
        lay.addWidget(self.total_bar)
        self.info = QLabel(" ")
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        self.file_lbl = QLabel(" ")
        self.file_lbl.setTextFormat(Qt.PlainText)
        lay.addWidget(self.file_lbl)
        self.file_bar = QProgressBar()
        self.file_bar.setRange(0, 1000)
        self.file_bar.setFormat("%p %")
        self.file_bar.setMaximumHeight(16)
        lay.addWidget(self.file_bar)
        self.warn = QLabel()
        self.warn.setWordWrap(True)
        self.warn.setStyleSheet("color: #d63031; font-weight: bold;")
        self.warn.hide()
        lay.addWidget(self.warn)
        self.toggle = QPushButton(_("Ocultar archivos"))
        self.toggle.setCheckable(True)
        self.toggle.toggled.connect(self._toggle_list)
        self.list = QTreeWidget()
        self.list.setColumnCount(3)
        self.list.setHeaderLabels([_("Archivo"), _("Tamaño"), _("Estado")])
        self.list.setRootIsDecorated(False)
        self.list.setUniformRowHeights(True)
        self.list.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.list.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.list.header().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.list.setMinimumHeight(170)
        lay.addWidget(self.list, 1)
        bottom = QHBoxLayout()
        self.counts = QLabel()
        bottom.addWidget(self.toggle)
        bottom.addWidget(self.counts, 1)
        self.close_when_done = QCheckBox(_("Cerrar al terminar"))
        self.close_when_done.setChecked(True)
        bottom.addWidget(self.close_when_done)
        self.cancel_btn = QPushButton(_("Cancelar"))
        self.cancel_btn.clicked.connect(self._cancel)
        bottom.addWidget(self.cancel_btn)
        lay.addLayout(bottom)
        self.rows, self.n_done, self.n_err = {}, 0, 0
        self.finished_ok = False
        if op not in ("copy", "move"):
            for wd in (self.graph, self.file_lbl, self.file_bar, self.list, self.toggle, self.counts):
                wd.hide()
            self.setMinimumWidth(560)
        worker.planned.connect(self._plan)
        worker.file_state.connect(self._state)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(500)
        self.resize(760, 560 if op in ("copy", "move") else 180)

    def _toggle_list(self, hidden):
        self.list.setVisible(not hidden)
        self.toggle.setText(_("Mostrar archivos") if hidden else _("Ocultar archivos"))
        self.adjustSize()

    def _plan(self, plan):
        self.list.setUpdatesEnabled(False)
        base = os.path.commonpath([p for p, _s in plan]) if len(plan) > 1 else os.path.dirname(plan[0][0]) if plan else ""
        if base and not os.path.isdir(base):
            base = os.path.dirname(base)
        base = os.path.dirname(base) if len(plan) > 1 and base in [p for p, _s in plan] else base
        for p, size in plan:
            rel = os.path.relpath(p, base) if base else p
            it = QTreeWidgetItem([rel, human_size(size), _("Pendiente")])
            it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            it.setToolTip(0, p)
            self.list.addTopLevelItem(it)
            self.rows[p] = it
        self.list.setUpdatesEnabled(True)
        self._update_counts()

    def _state(self, path, state):
        it = self.rows.get(path)
        sym, label = self.STATES.get(state, ("", state))
        if it is not None:
            it.setText(2, f"{sym} {_(label)}".strip())
            col = {"listo": "#2e9d57", "error": "#d63031", "cancelado": "#d63031",
                   "copiando": CURRENT_THEME["colors"]["accent"]}.get(state)
            if col:
                it.setForeground(2, QColor(col))
            if state == "copiando":
                self.list.scrollToItem(it)
                self.list.setCurrentItem(it)
        if state in ("listo", "omitido"):
            self.n_done += 1
        elif state in ("error", "cancelado"):
            self.n_err += 1
        self._update_counts()

    def _update_counts(self):
        n = self.w.files_total or len(self.rows)
        txt = _("{a} de {n} archivos listos").format(a=self.n_done, n=n)
        if self.n_err:
            txt += " · " + _("{e} con error").format(e=self.n_err)
        self.counts.setText(txt)

    def _tick(self):
        w = self.w
        if not w.isRunning():
            return
        now = time.monotonic()
        frac = min(1.0, w.done_bytes / w.total) if w.total else 0
        self.total_bar.setValue(int(frac * 1000))
        if self.op not in ("copy", "move"):
            self.info.setText(os.path.basename(w.cur_item) if getattr(w, "cur_item", "") else " ")
            return
        el = max(0.5, now - w.started)
        avg = w.done_bytes / el
        prev = getattr(self, "_prev", None)
        inst = (w.done_bytes - prev[1]) / max(0.1, now - prev[0]) if prev else avg
        self._prev = (now, w.done_bytes)
        self.graph.add(frac, inst)
        left = (w.total - w.done_bytes) / avg if avg > 1 else 0
        mins, secs = divmod(int(left), 60)
        hrs, mins = divmod(mins, 60)
        t = f"{hrs} h {mins:02d} min" if hrs else (f"{mins} min {secs:02d} s" if mins else f"{secs} s")
        self.info.setText(_("Total: {a} de {b} · promedio {v}/s · faltan ~{t}").format(
            a=human_size(w.done_bytes), b=human_size(w.total), v=human_size(avg), t=t))
        if w.cur:
            tail = f"  ({human_size(w.cur_done)} / {human_size(w.cur_size)})"
            fm = self.file_lbl.fontMetrics()
            head = _("Archivo {i} de {n}: {f}").format(i=w.file_no, n=w.files_total, f=os.path.basename(w.cur))
            room = max(80, self.file_lbl.width() - fm.horizontalAdvance(tail) - 8)
            self.file_lbl.setText(fm.elidedText(head, Qt.ElideMiddle, room) + tail)
            self.file_lbl.setToolTip(w.cur)
            self.file_bar.setValue(int(w.cur_done * 1000 / w.cur_size) if w.cur_size else 1000)
        idle = now - w.last_activity
        if idle > 15 and w.cur:
            self.warn.setText(_("⚠ La unidad no responde desde hace {s} s: puede estar dañada, lenta o con la conexión "
                                "USB floja. Puede seguir esperando o cancelar.").format(s=int(idle)))
            self.warn.show()
        else:
            self.warn.hide()

    def finish(self, errors):
        self.timer.stop()
        self._tick_final()
        self.cancel_btn.setText(_("Cerrar"))
        try:
            self.cancel_btn.clicked.disconnect()
        except TypeError:
            pass
        self.cancel_btn.clicked.connect(self.accept)
        self.finished_ok = True
        if self.close_when_done.isChecked() or self.op not in ("copy", "move"):
            self.accept()

    def _tick_final(self):
        self.total_bar.setValue(1000)
        self.file_bar.setValue(1000)
        self.warn.hide()
        if self.op in ("copy", "move"):
            el = max(0.5, time.monotonic() - self.w.started)
            self.info.setText(_("Terminado: {a} en {t} s · promedio {v}/s").format(
                a=human_size(self.w.done_bytes), t=int(el), v=human_size(self.w.done_bytes / el)))

    def _cancel(self):
        if self.w.isRunning():
            self.w.cancel()
            self.cancel_btn.setEnabled(False)
            self.cancel_btn.setText(_("Cancelando…"))
            if time.monotonic() - self.w.last_activity > 15:
                self.warn.setText(_("Se cancelará en cuanto la unidad responda."))
                self.warn.show()

    def reject(self):
        if self.w.isRunning():
            self._cancel()
            return
        super().reject()

    def closeEvent(self, e):
        if self.w.isRunning():
            self._cancel()
            e.ignore()
            return
        super().closeEvent(e)


class DockTitle(QWidget):
    """Barra de título de los paneles acoplables con botones grandes y fáciles de ver
    (los de Qt son diminutos): soltar/acoplar y cerrar."""

    def __init__(self, dock):
        super().__init__(dock)
        self.dock = dock
        self.setObjectName("titulo_panel")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 3, 3, 3)
        lay.setSpacing(2)
        self.label = QLabel(dock.windowTitle())
        f = self.label.font()
        f.setBold(True)
        self.label.setFont(f)
        lay.addWidget(self.label, 1)
        self.float_btn = QToolButton()
        self.float_btn.setIcon(std_icon("window-float"))
        self.float_btn.setToolTip(_("Separar o volver a acoplar este panel"))
        self.float_btn.clicked.connect(lambda: dock.setFloating(not dock.isFloating()))
        self.close_btn = QToolButton()
        self.close_btn.setObjectName("cerrar_panel")
        self.close_btn.setIcon(std_icon("window-close"))
        self.close_btn.setToolTip(_("Cerrar este panel (se vuelve a mostrar en Ver → Paneles)"))
        self.close_btn.clicked.connect(dock.close)
        for b in (self.float_btn, self.close_btn):
            b.setIconSize(QSize(18, 18))
            b.setFixedSize(28, 26)
            b.setAutoRaise(True)
            lay.addWidget(b)
        dock.windowTitleChanged.connect(self.label.setText)
        dock.featuresChanged.connect(self._features)
        self._features(dock.features())

    def _features(self, f):
        self.float_btn.setVisible(bool(f & QDockWidget.DockWidgetFloatable))
        self.close_btn.setVisible(bool(f & QDockWidget.DockWidgetClosable))

    def mouseDoubleClickEvent(self, e):
        if self.dock.features() & QDockWidget.DockWidgetFloatable:
            self.dock.setFloating(not self.dock.isFloating())


class MainWindow(QMainWindow):
    _default_style = "Fusion"
    favoritesChanged = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.settings = QSettings("HectorFuentes", "ExploradorDual")
        self.show_hidden = self.settings.value("show_hidden", False, type=bool)
        self.favorites = self.settings.value("favorites", [], type=list) or []
        try:
            self.fav_names = json.loads(self.settings.value("fav_names", "{}") or "{}")
        except ValueError:
            self.fav_names = {}
        self._fav_set = set(self.favorites)
        self.perito = self.settings.value("perito", PERITO_DEFAULT)
        self.theme = self.settings.value("theme", "Sistema")
        self.layout_name = self.settings.value("layout", "tres_der")
        self.prefs = dict(DEFAULT_PREFS)
        for k, v in DEFAULT_PREFS.items():
            t = type(v)
            self.prefs[k] = self.settings.value(f"pref_{k}", v, type=t) if t is not list else \
                (self.settings.value(f"pref_{k}", v, type=list) or [])
        self.prefs["usb_target"] = USB_TARGET_OLD.get(self.prefs["usb_target"], self.prefs["usb_target"])
        FSModel.bold_links = self.prefs["bold_links"]
        FSModel.dim_hidden = self.prefs["dim_hidden"]
        self.undo_renames = []
        self.workers = []
        self.dialogs = []
        self.protected_roots = set()
        self.remounting = set()
        self.live_mode = {}          # partición -> "rw" | "ro": lo que el usuario eligió con Bloquear/Desbloquear
        self.awaiting = {}           # disco -> [eventos de montaje pendientes mientras se pregunta]
        self.disk_choice = {}        # disco -> "lectura" | "escritura" | "extraccion" | "copia" | "ignorar"
        self.imaging_disks = set()
        self.device_logs = {}        # disco -> AuditLog
        self.general_log = None
        self.tool_name = f"{APP_NAME} {APP_VERSION}"
        if not self.prefs["log_dir"]:
            from forense_adquisicion import default_log_dir
            self.prefs["log_dir"] = default_log_dir()
        self.cmd_workers = []
        self.quitting = False
        self.tray = None
        self._tray_hint_shown = False
        self.usb = UsbMonitor(self)
        if self.prefs["usb_protect"]:
            for d in self.usb.known.values():
                if d["mountpoint"]:
                    self.protected_roots.add(d["mountpoint"])
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(app_icon())
        self.resize(1500, 860)
        # Sin widget central: TODOS los paneles son acoplables y se pueden mover a cualquier lado
        self.setDockOptions(QMainWindow.AnimatedDocks | QMainWindow.AllowNestedDocks |
                            QMainWindow.AllowTabbedDocks | QMainWindow.GroupedDragging)
        self.setDockNestingEnabled(True)
        self.setTabPosition(Qt.AllDockWidgetAreas, QTabWidget.North)

        self.left = FilePane(self, "izquierdo")
        self.right = FilePane(self, "derecho")
        self.panes = [self.left, self.right]
        self.active = self.left
        self.left_dock = self._pane_dock("pane1_dock", _("Panel 1"), self.left)
        self.right_dock = self._pane_dock("pane2_dock", _("Panel 2"), self.right)

        # Árbol de carpetas
        self.tree_model = QFileSystemModel(self)
        self.tree_model.setRootPath(QDir.rootPath())
        self.tree_model.setFilter(QDir.AllDirs | QDir.NoDotAndDotDot)
        self.tree = HeartTree()
        self.tree.heart_init(self, lambda idx: os.path.normpath(self.tree_model.filePath(idx)) if idx.isValid() else None)
        self.tree.setModel(self.tree_model)
        for c in (1, 2, 3):
            self.tree.hideColumn(c)
        self.tree.setHeaderHidden(True)
        self.tree.setObjectName("arbol_carpetas")
        self.tree.setIndentation(self.prefs["tree_indent"])
        self.tree.setMinimumSize(150, 100)
        self.tree.clicked.connect(lambda i: self.active.tab().navigate(self.tree_model.filePath(i)))
        self.tree_dock = QDockWidget(_("Carpetas"), self)
        self.tree_dock.setObjectName("tree_dock")
        self.tree_dock.setWidget(self.tree)
        self.addDockWidget(Qt.LeftDockWidgetArea, self.tree_dock)

        # Paneles de herramientas (tercera columna)
        self.preview = PreviewWidget(self)
        self.props_panel = PropsPanel(self)
        self.meta_panel = MetaPanel(self)
        self.hash_panel = HashPanel(self)
        self.preview_dock = self._make_dock("visor_dock", _("Visor"), self.preview, 220, 150)
        self.props_dock = self._make_dock("props_dock", _("Propiedades"), self.props_panel, 220, 110)
        self.meta_dock = self._make_dock("meta_dock", _("Metadatos"), self.meta_panel, 220, 110)
        self.hash_dock = self._make_dock("hash_dock", _("Hash"), self.hash_panel, 220, 120)
        self.tool_docks = [self.preview_dock, self.props_dock, self.meta_dock, self.hash_dock]
        self.fav_panel = FavoritesWidget(self)
        self.fav_dock = QDockWidget(_("Favoritos"), self)
        self.fav_dock.setObjectName("fav_dock2")
        self.fav_dock.setWidget(self.fav_panel)
        self.fav_dock.setAllowedAreas(Qt.AllDockWidgetAreas)
        self.tree_dock.setAllowedAreas(Qt.AllDockWidgetAreas)
        self.fav_panel.setMinimumSize(150, 80)
        self.drives_panel = DrivesWidget(self)
        self.drives_panel.setMinimumSize(150, 80)
        self.drives_dock = QDockWidget(_("Unidades"), self)
        self.drives_dock.setObjectName("drives_dock")
        self.drives_dock.setWidget(self.drives_panel)
        self.drives_dock.visibilityChanged.connect(lambda v: v and self.drives_panel.refresh(force=True))
        self.all_docks = [self.drives_dock, self.fav_dock, self.tree_dock, self.left_dock, self.right_dock] + self.tool_docks
        for dk in self.all_docks:
            dk.setTitleBarWidget(DockTitle(dk))
        for d in self.all_docks:
            d.setAllowedAreas(Qt.AllDockWidgetAreas)
        self._sel_timer = QTimer(self)
        self._sel_timer.setSingleShot(True)
        self._sel_timer.setInterval(150)
        self._sel_timer.timeout.connect(self._update_panels)
        QApplication.clipboard().dataChanged.connect(self._clipboard_changed)

        self._build_actions()
        self._build_fkey_toolbar()
        self._build_shield()
        if IS_WINDOWS:
            self._windows_limits()
        self.set_docks_locked(self.settings.value("docks_locked", False, type=bool))
        self._restore()
        self.set_active(self.left)
        self.apply_theme(self.theme)
        self._clipboard_changed()
        self.usb.inserted.connect(self.on_usb_inserted)
        self.usb.mounted.connect(self.on_usb_mounted)
        self.usb.removed.connect(self.on_usb_removed)
        self.usb.gone.connect(self.on_device_gone)
        self.apply_usb_prefs()
        self.apply_log_prefs()
        migrated = False
        for old in ("explorador-dual", "explorador-forense"):   # nombres anteriores del programa
            old_auto = os.path.expanduser(f"~/.config/autostart/{old}.desktop")
            if os.path.exists(old_auto):
                try:
                    os.remove(old_auto)
                    migrated = True
                except OSError:
                    pass
        if migrated and self.prefs["usb_background"]:
            set_autostart(True)

    def _pane_dock(self, name, title, pane):
        d = QDockWidget(title, self)
        d.setObjectName(name)
        d.setWidget(pane)
        self.addDockWidget(Qt.LeftDockWidgetArea, d)
        d.visibilityChanged.connect(lambda v, p=pane: self._pane_visibility(p, v))
        return d

    def dock_of(self, pane):
        return self.left_dock if pane is self.left else self.right_dock

    def _pane_visibility(self, pane, visible):
        if getattr(self, "_arranging", False):
            return
        if not visible and pane is self.active and self.dock_of(pane).isHidden():
            o = self.other_pane(pane)
            if self.dock_of(o).isVisible():
                self.set_active(o)

    def update_pane_title(self, pane):
        d = getattr(self, "left_dock" if pane is self.left else "right_dock", None)
        if not d or not pane.tabs.count():
            return
        n = 1 if pane is self.left else 2
        name = os.path.basename(pane.path.rstrip(os.sep)) or os.sep
        mark = "▶ " if pane is self.active else ""
        lock = " 🔒" if pane.is_protected_view() else ""
        d.setWindowTitle(_("{mark}Panel {n} — {name}{lock}").format(mark=mark, n=n, name=name, lock=lock))

    def _make_dock(self, name, title, widget, minw, minh):
        d = QDockWidget(title, self)
        d.setObjectName(name)
        from PyQt5.QtWidgets import QScrollArea
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setWidget(widget)
        sc.setMinimumSize(minw, minh)
        d.setWidget(sc)
        d.setFeatures(QDockWidget.DockWidgetClosable | QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        self.addDockWidget(Qt.RightDockWidgetArea, d)
        d.visibilityChanged.connect(lambda v: v and self._sel_timer.start())
        return d

    # ---------------- diseños ----------------
    LAYOUTS = [("dos", _("2 columnas: dos paneles de archivos")),
               ("tres_der", _("3 columnas: dos paneles + herramientas a la derecha")),
               ("tres_izq", _("3 columnas: herramientas a la izquierda + dos paneles")),
               ("uno_herr", _("2 columnas: un panel + herramientas")),
               ("vertical", _("Paneles arriba/abajo + herramientas a la derecha"))]

    def apply_layout(self, name):
        """Acomoda todos los paneles según un diseño predefinido (luego se pueden mover libremente)."""
        if name not in dict(self.LAYOUTS):
            name = "tres_der"
        self.layout_name = name
        for a in self.layout_group.actions():
            a.setChecked(a.data() == name)
        self._arranging = True
        keep_active = self.active
        fav, tree, p1, p2 = self.fav_dock, self.tree_dock, self.left_dock, self.right_dock
        drv = self.drives_dock
        v, props, meta, hsh = self.tool_docks
        cols = {"tres_der": [drv, p1, p2, v], "tres_izq": [drv, v, p1, p2], "dos": [drv, p1, p2, v],
                "uno_herr": [drv, p1, v, p2], "vertical": [drv, p1, v]}[name]
        for d in self.all_docks:
            d.setFloating(False)
            self.removeDockWidget(d)
        self.addDockWidget(Qt.LeftDockWidgetArea, cols[0])
        for a, b in zip(cols, cols[1:]):
            self.splitDockWidget(a, b, Qt.Horizontal)
        self.splitDockWidget(drv, fav, Qt.Vertical)
        self.splitDockWidget(fav, tree, Qt.Vertical)
        if name == "vertical":
            self.splitDockWidget(p1, p2, Qt.Vertical)
        self.splitDockWidget(v, props, Qt.Vertical)
        self.splitDockWidget(props, hsh, Qt.Vertical)
        self.tabifyDockWidget(props, meta)
        for d in self.all_docks:
            d.show()
        props.raise_()
        if name == "dos":
            for d in self.tool_docks:
                d.hide()
        self._arranging = False
        if name == "uno_herr":
            p2.hide()
            keep_active = self.left
        if keep_active is not self.active:
            self.set_active(keep_active)
        QTimer.singleShot(0, lambda: self._size_layout(name))
        QTimer.singleShot(250, lambda: self._size_layout(name))
        self._sel_timer.start()

    def _size_layout(self, name):
        W = max(self.width(), 900)
        fav, p1, p2, v = self.drives_dock, self.left_dock, self.right_dock, self.preview_dock
        side, tools = 230, (0 if name == "dos" else 360)
        panes = [p1] if name in ("uno_herr", "vertical") else [p1, p2]
        rest = max(280, (W - side - tools - 12 * (len(panes) + 2)) // len(panes))
        docks = [fav] + panes + ([v] if tools else [])
        sizes = [side] + [rest] * len(panes) + ([tools] if tools else [])
        self.resizeDocks(docks, sizes, Qt.Horizontal)
        self.resizeDocks([self.drives_dock, self.fav_dock, self.tree_dock], [190, 160, 450], Qt.Vertical)
        if tools:
            H = max(self.height(), 600)
            self.resizeDocks([v, self.props_dock, self.hash_dock],
                             [int(H * 0.36), int(H * 0.40), int(H * 0.24)], Qt.Vertical)
        if name == "vertical":
            self.resizeDocks([p1, p2], [400, 400], Qt.Vertical)

    def set_docks_locked(self, locked):
        """Bloquear evita mover paneles por accidente (se pueden seguir cerrando y reabriendo)."""
        self.docks_locked = locked
        feats = QDockWidget.DockWidgetClosable if locked else (
            QDockWidget.DockWidgetClosable | QDockWidget.DockWidgetMovable | QDockWidget.DockWidgetFloatable)
        for d in self.all_docks:
            d.setFeatures(feats)
        if hasattr(self, "fkey_bar"):
            self.fkey_bar.setMovable(not locked)
        a = self.acts.get("lock_docks") if hasattr(self, "acts") else None
        if a and a.isChecked() != locked:
            a.setChecked(locked)
        self.settings.setValue("docks_locked", locked)

    def show_all_docks(self):
        for d in self.all_docks:
            d.show()

    def save_named_layout(self):
        name, ok = QInputDialog.getText(self, _("Guardar diseño"), _("Nombre del diseño:"), text=_("Mi diseño"))
        name = name.strip().replace("/", "-")
        if ok and name:
            self.settings.setValue(f"layouts/{name}", self.saveState())
            self.settings.setValue(f"layouts_geom/{name}", self.saveGeometry())
            self.statusBar().showMessage(_("Diseño guardado: {name}").format(name=name), 4000)

    def load_named_layout(self, name):
        st = self.settings.value(f"layouts/{name}")
        if st:
            g = self.settings.value(f"layouts_geom/{name}")
            if g and not self.isMaximized():
                self.restoreGeometry(g)
            self.restoreState(st)
            self.statusBar().showMessage(_("Diseño cargado: {name}").format(name=name), 4000)

    def delete_named_layout(self, name):
        if QMessageBox.question(self, APP_NAME, _("¿Eliminar el diseño «{name}»?").format(name=name)) == QMessageBox.Yes:
            self.settings.remove(f"layouts/{name}")
            self.settings.remove(f"layouts_geom/{name}")

    def _fill_saved_layouts(self, m):
        m.clear()
        self.settings.beginGroup("layouts")
        names = sorted(self.settings.childKeys())
        self.settings.endGroup()
        m.addAction(_("Guardar diseño actual…")).triggered.connect(self.save_named_layout)
        if names:
            m.addSeparator()
            for n in names:
                m.addAction(n).triggered.connect(lambda _, n=n: self.load_named_layout(n))
            m.addSeparator()
            dm = m.addMenu(_("Eliminar diseño"))
            for n in names:
                dm.addAction(n).triggered.connect(lambda _, n=n: self.delete_named_layout(n))

    # ---------------- construcción ----------------
    def _build_fkey_toolbar(self):
        tb = QToolBar(_("Teclas de función"))
        tb.setObjectName("fkeys")
        tb.setToolButtonStyle(Qt.ToolButtonTextOnly)
        keys = [(_("F2 Renombrar"), self.rename), (_("F3 Visor"), lambda: self.preview_dock.setVisible(not self.preview_dock.isVisible())),
                (_("F4 Permisos"), lambda: self.edit_permissions()), (_("F5 Copiar"), self.copy_other),
                (_("F6 Mover"), self.move_other), (_("F7 Nueva carpeta"), self.new_folder),
                (_("F8 Eliminar"), self.delete_trash), (_("F9 Terminal"), self.terminal_here),
                (_("F10 Hash"), self.hash_selected)]
        for text, slot in keys:
            a = tb.addAction(text)
            a.triggered.connect(lambda _, s=slot: s())
        for b in tb.findChildren(QToolButton):
            b.setFocusPolicy(Qt.NoFocus)
        self.addToolBar(Qt.BottomToolBarArea, tb)
        self.fkey_bar = tb
        self.acts["fkeys"] = tb.toggleViewAction()
        self.acts["fkeys"].setText(_("Barra de teclas de función"))
        self.view_menu.addAction(self.acts["fkeys"])

    def _act(self, menu, text, slot, shortcut=None, icon=None, checkable=False, checked=False):
        a = QAction(text, self)
        if shortcut:
            if isinstance(shortcut, (list, tuple)):
                a.setShortcuts([QKeySequence(s) for s in shortcut])
            else:
                a.setShortcut(QKeySequence(shortcut))
        if icon:
            a.setIcon(icon)
        if checkable:
            a.setCheckable(True)
            a.setChecked(checked)
            a.toggled.connect(slot)
        else:
            a.triggered.connect(lambda *_: slot())
        if menu is not None:
            menu.addAction(a)
        return a

    def _brand(self):
        """Icono y nombre del programa a la izquierda de los menús (aspecto común de la familia)."""
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(8, 3, 0, 3)
        lay.setSpacing(5)
        ic = QLabel()
        ic.setPixmap(app_icon().pixmap(22, 22))
        self.brand_lbl = QLabel()
        self.brand_lbl.setObjectName("marca")
        self.brand_lbl.setTextFormat(Qt.RichText)
        lay.addWidget(ic)
        lay.addWidget(self.brand_lbl)
        return w

    def _build_actions(self):
        S = QStyle
        mb = self.menuBar()
        mb.setCornerWidget(self._brand(), Qt.TopLeftCorner)
        A = self.acts = {}

        m = mb.addMenu(_("&Archivo"))
        A["new_tab"] = self._act(m, _("Nueva pestaña"), lambda: self.active.add_tab(self.active.path), "Ctrl+T", std_icon("tab-new", S.SP_FileDialogNewFolder))
        A["close_tab"] = self._act(m, _("Cerrar pestaña"), lambda: self.active.close_tab(), "Ctrl+W")
        m.addSeparator()
        A["new_folder"] = self._act(m, _("Nueva carpeta…"), self.new_folder, "F7", std_icon("folder-new", S.SP_FileDialogNewFolder))
        A["new_file"] = self._act(m, _("Nuevo archivo vacío…"), self.new_file, "Shift+F4", std_icon("document-new", S.SP_FileIcon))
        A["open"] = self._act(m, _("Abrir"), self.open_selected)
        A["terminal"] = self._act(m, _("Abrir terminal aquí"), self.terminal_here, "F9", std_icon("utilities-terminal", S.SP_ComputerIcon))
        m.addSeparator()
        self._act(m, _("Salir"), self.quit_app, "Ctrl+Q")

        m = mb.addMenu(_("&Editar"))
        A["copy_clip"] = self._act(m, _("Copiar"), lambda: self.clip(False), "Ctrl+C", std_icon("edit-copy", S.SP_DialogSaveButton))
        A["cut_clip"] = self._act(m, _("Cortar"), lambda: self.clip(True), "Ctrl+X", std_icon("edit-cut", S.SP_DialogDiscardButton))
        A["paste_clip"] = self._act(m, _("Pegar"), self.paste, "Ctrl+V", std_icon("edit-paste", S.SP_DialogOpenButton))
        A["copy_path"] = self._act(m, _("Copiar ruta completa"), self.copy_path, "Ctrl+Shift+C")
        A["undo"] = self._act(m, _("Deshacer último renombrado"), self.undo_rename, "Ctrl+Z")
        m.addSeparator()
        self._act(m, _("Seleccionar todo"), lambda: self.active.tab().view.selectAll(), "Ctrl+A")
        self._act(m, _("Invertir selección"), self.invert_selection, "Ctrl+I")
        self._act(m, _("Seleccionar por patrón…"), self.select_pattern, "Ctrl++")
        self._act(m, _("Deseleccionar todo"), lambda: self.active.tab().view.clearSelection(), "Ctrl+Shift+A")
        m.addSeparator()
        self._act(m, _("Ir a ruta…"), lambda: (self.active.path_edit.setFocus(), self.active.path_edit.selectAll()), "Ctrl+L")

        m = mb.addMenu(_("&Operaciones"))
        A["copy"] = self._act(m, _("Copiar al otro panel"), self.copy_other, "F5", std_icon("edit-copy", S.SP_ArrowRight))
        A["copy_v"] = self._act(m, _("Copia verificada con hash (SHA-256)"), lambda: self.copy_other(verify=True), "Shift+F5")
        A["move"] = self._act(m, _("Mover al otro panel"), self.move_other, "F6", std_icon("go-next", S.SP_ArrowForward))
        A["rename"] = self._act(m, _("Renombrar…"), self.rename, "F2")
        A["batch"] = self._act(m, _("Renombrado masivo…"), self.batch_rename, "Ctrl+M")
        m.addSeparator()
        A["trash"] = self._act(m, _("Enviar a la papelera"), self.delete_trash, ["Del", "F8"], std_icon("user-trash", S.SP_TrashIcon))
        A["delete"] = self._act(m, _("Eliminar permanentemente…"), self.delete_perm, "Shift+Del")
        m.addSeparator()
        A["perms"] = self._act(m, _("Permisos y propietario…"), lambda: self.edit_permissions(), "F4", std_icon("document-properties", S.SP_FileDialogDetailedView))
        A["props"] = self._act(m, _("Propiedades y metadatos…"), self.properties, "Alt+Return", std_icon("document-properties", S.SP_FileDialogInfoView))

        m = mb.addMenu(_("&Herramientas forenses"))
        A["hash"] = self._act(m, _("Certificación Digital Hash (hash de la selección)…"), self.hash_selected, ["F10", "Ctrl+Shift+H"], std_icon("security-high", S.SP_DialogApplyButton))
        self._act(m, _("Certificación Digital Hash (ventana vacía)"), lambda: self.open_cdh())
        A["hash"].setIconText(_("Certificación Digital Hash"))
        A["listing"] = self._act(m, _("Exportar listado de la carpeta (CSV / HTML)…"), self.export_listing, "Ctrl+E")
        A["search"] = self._act(m, _("Buscar archivos…"), self.search, "Ctrl+F", std_icon("edit-find", S.SP_FileDialogContentsView))
        A["compare"] = self._act(m, _("Comparar paneles (resaltar diferencias)"), self.compare, "Ctrl+K")
        A["lock"] = self._act(m, _("Proteger panel activo (solo lectura)"), self.toggle_lock, "Ctrl+Shift+L")
        m.addSeparator()
        A["imaging"] = self._act(m, _("Copia forense bit a bit (imagen o clon)…"), lambda: self.open_imaging(), "Ctrl+Shift+I")
        A["extraction"] = self._act(m, _("Extracción forense de archivos…"), lambda: self.open_extraction(), "Ctrl+Shift+E")
        A["entrega"] = self._act(m, _("Copia de entrega a USB con cadena de custodia…"), lambda: self.open_entrega(), "Ctrl+Shift+U")
        m.addSeparator()
        A["pkg_new"] = self._act(m, _("Crear paquete para HexaForensic o BioClave…"), self.create_package, "Ctrl+Shift+P")
        self._act(m, _("Abrir paquete .hfx…"), lambda: self.open_package())
        m.addSeparator()
        A["log_general"] = self._act(m, _("Registrar bitácora general de actividad"), self.set_general_log,
                                     checkable=True, checked=self.prefs["log_general"])
        self._act(m, _("Abrir la carpeta de bitácoras y actas"), self.open_log_dir)
        m.addSeparator()
        self._act(m, _("Datos del perito para reportes…"), self.set_perito)

        m = mb.addMenu(_("&Ver"))
        self.view_menu = m
        A["hidden"] = self._act(m, _("Mostrar archivos ocultos"), self.set_hidden, "Ctrl+H", checkable=True, checked=self.show_hidden)
        A["flat"] = self._act(m, _("Incluir subcarpetas (todos los archivos en una lista)"), lambda: self.active.flat_btn.toggle(), "Ctrl+Shift+F")
        A["tree"] = self.tree_dock.toggleViewAction()
        A["tree"].setText(_("Árbol de carpetas"))
        A["tree"].setShortcut(QKeySequence("Ctrl+Shift+T"))
        m.addAction(A["tree"])
        pm = m.addMenu(_("Paneles"))
        for dock, key, sc in ((self.left_dock, "pane1_p", None), (self.right_dock, "pane2_p", None),
                              (self.preview_dock, "preview", "F3"), (self.props_dock, "props_p", "Ctrl+1"),
                              (self.meta_dock, "meta_p", "Ctrl+2"), (self.hash_dock, "hash_p", "Ctrl+3"),
                              (self.fav_dock, "fav_p", "Ctrl+4"), (self.drives_dock, "drives_p", "Ctrl+5")):
            A[key] = dock.toggleViewAction()
            if key in ("pane1_p", "pane2_p"):
                A[key].setText(_("Panel de archivos ") + ("1" if key == "pane1_p" else "2"))
            if sc:
                A[key].setShortcut(QKeySequence(sc))
            pm.addAction(A[key])
        pm.addSeparator()
        self._act(pm, _("Mostrar todos los paneles"), self.show_all_docks, "Ctrl+Shift+9")
        lm = m.addMenu(_("Diseño de columnas"))
        self.layout_group = QActionGroup(self)
        for key, label in self.LAYOUTS:
            a = QAction(label, self, checkable=True)
            a.setData(key)
            a.triggered.connect(lambda _, k=key: self.apply_layout(k))
            self.layout_group.addAction(a)
            lm.addAction(a)
        lm.addSeparator()
        self._act(lm, _("Restablecer diseño actual"), lambda: self.apply_layout(self.layout_name), "Ctrl+Shift+0")
        sm = lm.addMenu(_("Mis diseños guardados"))
        sm.aboutToShow.connect(lambda sm=sm: self._fill_saved_layouts(sm))
        lm.addSeparator()
        A["lock_docks"] = self._act(lm, _("Bloquear posición de los paneles"), self.set_docks_locked,
                                    checkable=True, checked=self.settings.value("docks_locked", False, type=bool))
        m.addSeparator()
        A["refresh"] = self._act(m, _("Actualizar"), lambda: self.active.tab().refresh(), "Ctrl+R", std_icon("view-refresh", S.SP_BrowserReload))
        self._act(m, _("Intercambiar paneles"), self.swap_panes, "Ctrl+U")
        self._act(m, _("Igualar: el otro panel muestra esta carpeta"), lambda: self.other_pane().tab().navigate(self.active.path), "Ctrl+=")
        self._act(m, _("Cambiar de panel"), self.switch_pane)
        self._act(m, _("Atrás"), lambda: self.active.tab().go_back(), "Alt+Left")
        self._act(m, _("Adelante"), lambda: self.active.tab().go_forward(), "Alt+Right")
        self._act(m, _("Subir"), lambda: self.active.tab().go_up(), "Alt+Up")
        m.addSeparator()
        self.theme_menu = m.addMenu(std_icon("palette"), _("Tema"))
        self.theme_group = QActionGroup(self)
        self._fill_theme_menu()
        lm = m.addMenu("🌐 " + _("Idioma") + " / Language")
        lg = QActionGroup(self)
        cur = self.settings.value("language", "auto") or "auto"
        for code, label in [("auto", _("Automático (idioma del sistema)"))] + \
                [(k, v[0]) for k, v in i18n.LANGUAGES.items()]:
            a = QAction(label, self, checkable=True)
            a.setChecked(code == cur)
            a.triggered.connect(lambda _, c=code: self.set_language(c))
            lg.addAction(a)
            lm.addAction(a)
        m.addSeparator()
        self._act(m, _("Preferencias…"), lambda: PreferencesDialog(self).exec_(), "Ctrl+,")

        self.fav_menu = mb.addMenu(_("&Favoritos"))
        self.fav_menu.aboutToShow.connect(self._fill_favorites)
        self.drives_menu = mb.addMenu(_("&Unidades"))
        self.drives_menu.aboutToShow.connect(self._fill_drives)
        A["fav_add"] = self._act(None, _("Agregar / quitar de favoritos"), self.toggle_favorite_selection, "Ctrl+D")
        self.addAction(A["fav_add"])

        m = mb.addMenu(_("A&yuda"))
        self._act(m, _("Atajos de teclado"), self.show_shortcuts, "F1")
        self._act(m, _("Manual en línea (wiki)"), lambda: QDesktopServices.openUrl(QUrl(APP_REPO + "/wiki")))
        m.addSeparator()
        self._act(m, _("Buscar actualizaciones"), lambda: QDesktopServices.openUrl(QUrl(APP_REPO + "/releases/latest")))
        self._act(m, _("Reportar un error o sugerir una mejora"),
                  lambda: QDesktopServices.openUrl(QUrl(APP_REPO + "/issues/new/choose")))
        self._act(m, _("Página del proyecto en GitHub"), lambda: QDesktopServices.openUrl(QUrl(APP_REPO)))
        m.addSeparator()
        self._act(m, _("Acerca de"), self.about)

        for k, short in (("new_tab", _("Pestaña")), ("new_folder", _("Carpeta")), ("copy", _("Copiar")), ("move", _("Mover")),
                         ("trash", _("Papelera")), ("perms", _("Permisos")), ("props", _("Propiedades")),
                         ("hash", _("Cert. Digital Hash")), ("search", _("Buscar")), ("terminal", _("Terminal")),
                         ("refresh", _("Actualizar"))):
            A[k].setIconText(short)
        tb = QToolBar(_("Herramientas"))
        tb.setObjectName("toolbar")
        tb.setIconSize(QSize(20, 20))
        tb.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        for k in ("new_tab", "new_folder", None, "copy", "move", "trash", None, "perms", "props", "hash", "search", None, "terminal", "refresh"):
            if k is None:
                tb.addSeparator()
            else:
                tb.addAction(A[k])
        tb.addSeparator()
        dm = QMenu(self)
        dm.aboutToShow.connect(lambda: self._fill_drives(dm))
        db = QToolButton()
        db.setIcon(std_icon("drive-removable-media"))
        db.setText(_("Unidades"))
        db.setToolTip(_("Unidades: discos, memorias USB, CD/DVD y tarjetas conectados (Ctrl+5 muestra el panel)"))
        db.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        db.setPopupMode(QToolButton.InstantPopup)
        db.setMenu(dm)
        tb.addWidget(db)
        self.addToolBar(tb)

    # ---------------- estado / panel activo ----------------
    def set_active(self, pane):
        self.active = pane
        self.update_active_style()
        self.pane_path_changed(pane)
        self.selection_changed(pane)
        if hasattr(self, "acts"):
            self.acts["lock"].setText((_("Desproteger") if pane.locked else _("Proteger")) + _(" panel activo (solo lectura)"))

    def update_active_style(self):
        for p in self.panes:
            p.set_active_style(p is self.active)
            self.update_pane_title(p)

    def other_pane(self, pane=None):
        pane = pane or self.active
        return self.right if pane is self.left else self.left

    def switch_pane(self):
        o = self.other_pane()
        if not self.dock_of(o).isVisible():
            return
        o.tab().view.setFocus()
        self.set_active(o)

    def _ensure_other_visible(self):
        o = self.other_pane()
        d = self.dock_of(o)
        if not d.isVisible():
            d.show()
            d.raise_()
        return o

    def pane_path_changed(self, pane):
        if pane is not self.active:
            return
        p = pane.path
        self.statusBar().showMessage(p)
        if self.tree_dock.isVisible():
            idx = self.tree_model.index(p)
            if idx.isValid():
                self.tree.setCurrentIndex(idx)
                self.tree.scrollTo(idx)

    def selection_changed(self, pane):
        if pane is self.active:
            self._sel_timer.start()

    def _update_panels(self):
        t = self.active.tab()
        if not t:
            return
        sel = t.selected_paths()
        cur = t.path_of(t.view.currentIndex())
        focus = cur if cur and (not sel or cur in sel) else (sel[0] if sel else None)
        if self.preview_dock.isVisible():
            self.preview.show_path(focus)
        if self.props_dock.isVisible():
            self.props_panel.show_paths(sel, None if sel else (focus or t.path))
        if self.meta_dock.isVisible():
            self.meta_panel.show_path(focus)
        if self.hash_dock.isVisible():
            self.hash_panel.show_path(focus)
        w = getattr(self, "cdh_window", None)
        if w is not None and w.isVisible() and getattr(self, "cdh_follow", False):
            w.sync_paths(sel, subfolders=w.opts.dragdrop_subfolders)

    def preview_excluded(self, p):
        name = os.path.basename(p).lower()
        for pat in self.prefs["exclusions"]:
            pl = pat.lower()
            if fnmatch.fnmatch(name, pl) or fnmatch.fnmatch(p.lower(), pl):
                return True
        return False

    def step_file(self, d, only_images):
        t = self.active.tab()
        v = t.view
        m = v.model()
        cur = v.currentIndex()
        parent = cur.parent() if cur.isValid() else v.rootIndex()
        row = cur.row() if cur.isValid() else -1
        n = m.rowCount(parent)
        r = row + d
        while 0 <= r < n:
            idx = m.index(r, 0, parent)
            p = t.path_of(idx)
            if p and os.path.isfile(p) and (not only_images or QImageReader(p).canRead()):
                v.setCurrentIndex(idx)
                v.scrollTo(idx)
                return
            r += d

    def _clipboard_changed(self):
        md = QApplication.clipboard().mimeData()
        ok = bool(md) and (md.hasUrls() or md.hasFormat("x-special/gnome-copied-files"))
        if hasattr(self, "acts"):
            self.acts["paste_clip"].setEnabled(ok)

    def apply_prefs(self):
        self.tree.viewport().update()
        FSModel.bold_links = self.prefs["bold_links"]
        FSModel.dim_hidden = self.prefs["dim_hidden"]
        self.tree.setIndentation(self.prefs["tree_indent"])
        for p in self.panes:
            for t in p.tab_list():
                t.apply_prefs(self.prefs)
                if t.flat:
                    t.refresh()
        self.preview.current = None
        self.meta_panel.path = None
        self._sel_timer.start()

    def undo_rename(self):
        if not self.undo_renames:
            self.statusBar().showMessage(_("No hay renombrados para deshacer"), 3000)
            return
        pairs = self.undo_renames.pop()
        if any(self.protected(new) for new, old in pairs):
            QMessageBox.warning(self, APP_NAME, _("No se puede deshacer: la ubicación está protegida."))
            self.undo_renames.append(pairs)
            return
        errors = []
        temps = []
        for i, (new, old) in enumerate(pairs):
            tmp = os.path.join(os.path.dirname(new), f".__deshacer_{os.getpid()}_{i}")
            try:
                os.rename(new, tmp)
                temps.append((tmp, old))
            except OSError as e:
                errors.append(f"{new}: {e.strerror}")
        for tmp, old in temps:
            try:
                if os.path.lexists(old):
                    raise OSError(0, _("ya existe un elemento con el nombre original"))
                os.rename(tmp, old)
            except OSError as e:
                errors.append(f"{old}: {e.strerror}")
        if errors:
            QMessageBox.warning(self, APP_NAME, _("Deshacer terminó con errores:\n") + "\n".join(errors[:20]))
        else:
            self.statusBar().showMessage(_("Renombrado deshecho ({n} elemento/s)").format(n=len(pairs)), 4000)
            if len(pairs) == 1 and not self.active.tab().flat:
                self.active.tab().select_name(os.path.basename(pairs[0][1]))

    def sel(self):
        return self.active.tab().current_or_selected()

    # ---------------- protección ----------------
    def toggle_lock(self):
        self.active._lock_clicked(not self.active.is_protected_view())
        self.set_active(self.active)

    def usb_device_for(self, path):
        """Partición externa (USB, disco, tarjeta) montada que contiene path, o None."""
        if IS_WINDOWS or not path:
            return None
        devs = self.usb.known if self.usb.timer.isActive() else (read_usb_devices() or {})
        best = None
        for d in devs.values():
            mp = d.get("mountpoint")
            if mp and is_under(path, mp) and (best is None or len(mp) > len(best["mountpoint"])):
                best = d
        return best

    def usb_is_locked(self, d):
        mp = d.get("mountpoint")
        return bool(mp) and (mp in self.protected_roots or mount_is_ro(mp))

    def usb_set_writable(self, d, writable):
        """Desbloquea (permite escribir) o bloquea (solo lectura) una unidad externa en vivo.
        Quita o pone la protección del programa y siempre desmonta la unidad y la vuelve a montar
        en lectura/escritura o en solo lectura a nivel sistema."""
        mp = d.get("mountpoint")
        if not mp or d["path"] in self.remounting:
            self.refresh_locks()
            return
        self.live_mode[d["path"]] = "rw" if writable else "ro"
        if writable:
            self.protected_roots.discard(mp)
        else:
            self.protected_roots.add(mp)
        for p in self.panes:
            if p.tabs.count() and is_under(p.tab().path, mp):
                p.locked = False
        self.audit((_("Desbloqueó la unidad (escritura permitida): {v}") if writable
                    else _("Bloqueó la unidad (solo lectura): {v}")).format(v=usb_label(d)), mp)
        if shutil.which("udisksctl") and d["fstype"] not in UNMOUNTABLE_FS:
            self.remounting.add(d["path"])
            self.statusBar().showMessage((_("Desbloqueando {v}…") if writable else _("Bloqueando {v}…")).format(v=usb_label(d)))
            opt = "rw" if writable else "ro"
            self._run_cmd([["udisksctl", "unmount", "-b", d["path"]],
                           ["udisksctl", "mount", "-b", d["path"], "-o", opt]], d,
                          lambda dd, rc, out, mp=mp, w=writable: self._live_done(dd, rc, out, mp, w))
        else:
            self._live_finish(d, mp, writable)

    def _live_done(self, d, rc, out, old_mp, writable):
        cur = (read_usb_devices() or {}).get(d["path"])
        if rc != 0 and writable and cur and not cur.get("mountpoint"):
            # Se desmontó pero no se pudo montar para escribir: se deja como estaba, en solo lectura
            self._run_cmd([["udisksctl", "mount", "-b", d["path"], "-o", "ro"]], d,
                          lambda dd, rc2, out2: self._live_result(dd, rc2, out if rc2 == 0 else out + "\n" + out2,
                                                                  old_mp, writable))
            return
        self._live_result(d, rc, out, old_mp, writable)

    def _live_result(self, d, rc, out, old_mp, writable):
        self.remounting.discard(d["path"])
        cur = (read_usb_devices() or {}).get(d["path"]) or d
        if d["path"] in self.usb.known:
            self.usb.known[d["path"]] = cur      # sin esperar a la siguiente revisión
        mp = cur.get("mountpoint") or old_mp
        if rc == 0 and writable and mount_is_ro(mp):
            self.live_mode[d["path"]] = "ro"
            self.protected_roots.add(mp)
            QMessageBox.warning(self, APP_NAME, _(
                "El sistema solo permitió montar la unidad en SOLO LECTURA:\n{v}\n\nCausas habituales: la unidad tiene "
                "puesto el seguro contra escritura, es un CD/DVD, su sistema de archivos tiene errores o Windows no se "
                "apagó por completo (inicio rápido).").format(v=usb_label(cur)))
        elif rc == 0 and writable and not os.access(mp, os.W_OK):
            QMessageBox.warning(self, APP_NAME, _(
                "La unidad quedó montada en lectura y escritura, pero su carpeta principal pertenece a otro usuario "
                "y no permite escribir:\n{mp}\n\nCambie los permisos o el propietario de la carpeta.").format(mp=mp))
        if rc != 0:
            if writable and cur.get("mountpoint") and not mount_is_ro(mp):
                pass        # estaba ocupada y no se desmontó, pero ya admitía escritura: basta con quitar la protección
            elif writable:
                QMessageBox.warning(self, APP_NAME, _(
                    "No se pudo volver a montar la unidad para escribir:\n{out}\n\n"
                    "Cierre los archivos abiertos de la unidad (otros programas o terminales) y vuelva a intentarlo.").format(out=out))
                if mount_is_ro(mp):
                    self.live_mode[d["path"]] = "ro"
                    self.protected_roots.add(mp)
            else:
                self.notify(_("Unidad bloqueada"), _("{v}\nNo se pudo volver a montar en solo lectura ({out}); "
                                                     "queda bloqueada por el programa.").format(v=usb_label(d), out=out), warn=True)
        if mp != old_mp:
            if old_mp in self.protected_roots:
                self.protected_roots.discard(old_mp)
                self.protected_roots.add(mp)
        self._live_finish(cur, mp, writable, old_mp)

    def _live_finish(self, d, mp, writable, old_mp=None):
        old_mp = old_mp or mp
        for p in self.panes:
            for t in p.tab_list():
                if is_under(t.path, old_mp):
                    new = mp + t.path[len(old_mp):]
                    if not os.path.isdir(new):
                        new = mp if os.path.isdir(mp) else os.path.expanduser("~")
                    t.navigate(new, record=False)
                    t.refresh()        # al desmontar, la lista de archivos quedó vacía
        self.refresh_locks()
        if hasattr(self, "drives_panel"):
            self.drives_panel.refresh(force=True)
        ok = not self.usb_is_locked(dict(d, mountpoint=mp))
        if writable and ok:
            self.statusBar().showMessage(_("🔓 Unidad desbloqueada: ya puede escribir en {v}").format(v=usb_label(d)), 8000)
        elif not writable:
            self.statusBar().showMessage(_("🔒 Unidad bloqueada (solo lectura): {v}").format(v=usb_label(d)), 8000)

    def usb_root_for(self, path):
        for r in self.protected_roots:
            if path and is_under(path, r):
                return r
        return None

    def refresh_locks(self):
        self.update_shield()
        for p in self.panes:
            for t in p.tab_list():
                p.retitle_tab(t)
            p.refresh_lock()
        if hasattr(self, "acts"):
            self.set_active(self.active)

    # ---------------- escudo de protección de unidades ----------------
    def _windows_limits(self):
        """En Windows, por ahora, las funciones que dependen de Linux quedan desactivadas."""
        tip = _("Disponible por ahora solo en Linux; llegará a Windows en una próxima versión.")
        for key in ("perms", "imaging", "extraction"):
            a = self.acts.get(key)
            if a:
                a.setEnabled(False)
                a.setToolTip(tip)
                a.setStatusTip(tip)

    def _build_shield(self):
        self.shield_menu = QMenu(self)
        self.shield_menu.aboutToShow.connect(self._fill_shield_menu)
        self.shield_btn = QToolButton()
        self.shield_btn.setPopupMode(QToolButton.InstantPopup)
        self.shield_btn.setMenu(self.shield_menu)
        self.shield_btn.setAutoRaise(True)
        self.shield_tb = QToolButton()
        family = QLabel("Hexa Forensic Framework")
        family.setObjectName("familia")
        self.statusBar().addPermanentWidget(family)
        if IS_WINDOWS:      # la protección de unidades llegará a Windows en la etapa 2
            self.update_shield()
            return
        self.statusBar().addPermanentWidget(self.shield_btn)
        self.shield_tb.setPopupMode(QToolButton.InstantPopup)
        self.shield_tb.setMenu(self.shield_menu)
        self.shield_tb.setToolButtonStyle(Qt.ToolButtonTextOnly)
        tb = self.findChild(QToolBar, "toolbar")
        if tb:
            tb.addSeparator()
            tb.addWidget(self.shield_tb)
        self.update_shield()

    def update_shield(self):
        if not hasattr(self, "shield_btn"):
            return
        on = self.prefs["usb_protect"] and self.prefs["usb_detect"]
        n = len([r for r in self.protected_roots if os.path.isdir(r)])
        if on:
            text = _("🛡 Protección de unidades: ACTIVA") + (f" ({n})" if n else "")
            style = "QToolButton { color: %s; font-weight: bold; }" % ("#4ade80" if getattr(self, "dark", False) else "#166534")
        else:
            text = _("⚠ Protección de unidades: DESACTIVADA")
            style = "QToolButton { color: %s; font-weight: bold; }" % ("#fb923c" if getattr(self, "dark", False) else "#b45309")
        tip = (_("Protección de unidades externas (memorias USB, CD/DVD, discos duros externos y tarjetas).\n")
               + (_("Al conectar una unidad se abre en solo lectura: no se puede escribir, borrar, mover, "
                  "renombrar ni cambiar permisos dentro de ella desde esta aplicación.\n")
                  if on else _("Las unidades nuevas NO se protegen al conectarlas.\n"))
               + (_("Unidades protegidas ahora: {n}\n").format(n=n) if n else "")
               + (_("Montaje en solo lectura a nivel sistema: ") + (_("sí") if self.prefs["usb_ro_mount"] else _("no")) + "\n")
               + _("Clic para ver cómo funciona, activarla o desactivarla."))
        for b, t in ((self.shield_btn, text), (self.shield_tb, _("🛡 Protección") if on else _("⚠ Sin protección"))):
            b.setText(t)
            b.setStyleSheet(style)
            b.setToolTip(tip)

    def _fill_shield_menu(self):
        m = self.shield_menu
        m.clear()
        head = m.addAction(_("Protección de unidades externas (USB, CD/DVD, discos)"))
        head.setEnabled(False)
        m.addSeparator()
        a = m.addAction(_("Proteger automáticamente al conectar (solo lectura)"))
        a.setCheckable(True)
        a.setChecked(self.prefs["usb_protect"])
        a.toggled.connect(self.set_auto_protect)
        b = m.addAction(_("Además montar en solo lectura a nivel sistema"))
        b.setCheckable(True)
        b.setChecked(self.prefs["usb_ro_mount"])
        b.toggled.connect(lambda v: (self.prefs.__setitem__("usb_ro_mount", v), self.update_shield()))
        c = m.addAction(_("Detectar unidades al conectarlas"))
        c.setCheckable(True)
        c.setChecked(self.prefs["usb_detect"])
        c.toggled.connect(lambda v: (self.prefs.__setitem__("usb_detect", v), self.apply_usb_prefs()))
        m.addSeparator()
        m.addAction(_("Proteger ahora todas las unidades conectadas")).triggered.connect(self.protect_all_now)
        m.addAction(_("Quitar la protección de todas las unidades conectadas…")).triggered.connect(self.unprotect_all_now)
        m.addSeparator()
        m.addAction(_("¿Cómo funciona y cómo desactivarla?")).triggered.connect(self.shield_help)
        m.addAction(_("Preferencias de unidades…")).triggered.connect(lambda: PreferencesDialog(self).exec_())

    def set_auto_protect(self, on):
        self.audit(_("Protección automática de unidades: se solicitó ACTIVAR") if on else _("Protección automática de unidades: se solicitó DESACTIVAR"))
        if not on:
            r = QMessageBox.warning(
                self, APP_NAME,
                _("Si desactiva la protección automática, las unidades que conecte (USB, CD/DVD, discos) se "
                "abrirán SIN protección y podrá escribir, borrar o modificar archivos en ellas.\n\n"
                "Con evidencia original esto puede alterar fechas y contenido.\n\n¿Desactivarla de todos modos?"),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if r != QMessageBox.Yes:
                self.update_shield()
                return
        self.prefs["usb_protect"] = on
        self.settings.setValue("pref_usb_protect", on)
        self.update_shield()
        self.statusBar().showMessage(_("Protección automática de unidades ACTIVADA") if on else _("Protección automática de unidades DESACTIVADA"), 6000)

    def protect_all_now(self):
        n = 0
        for d in (read_usb_devices() or {}).values():
            if d["mountpoint"]:
                self.usb_set_writable(d, False)
                n += 1
        self.statusBar().showMessage(_("{n} unidad(es) protegida(s)").format(n=n), 5000)

    def unprotect_all_now(self):
        roots = sorted(self.protected_roots)
        if not roots:
            QMessageBox.information(self, APP_NAME, _("No hay unidades protegidas en este momento."))
            return
        if QMessageBox.question(self, APP_NAME, _("¿Quitar la protección (solo lectura) de estas unidades?\n\n")
                                + "\n".join(roots)) == QMessageBox.Yes:
            for d in (read_usb_devices() or {}).values():
                if d["mountpoint"] in roots:
                    self.usb_set_writable(d, True)
            self.protected_roots.clear()
            self.refresh_locks()

    def shield_help(self):
        QMessageBox.information(self, _("Protección de unidades externas"), _("""<h3>🛡 Protección de unidades externas</h3>
<p>Viene <b>activada de forma predeterminada</b>. Cuando conecta una <b>memoria USB, un CD/DVD, un disco duro
externo o una tarjeta</b>, la aplicación la abre en una pestaña marcada con 🔒 y la trata como <b>solo lectura</b>.</p>
<p><b>Qué queda bloqueado dentro de la unidad:</b> crear, copiar o mover hacia ella, borrar, enviar a la papelera,
renombrar, cambiar permisos y guardar reportes en ella. <b>Copiar desde la unidad</b> a su carpeta de trabajo sí se permite,
y la lectura para hash y vista previa usa O_NOATIME para no alterar la fecha de último acceso cuando el sistema lo permite.</p>
<p><b>Montaje en solo lectura a nivel sistema</b> (opcional, recomendado con evidencia): además monta la unidad con la opción
«ro», así ningún programa puede escribir en ella. Para máxima garantía, en Preferencias puede desactivar el automontaje
de Ubuntu.</p>
<p><b>Cómo desactivarla:</b></p>
<ul><li>Para <b>una unidad</b>: clic en el candado 🔒 del panel, o menú <i>Unidades → (unidad) → Quitar protección</i>.</li>
<li>Para <b>todas las unidades conectadas</b>: este escudo → <i>Quitar la protección de todas…</i></li>
<li>Para que las <b>próximas</b> unidades no se protejan: este escudo → desmarque <i>Proteger automáticamente al conectar</i>
(o en Preferencias → Unidades externas).</li></ul>
<p><small>La protección de la aplicación no sustituye a un bloqueador de escritura físico.</small></p>"""))

    # ---------------- unidades USB ----------------
    def apply_usb_prefs(self):
        self.update_shield()
        if IS_WINDOWS:
            return
        if self.prefs["usb_detect"]:
            self.usb.start()
        else:
            self.usb.stop()
        if self.prefs["usb_background"]:
            self._ensure_tray()
        elif self.tray:
            self.tray.hide()
            self.tray = None

    def _run_cmd(self, cmds, tag, callback):
        w = CmdWorker(cmds, tag)
        w.done.connect(callback)
        w.finished.connect(lambda w=w: w in self.cmd_workers and self.cmd_workers.remove(w))
        self.cmd_workers.append(w)
        w.start()

    def on_usb_inserted(self, d):
        if not self.prefs["usb_detect"]:
            return
        self.notify(_("Unidad conectada"), usb_label(d))
        self.audit(_("Unidad conectada: {v}").format(v=usb_label(d)))
        disk = d.get("disk") or d["path"]
        if self.prefs["usb_ask"] and disk not in self.disk_choice:
            if disk not in self.awaiting:
                self.awaiting[disk] = []
                QTimer.singleShot(300, lambda d=d: self.ask_device_action(d))
            return
        choice = self.disk_choice.get(disk, "lectura")
        if choice in ("ignorar", "copia", "entrega"):
            return
        if d["mountpoint"] or d["fstype"] in UNMOUNTABLE_FS:
            if d["fstype"] in UNMOUNTABLE_FS:
                self.notify(_("Unidad conectada"), _("{v}\nNo se monta automáticamente ({v2}).").format(v=usb_label(d), v2=d['fstype']))
            return
        if self.prefs["usb_ro_mount"] or disk in self.disk_choice:
            self._mount(d, choice == "escritura")

    def _mount(self, d, writable):
        """Monta una unidad que está sin montar y la abre."""
        if not shutil.which("udisksctl"):
            return
        self.statusBar().showMessage((_("Montando en lectura y escritura: {v}…") if writable
                                      else _("Montando en solo lectura: {v}…")).format(v=usb_label(d)))
        self._run_cmd([["udisksctl", "mount", "-b", d["path"], "-o", "rw" if writable else "ro"]], d, self._mount_done)

    def _wants_ro(self, disk):
        """¿La unidad debe quedar en solo lectura a nivel sistema? Por preferencia o porque se eligió al conectarla."""
        choice = self.disk_choice.get(disk)
        return choice != "escritura" and (self.prefs["usb_ro_mount"] or choice == "lectura")

    def _mount_done(self, d, rc, out):
        if rc != 0 and "already mounted" not in out.lower() and "ya está montad" not in out.lower():
            rw = self.disk_choice.get(d.get("disk") or d["path"]) == "escritura"
            self.notify(_("No se pudo montar en lectura y escritura") if rw else _("No se pudo montar en solo lectura"),
                        f"{usb_label(d)}\n{out}", warn=True)
        else:
            QTimer.singleShot(500, lambda: self._ensure_open(d.get("disk") or d["path"]))

    def on_usb_mounted(self, d):
        if not self.prefs["usb_detect"]:
            return
        disk = d.get("disk") or d["path"]
        if disk in self.awaiting:
            self.awaiting[disk].append(d)
            return
        if disk in self.imaging_disks or self.disk_choice.get(disk) in ("ignorar", "entrega"):
            return
        mp = d["mountpoint"]
        self.audit(_("Unidad montada en {mp} ({v}): {v2}").format(mp=mp, v=_('solo lectura') if mount_is_ro(mp) else 'lectura/escritura', v2=usb_label(d)))
        live = self.live_mode.get(d["path"])
        if live:
            # El usuario la bloqueó o desbloqueó a mano: se respeta su elección
            if live == "rw":
                self.protected_roots.discard(mp)
            else:
                self.protected_roots.add(mp)
            self.refresh_locks()
            return
        if self.disk_choice.get(disk) == "escritura":
            self.live_mode[d["path"]] = "rw"
            self.protected_roots.discard(mp)
            self._open_usb(d)
            if mount_is_ro(mp):
                self.usb_set_writable(d, True)
            return
        if self.prefs["usb_protect"] or self.disk_choice.get(disk) == "lectura":
            self.protected_roots.add(mp)
            self.refresh_locks()
        if self._wants_ro(disk) and not mount_is_ro(mp) and d["path"] not in self.remounting \
                and shutil.which("udisksctl"):
            # Ubuntu la montó en lectura/escritura: volver a montarla en solo lectura
            self.remounting.add(d["path"])
            self.statusBar().showMessage(_("Volviendo a montar en solo lectura: {v}…").format(v=usb_label(d)))
            self._run_cmd([["udisksctl", "unmount", "-b", d["path"]],
                           ["udisksctl", "mount", "-b", d["path"], "-o", "ro"]], d, self._remount_done)
            return
        self.remounting.discard(d["path"])
        self._open_usb(d)

    def _ensure_open(self, disk, tries=12):
        """Abre la unidad en cuanto esté montada, aunque se pierda el aviso de montaje
        (por ejemplo, si se volvió a montar en solo lectura entre dos revisiones)."""
        if self.disk_choice.get(disk) in ("ignorar", "copia", "entrega") or disk in self.imaging_disks:
            return
        opened = False
        for x in (read_usb_devices() or {}).values():
            if (x.get("disk") or x["path"]) != disk or not x["mountpoint"] or x["path"] in self.remounting:
                continue
            mp = x["mountpoint"]
            if any(t.path == mp for p in self.panes for t in p.tab_list()):
                opened = True
                continue
            if self.live_mode.get(x["path"]):
                opened = True                 # ya se abrió y el usuario eligió el modo: no se toca
                continue
            if self.disk_choice.get(disk) == "escritura":
                self.on_usb_mounted(x)
                opened = True
                continue
            if self._wants_ro(disk) and shutil.which("udisksctl") and not mount_is_ro(mp):
                continue                      # todavía se está volviendo a montar en solo lectura
            if self.prefs["usb_protect"] or self.disk_choice.get(disk) == "lectura":
                self.protected_roots.add(mp)
            self._open_usb(x)
            opened = True
        if not opened and tries > 0:
            QTimer.singleShot(1000, lambda: self._ensure_open(disk, tries - 1))

    def _remount_done(self, d, rc, out):
        if rc == 0:
            self.remounting.discard(d["path"])
            QTimer.singleShot(500, lambda: self._ensure_open(d.get("disk") or d["path"]))
            return
        if rc != 0:
            self.remounting.discard(d["path"])
            self.notify(_("No se pudo montar en solo lectura"),
                        _("{v}\n{out}\n\nSe abre igualmente con la protección de la aplicación.").format(v=usb_label(d), out=out), warn=True)
            cur = (read_usb_devices() or {}).get(d["path"])
            if cur and cur["mountpoint"]:
                if self.prefs["usb_protect"] or self.disk_choice.get(d.get("disk") or d["path"]) == "lectura":
                    self.protected_roots.add(cur["mountpoint"])
                self._open_usb(cur)

    def _open_usb(self, d):
        mp = d["mountpoint"]
        if not mp or not os.path.isdir(mp):
            return
        for p in self.panes:
            for t in p.tab_list():
                if t.path == mp:
                    p.tabs.setCurrentWidget(t)
                    self.set_active(p)
                    self.show_window()
                    return
        target = self.prefs["usb_target"]
        if target == "Panel 2":
            self.right_dock.show()
        if target == "Panel 2":
            pane = self.right
        elif target == "Panel activo":
            pane = self.active
        else:
            pane = self.left
        t = pane.add_tab(mp)
        self.set_active(pane)
        self.refresh_locks()
        self.show_window()
        t.view.setFocus()
        estado = []
        if mp in self.protected_roots:
            estado.append(_("panel protegido"))
        if mount_is_ro(mp):
            estado.append(_("montada en solo lectura"))
        msg = f"{usb_label(d)}\n{mp}" + (f"\n({', '.join(estado)})" if estado else "")
        if mp in self.protected_roots:
            msg += _("\nPara desactivar la protección: clic en el escudo 🛡 de la barra de estado o en el candado del panel.")
        self.notify(_("Unidad abierta en modo protegido") if mp in self.protected_roots else _("Unidad abierta"), msg)

    def ask_device_action(self, d):
        """Pregunta qué hacer con la unidad: solo lectura, lectura y escritura, extracción o copia forense."""
        from forense_adquisicion import DeviceActionDialog, AuditLog, device_details, device_text
        disk = d.get("disk") or d["path"]
        self.show_window()
        dlg = DeviceActionDialog(self, d, self.prefs["log_dir"])
        ok = dlg.exec_()
        pending = self.awaiting.pop(disk, [])
        if not ok:
            self.disk_choice[disk] = "ignorar"
            self.audit(_("Unidad ignorada por el usuario: {v}").format(v=usb_label(d)))
            return
        choice = dlg.choice()
        self.disk_choice[disk] = choice
        if dlg.never.isChecked():
            self.prefs["usb_ask"] = False
            self.settings.setValue("pref_usb_ask", False)
        names = {"lectura": _("Solo lectura"), "escritura": _("Lectura y escritura"), "extraccion": _("Extracción forense"), "copia": _("Copia forense"),
                 "entrega": _("Copia de entrega con cadena de custodia")}
        if dlg.log_cb.isChecked():
            self.prefs["log_dir"] = dlg.log_dir.text().strip() or self.prefs["log_dir"]
            info = device_details(disk)
            folder = os.path.join(self.prefs["log_dir"], f"{stamp_now()}_{os.path.basename(disk)}")
            lg = AuditLog(folder, _("Unidad {v} — {v2}").format(v=usb_label(d), v2=names[choice]), [_("Datos del dispositivo:")] +
                          device_text(info).splitlines(), nombre="bitacora.log")
            self.device_logs[disk] = lg
            lg.log(_("Opción elegida al conectar: {v}").format(v=names[choice]))
            self.statusBar().showMessage(_("Bitácora de la unidad en: {path}").format(path=lg.path), 8000)
        self.audit(_("Opción elegida para {v}: {v2}").format(v=usb_label(d), v2=names[choice]))
        if choice == "copia":
            self.open_imaging(preselect=disk)
            return
        if choice == "entrega":
            QTimer.singleShot(300, lambda: self.open_entrega(d))
            return
        mounted = [x for x in pending if x.get("mountpoint")] or \
            [x for x in (read_usb_devices() or {}).values() if (x.get("disk") or x["path"]) == disk and x["mountpoint"]]
        if mounted:
            for x in mounted:
                self.on_usb_mounted(x)
        else:
            for x in (read_usb_devices() or {}).values():
                if (x.get("disk") or x["path"]) == disk and x["fstype"] not in UNMOUNTABLE_FS:
                    self._mount(x, choice == "escritura")
        QTimer.singleShot(1500, lambda: self._ensure_open(disk))
        if choice == "extraccion":
            QTimer.singleShot(1500, lambda: self.open_extraction(disk=disk))

    def open_imaging(self, preselect=None):
        if IS_WINDOWS:
            QMessageBox.information(self, APP_NAME, _("Disponible por ahora solo en Linux; llegará a Windows en una próxima versión."))
            return
        from forense_adquisicion import ImagingDialog
        devs = list((read_usb_devices() or {}).values())
        if not devs:
            QMessageBox.information(self, APP_NAME, _("No hay unidades externas conectadas (USB, CD/DVD, discos o tarjetas)."))
            return
        self.audit(_("Abrió el diálogo de copia forense bit a bit"))
        dlg = ImagingDialog(self, devs, preselect)
        dlg.exec_()

    def open_entrega(self, d=None):
        """Copia de entrega a una unidad USB con cadena de custodia (borrado seguro, hash, acta)."""
        if IS_WINDOWS:
            QMessageBox.information(self, APP_NAME, _("Disponible por ahora solo en Linux; llegará a Windows en una próxima versión."))
            return
        from entrega_custodia import EntregaDialog
        from forense_adquisicion import device_details
        if d is None:
            devs = {}
            for x in (read_usb_devices() or {}).values():
                devs.setdefault(x.get("disk") or x["path"], x)
            if not devs:
                QMessageBox.information(self, APP_NAME, _("Conecte la memoria USB donde va a entregar los archivos."))
                return
            if len(devs) == 1:
                d = list(devs.values())[0]
            else:
                labels = [f"{usb_label(x)}  ({k})" for k, x in devs.items()]
                item, ok = QInputDialog.getItem(self, APP_NAME, _("¿En qué unidad se hará la copia de entrega?"), labels, 0, False)
                if not ok:
                    return
                d = list(devs.values())[labels.index(item)]
        disk = d.get("disk") or d["path"]
        info = device_details(disk)
        dd = dict(d, size=info.get("tamano") or d.get("size") or 0, model=info.get("modelo") or d.get("model"))
        srcs = []
        for p in self.active.tab().selected_paths() if self.active.tabs.count() else []:
            srcs.append(p)
        if not srcs and self.active.tabs.count():
            srcs = [self.active.path]
        self.audit(_("Abrió la copia de entrega con cadena de custodia hacia {v}").format(v=usb_label(d)))
        EntregaDialog(self, dd, srcs).exec_()
        self.refresh_locks()

    def open_extraction(self, disk=None, source=None):
        if IS_WINDOWS:
            QMessageBox.information(self, APP_NAME, _("Disponible por ahora solo en Linux; llegará a Windows en una próxima versión."))
            return
        from forense_adquisicion import ExtractionDialog, device_details
        info = None
        if source is None:
            mps = [x["mountpoint"] for x in (read_usb_devices() or {}).values()
                   if x["mountpoint"] and (disk is None or (x.get("disk") or x["path"]) == disk)]
            source = mps[0] if mps else self.active.path
        if disk:
            info = device_details(disk)
        self.audit(_("Abrió el diálogo de extracción forense para {source}").format(source=source))
        ExtractionDialog(self, source, info).exec_()

    # ---------------- intercambio con HexaForensic y BioClave ----------------
    def create_package(self):
        """Paquete .hfx con la selección (o la carpeta actual si no hay nada seleccionado)."""
        from intercambio_ui import CreateDialog
        if not self.active.tabs.count():
            return
        folder = self.active.path
        sources = self.active.tab().selected_paths() or [folder]
        # Nunca se propone guardar dentro de la unidad o carpeta protegida de donde sale la evidencia
        dest = self.prefs["log_dir"] if self.protected(folder) or sources == [folder] else folder
        CreateDialog(self, sources, dest).exec_()

    def open_package(self, path=None):
        from intercambio_ui import OpenDialog, error_text
        if path is None:
            path, _f = QFileDialog.getOpenFileName(self, _("Abrir paquete .hfx…"), self.active.path if self.active.tabs.count() else "", "HFX (*.hfx)")
            if not path:
                return
        try:
            dlg = OpenDialog(self, path)
        except Exception as e:  # noqa: BLE001 - archivo ajeno: cualquier fallo se informa
            QMessageBox.warning(self, APP_NAME, error_text(e))
            return
        dlg.exec_()

    # ---------------- bitácoras ----------------
    def apply_log_prefs(self):
        from forense_adquisicion import AuditLog
        if self.prefs["log_general"] and self.general_log is None:
            folder = os.path.join(self.prefs["log_dir"], "Bitacora_general")
            self.general_log = AuditLog(folder, _("Bitácora general de actividad"), nombre=f"actividad_{stamp_now()}.log")
            self.statusBar().showMessage(_("Bitácora general activa: {path}").format(path=self.general_log.path), 6000)
        elif not self.prefs["log_general"] and self.general_log is not None:
            self.general_log.close(_("Bitácora general desactivada por el usuario"))
            self.general_log = None
        if hasattr(self, "acts") and "log_general" in self.acts:
            a = self.acts["log_general"]
            a.blockSignals(True)
            a.setChecked(self.prefs["log_general"])
            a.blockSignals(False)

    def set_general_log(self, on):
        self.prefs["log_general"] = on
        self.settings.setValue("pref_log_general", on)
        self.apply_log_prefs()

    def audit(self, msg, path=None):
        """Registra un evento en la bitácora general y en las bitácoras de las unidades afectadas."""
        try:
            if getattr(self, "general_log", None) is not None:
                self.general_log.log(msg)
            for disk, lg in list(getattr(self, "device_logs", {}).items()):
                if path is None or any(is_under(path, r) for r in self._disk_mounts(disk)):
                    lg.log(msg)
        except OSError:
            pass

    def _disk_mounts(self, disk):
        return [x["mountpoint"] for x in self.usb.known.values()
                if x.get("mountpoint") and (x.get("disk") or x["path"]) == disk]

    def open_log_dir(self):
        os.makedirs(self.prefs["log_dir"], exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(self.prefs["log_dir"]))

    def on_device_gone(self, d):
        disk = d.get("disk") or d["path"]
        if any((x.get("disk") or x["path"]) == disk for x in self.usb.known.values()):
            return
        self.audit(_("Unidad desconectada: {v}").format(v=usb_label(d)))
        lg = self.device_logs.pop(disk, None)
        if lg:
            h = lg.close(_("Unidad desconectada; fin de la bitácora"))
            self.notify(_("Bitácora cerrada"), _("{path}\nSHA-256: {h}").format(path=lg.path, h=h))
        self.disk_choice.pop(disk, None)
        self.awaiting.pop(disk, None)
        for k in [k for k in self.live_mode if k == d["path"] or k.startswith(disk)]:
            self.live_mode.pop(k, None)

    def on_usb_removed(self, d):
        mp = d["mountpoint"]
        if d["path"] in self.remounting:
            return
        self.protected_roots.discard(mp)
        home = os.path.expanduser("~")
        for p in self.panes:
            for t in p.tab_list():
                if is_under(t.path, mp) and not os.path.isdir(t.path):
                    t.navigate(home, record=False)
        self.refresh_locks()
        if self.prefs["usb_detect"]:
            self.notify(_("Unidad retirada"), usb_label(d))

    def usb_mount(self, d, writable=False):
        """Monta y abre una unidad a petición del usuario, aunque antes la haya ignorado o usado en otro modo."""
        self.disk_choice[d.get("disk") or d["path"]] = "escritura" if writable else "lectura"
        self.live_mode.pop(d["path"], None)
        self._mount(d, writable)

    def usb_unmount(self, d, power_off=False):
        cmds = [["udisksctl", "unmount", "-b", d["path"]]]
        if power_off and d.get("disk"):
            cmds.append(["udisksctl", "power-off", "-b", d["disk"]])

        def done(tag, rc, out):
            if rc != 0:
                QMessageBox.warning(self, APP_NAME, _("No se pudo desmontar:\n{out}\n\nCierre los archivos abiertos de la unidad y vuelva a intentarlo.").format(out=out))
            else:
                self.statusBar().showMessage(_("Unidad expulsada; ya puede retirarla.") if power_off else _("Unidad desmontada."), 6000)
        home = os.path.expanduser("~")
        for p in self.panes:
            for t in p.tab_list():
                if d["mountpoint"] and is_under(t.path, d["mountpoint"]):
                    t.navigate(home, record=False)
        self._run_cmd(cmds, d, done)

    # ---------------- bandeja / segundo plano ----------------
    def _ensure_tray(self):
        from PyQt5.QtWidgets import QSystemTrayIcon
        if self.tray or not QSystemTrayIcon.isSystemTrayAvailable():
            return
        icon = QIcon.fromTheme("hf-file-explorer")
        if icon.isNull():
            icon = self.windowIcon()
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip(_("{APP_NAME} — vigilando unidades USB").format(APP_NAME=APP_NAME))
        m = QMenu()
        m.addAction(_("Mostrar ventana")).triggered.connect(self.show_window)
        um = m.addMenu(_("Unidades"))
        um.aboutToShow.connect(lambda um=um: self._fill_drives(um))
        m.addSeparator()
        m.addAction(_("Salir")).triggered.connect(self.quit_app)
        self.tray_menu = m
        self.tray.setContextMenu(m)
        self.tray.activated.connect(lambda r: r in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) and self.show_window())
        self.tray.show()

    def notify(self, title, msg, warn=False):
        self.statusBar().showMessage(f"{title}: {msg.splitlines()[0]}", 8000)
        if self.tray and (not self.isVisible() or warn):
            from PyQt5.QtWidgets import QSystemTrayIcon
            self.tray.showMessage(title, msg, QSystemTrayIcon.Warning if warn else QSystemTrayIcon.Information, 6000)
        elif warn:
            QMessageBox.warning(self, title, msg)

    def show_window(self, startup_id=""):
        """Trae la ventana al frente (también si estaba minimizada, oculta en la bandeja o
        detrás de otras ventanas)."""
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.setWindowState((self.windowState() & ~Qt.WindowMinimized) | Qt.WindowActive)
        self.raise_()
        self.activateWindow()
        if not IS_WINDOWS:
            plat.bring_to_front(int(self.winId()), startup_id)

    def handle_message(self, msg):
        parts = msg.split("\t")
        if parts[0] == "show":
            self.show_window(parts[2] if len(parts) > 2 else "")
            if len(parts) > 1 and os.path.isdir(parts[1]):
                self.active.tab().navigate(parts[1])

    def quit_app(self):
        self.quitting = True
        self.close()

    def protected(self, path):
        if self.usb_root_for(path):
            return True
        for p in self.panes:
            if p.locked and is_under(path, p.path):
                return True
        return False

    def _wait_remount(self, dev_path):
        """Espera a que termine de volver a montarse la unidad, sin congelar la ventana."""
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            while dev_path in self.remounting:
                QApplication.processEvents(QEventLoop.ExcludeUserInputEvents, 50)
                time.sleep(0.02)
        finally:
            QApplication.restoreOverrideCursor()

    def guard(self, *paths):
        for path in paths:
            dev = self.usb_device_for(path) if path else None
            if dev and self.usb_is_locked(dev):
                r = QMessageBox.question(self, APP_NAME, _(
                    "La unidad está BLOQUEADA (solo lectura):\n{v}\n\n¿Desbloquearla para poder escribir?\n"
                    "Puede volver a bloquearla cuando quiera con el candado 🔒.").format(v=usb_label(dev)))
                if r != QMessageBox.Yes:
                    return False
                self.usb_set_writable(dev, True)
                self._wait_remount(dev["path"])
                now = self.usb_device_for(path)
                if not now or self.usb_is_locked(now):
                    return False                # ya se avisó por qué no se pudo
                continue
            if path and self.protected(path):
                QMessageBox.warning(self, APP_NAME,
                                    _("Operación bloqueada: la ubicación está protegida (solo lectura).\n\n{path}\n\nDesprotéjalo con el candado o Ctrl+Shift+L si realmente desea modificarla.").format(path=path))
                return False
        return True

    # ---------------- operaciones ----------------
    def run_op(self, op, sources, dest=None, verify=False, on_done=None):
        sources = [s for s in sources if s]
        if not sources:
            return
        policy = "rename"
        if op in ("copy", "move"):
            if not os.access(dest, os.W_OK):
                QMessageBox.warning(self, APP_NAME, _("No tiene permiso de escritura en:\n{dest}").format(dest=dest))
                return
            conflicts = [s for s in sources if os.path.lexists(os.path.join(dest, os.path.basename(s.rstrip(os.sep))))
                         and os.path.abspath(os.path.dirname(s.rstrip(os.sep))) != os.path.abspath(dest)]
            if conflicts:
                mb = QMessageBox(self)
                mb.setWindowTitle(APP_NAME)
                mb.setIcon(QMessageBox.Question)
                names = "\n".join(os.path.basename(c) for c in conflicts[:10]) + ("\n…" if len(conflicts) > 10 else "")
                mb.setText(_("{n} elemento(s) ya existen en el destino:\n\n{names}").format(n=len(conflicts), names=names))
                b_ren = mb.addButton(_("Conservar ambos (renombrar)"), QMessageBox.AcceptRole)
                b_ow = mb.addButton(_("Sobrescribir"), QMessageBox.DestructiveRole)
                b_sk = mb.addButton(_("Omitir existentes"), QMessageBox.ActionRole)
                mb.addButton(_("Cancelar"), QMessageBox.RejectRole)
                mb.exec_()
                c = mb.clickedButton()
                if c is b_ren:
                    policy = "rename"
                elif c is b_ow:
                    policy = "overwrite"
                elif c is b_sk:
                    policy = "skip"
                else:
                    return
        labels = {"copy": _("Copiando"), "move": _("Moviendo"), "trash": _("Enviando a la papelera"), "delete": _("Eliminando")}
        verbs = {"copy": _("Copia"), "move": _("Movimiento"), "trash": _("Envío a la papelera"), "delete": _("Eliminación permanente")}
        desc = _("{v}{v2} de {n} elemento(s)").format(v=verbs[op], v2=_(' verificada (SHA-256)') if verify else '', n=len(sources)) + \
               (f" → {dest}" if dest else "") + ": " + "; ".join(sources[:20]) + (" …" if len(sources) > 20 else "")
        self.audit(_("Inicio: ") + desc, sources[0])
        if dest:
            self.audit(_("Inicio: ") + desc, dest)
        w = FileOpWorker(op, sources, dest, policy, verify)
        self.workers.append(w)
        names = os.path.basename(sources[0].rstrip(os.sep)) if len(sources) == 1 else _("{n} elementos").format(n=len(sources))
        dlg = OpProgressDialog(self, w, op, f"{labels[op]} {names}", dest)
        QTimer.singleShot(400, lambda: (w.isRunning() and not dlg.finished_ok) and dlg.show())

        def done(errors, vrows):
            dlg.finish(errors)
            res = "correcto" if not errors else _("{n} error(es): ").format(n=len(errors)) + "; ".join(errors[:5])
            if vrows:
                bad = sum(1 for r_ in vrows if not r_[5])
                res += _("; verificación SHA-256: {v} coinciden, {bad} NO coinciden").format(v=len(vrows) - bad, bad=bad)
            self.audit(_("Fin: {desc}. Resultado: {res}").format(desc=desc, res=res), sources[0])
            if dest:
                self.audit(_("Fin: {desc}. Resultado: {res}").format(desc=desc, res=res), dest)
            for p in self.panes:
                for t in p.tab_list():
                    if t.flat:
                        t.refresh()
                p.update_status()
            if errors:
                msg = "\n".join(errors[:25]) + (_("\n… y {v} más").format(v=len(errors) - 25) if len(errors) > 25 else "")
                QMessageBox.warning(self, APP_NAME, _("La operación terminó con errores:\n\n{msg}").format(msg=msg))
            if vrows:
                VerifyDialog(self, vrows).exec_()
            if on_done:
                on_done()
            self.workers.remove(w)

        w.completed.connect(done)
        w.start()

    def copy_other(self, verify=False):
        src = self.sel()
        if src:
            self._ensure_other_visible()
        dst = self.other_pane().path
        if not src or not self.guard(dst):
            return
        if self.other_pane().tab().flat:
            QMessageBox.information(self, APP_NAME, _("Desactive «Incluir subcarpetas» en el panel destino."))
            return
        names = os.path.basename(src[0]) if len(src) == 1 else _("{n} elementos").format(n=len(src))
        txt = _("Copia verificada (SHA-256) de") if verify else _("Copiar")
        if QMessageBox.question(self, APP_NAME, f"{txt} {names}\n→ {dst}?") == QMessageBox.Yes:
            self.run_op("copy", src, dst, verify)

    def move_other(self):
        src = self.sel()
        if src:
            self._ensure_other_visible()
        dst = self.other_pane().path
        if not src or not self.guard(dst, *src):
            return
        names = os.path.basename(src[0]) if len(src) == 1 else _("{n} elementos").format(n=len(src))
        if QMessageBox.question(self, APP_NAME, _("Mover {names}\n→ {dst}?").format(names=names, dst=dst)) == QMessageBox.Yes:
            self.run_op("move", src, dst)

    def handle_drop(self, pane, paths, target, move):
        self.set_active(pane)
        if not self.guard(target) or (move and not self.guard(*paths)):
            return
        paths = [p for p in paths if os.path.abspath(os.path.dirname(p.rstrip(os.sep))) != os.path.abspath(target) or not move]
        if not paths:
            return
        self.run_op("move" if move else "copy", paths, target)

    def delete_trash(self):
        src = self.sel()
        if not src or not self.guard(*src):
            return
        names = os.path.basename(src[0]) if len(src) == 1 else _("{n} elementos").format(n=len(src))
        if QMessageBox.question(self, APP_NAME, _("¿Enviar a la papelera {names}?").format(names=names)) == QMessageBox.Yes:
            self.run_op("trash", src)

    def delete_perm(self):
        src = self.sel()
        if not src or not self.guard(*src):
            return
        names = "\n".join(os.path.basename(s) for s in src[:10]) + ("\n…" if len(src) > 10 else "")
        r = QMessageBox.warning(self, APP_NAME, _("¿ELIMINAR PERMANENTEMENTE {n} elemento(s)?\nNo se podrá deshacer.\n\n{names}").format(n=len(src), names=names),
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if r == QMessageBox.Yes:
            self.run_op("delete", src)

    def rename(self):
        src = self.sel()
        if not src:
            return
        if len(src) > 1:
            self.batch_rename()
            return
        p = src[0]
        if not self.guard(p):
            return
        old = os.path.basename(p)
        dlg = QInputDialog(self)
        dlg.setWindowTitle(_("Renombrar"))
        dlg.setLabelText(_("Nuevo nombre:"))
        dlg.setTextValue(old)
        le = dlg.findChild(QLineEdit)
        if le and not os.path.isdir(p):
            base = os.path.splitext(old)[0]
            QTimer.singleShot(0, lambda: le.setSelection(0, len(base)))
        if not dlg.exec_():
            return
        new = dlg.textValue().strip()
        if not new or new == old:
            return
        if not plat.name_is_valid(new):
            QMessageBox.warning(self, APP_NAME, _("El nombre no es válido. No puede contener estos caracteres: {chars}").format(
                chars=" ".join(plat.INVALID_NAME_CHARS)))
            return
        dst = os.path.join(os.path.dirname(p), new)
        if os.path.lexists(dst):
            QMessageBox.warning(self, APP_NAME, _("Ya existe un elemento con ese nombre."))
            return
        try:
            os.rename(p, dst)
            self.audit(_("Renombró {p} → {new}").format(p=p, new=new), dst)
            self.undo_renames.append([(dst, p)])
            if not self.active.tab().flat:
                self.active.tab().select_name(new)
        except OSError as e:
            QMessageBox.warning(self, APP_NAME, _("No se pudo renombrar: {strerror}").format(strerror=e.strerror))

    def batch_rename(self):
        src = self.sel()
        if not src or not self.guard(*src):
            return
        dlg = BatchRenameDialog(self, src)
        if dlg.exec_():
            if dlg.done_pairs:
                self.undo_renames.append(dlg.done_pairs)
            self.active.tab().refresh() if self.active.tab().flat else None

    def new_folder(self):
        d = self.active.path
        if not self.guard(d):
            return
        name, ok = QInputDialog.getText(self, _("Nueva carpeta"), _("Nombre:"), text=_("Nueva carpeta"))
        if ok and name.strip():
            try:
                os.mkdir(os.path.join(d, name.strip()))
                self.audit(_("Creó la carpeta {v}").format(v=os.path.join(d, name.strip())), d)
                self.active.tab().select_name(name.strip())
            except OSError as e:
                QMessageBox.warning(self, APP_NAME, _("No se pudo crear: {strerror}").format(strerror=e.strerror))

    def new_file(self):
        d = self.active.path
        if not self.guard(d):
            return
        name, ok = QInputDialog.getText(self, _("Nuevo archivo"), _("Nombre:"), text="nuevo.txt")
        if ok and name.strip():
            p = os.path.join(d, name.strip())
            if os.path.lexists(p):
                QMessageBox.warning(self, APP_NAME, _("Ya existe."))
                return
            try:
                open(p, "x").close()
                self.active.tab().select_name(name.strip())
            except OSError as e:
                QMessageBox.warning(self, APP_NAME, _("No se pudo crear: {strerror}").format(strerror=e.strerror))

    def open_selected(self):
        t = self.active.tab()
        t.open_index(t.view.currentIndex())

    def terminal_here(self):
        if not open_terminal(self.active.path):
            QMessageBox.warning(self, APP_NAME, _("No se encontró una terminal instalada."))

    # ---------------- portapapeles ----------------
    def clip(self, cut):
        src = self.sel()
        if not src:
            return
        md = QMimeData()
        md.setUrls([QUrl.fromLocalFile(p) for p in src])
        md.setData("x-special/gnome-copied-files",
                   (("cut" if cut else "copy") + "\n" + "\n".join(QUrl.fromLocalFile(p).toString() for p in src)).encode())
        md.setText("\n".join(src))
        QApplication.clipboard().setMimeData(md)
        self.statusBar().showMessage((_("{n} elemento(s) cortados al portapapeles") if cut else _("{n} elemento(s) copiados al portapapeles")).format(n=len(src)), 4000)

    def paste(self):
        md = QApplication.clipboard().mimeData()
        cut = False
        urls = []
        if md.hasFormat("x-special/gnome-copied-files"):
            lines = bytes(md.data("x-special/gnome-copied-files")).decode(errors="replace").splitlines()
            if lines:
                cut = lines[0].strip() == "cut"
                urls = [QUrl(u) for u in lines[1:] if u.strip()]
        elif md.hasUrls():
            urls = md.urls()
        paths = [u.toLocalFile() for u in urls if u.isLocalFile()]
        if not paths:
            return
        dest = self.active.path
        if not self.guard(dest) or (cut and not self.guard(*paths)):
            return
        self.run_op("move" if cut else "copy", paths, dest,
                    on_done=(lambda: QApplication.clipboard().clear()) if cut else None)

    def copy_path(self):
        src = self.sel()
        if src:
            QApplication.clipboard().setText("\n".join(src))
            self.statusBar().showMessage(_("Ruta copiada"), 3000)

    # ---------------- selección ----------------
    def invert_selection(self):
        v = self.active.tab().view
        m = v.model()
        root = v.rootIndex()
        n = m.rowCount(root)
        if not n:
            return
        sel = QItemSelection(m.index(0, 0, root), m.index(n - 1, m.columnCount(root) - 1, root))
        v.selectionModel().select(sel, QItemSelectionModel.Toggle | QItemSelectionModel.Rows)

    def select_pattern(self):
        pat, ok = QInputDialog.getText(self, _("Seleccionar por patrón"), _("Patrón (ej. *.jpg;*.png):"), text="*.*")
        if not ok or not pat.strip():
            return
        pats = [p.strip().lower() for p in pat.split(";") if p.strip()]
        t = self.active.tab()
        v = t.view
        m = v.model()
        root = v.rootIndex()
        sel = QItemSelection()
        for r in range(m.rowCount(root)):
            idx = m.index(r, 0, root)
            name = os.path.basename(t.path_of(idx) or "").lower()
            if any(fnmatch.fnmatch(name, p) for p in pats):
                sel.select(idx, idx)
        v.selectionModel().select(sel, QItemSelectionModel.Select | QItemSelectionModel.Rows)

    # ---------------- herramientas ----------------
    def edit_permissions(self, paths=None):
        if IS_WINDOWS:
            QMessageBox.information(self, APP_NAME, _("Disponible por ahora solo en Linux; llegará a Windows en una próxima versión."))
            return
        paths = paths or self.sel()
        if not paths or not self.guard(*paths):
            return
        if PermissionsDialog(self, paths).exec_():
            self.active.tab().refresh() if self.active.tab().flat else self.active.tab().view.viewport().update()
            self.selection_changed(self.active)

    def properties(self):
        src = self.sel() or [self.active.path]
        d = PropertiesDialog(self, src)
        d.exec_()

    def hash_selected(self):
        self.open_cdh(self.sel(), follow=True)

    def open_cdh(self, paths=None, follow=False):
        """Abre Certificación Digital Hash (integrada) y le agrega los archivos/carpetas indicados."""
        from certificacion_hash import CertificacionHashWindow
        w = getattr(self, "cdh_window", None)
        if w is None:
            w = self.cdh_window = CertificacionHashWindow(self)
        self.cdh_follow = follow
        if follow:
            # La ventana muestra solo lo seleccionado en este momento y sigue la selección
            if paths:
                self.audit(_("Certificación Digital Hash de {n} elemento(s): ").format(n=len(paths)) + "; ".join(paths[:10]), paths[0])
            w.sync_paths(paths or [], subfolders=w.opts.dragdrop_subfolders)
        elif paths:
            self.audit(_("Certificación Digital Hash de {n} elemento(s): ").format(n=len(paths)) + "; ".join(paths[:10]), paths[0])
            w.add_paths(paths, subfolders=w.opts.dragdrop_subfolders)
        w.show()
        if w.isMinimized():
            w.showNormal()
        w.raise_()
        w.activateWindow()
        return w

    def export_listing(self):
        t = self.active.tab()
        r = QMessageBox.question(self, _("Exportar listado"),
                                 _("Listado de:\n{path}\n\n¿Incluir subcarpetas y calcular hashes MD5, SHA-1 y SHA-256?\n\nSí = con subcarpetas y hashes · No = solo esta carpeta, sin hashes").format(path=t.path),
                                 QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
        if r == QMessageBox.Cancel:
            return
        full = r == QMessageBox.Yes
        self._keep(HashDialog(self, [t.path], title=_("Listado forense de carpeta"),
                              algos=ALGOS if full else (), recursive=full)).show()

    def search(self):
        self._keep(SearchDialog(self, self.active.path)).show()

    def _keep(self, d):
        self.dialogs = [x for x in self.dialogs if x.isVisible()]
        self.dialogs.append(d)
        return d

    def goto_file(self, p):
        t = self.active.tab()
        t.navigate(os.path.dirname(p), select=os.path.basename(p))
        self.activateWindow()
        t.view.setFocus()

    def compare(self):
        a, b = self.left.tab(), self.right.tab()
        if a.flat or b.flat:
            QMessageBox.information(self, APP_NAME, _("Desactive «Incluir subcarpetas» para comparar."))
            return
        na, nb = a.all_names(), b.all_names()

        def sig(path):
            try:
                st = os.lstat(path)
                return (stat.S_ISDIR(st.st_mode), st.st_size if not stat.S_ISDIR(st.st_mode) else 0, int(st.st_mtime) // 2)
            except OSError:
                return None
        only_a = [n for n in na if n not in nb]
        only_b = [n for n in nb if n not in na]
        diff = [n for n in na if n in nb and sig(os.path.join(a.path, n)) != sig(os.path.join(b.path, n))]
        for t, names, mine in ((a, na, only_a), (b, nb, only_b)):
            t.view.clearSelection()
            sel = QItemSelection()
            for n in mine + diff:
                idx = names[n]
                sel.select(idx, idx)
            t.view.selectionModel().select(sel, QItemSelectionModel.Select | QItemSelectionModel.Rows)
        QMessageBox.information(self, _("Comparar paneles"),
                                _("Solo en el izquierdo: {n}\nSolo en el derecho: {n2}\nCon el mismo nombre pero distinto tamaño o fecha: {n3}\n\nLos elementos distintos quedaron seleccionados en ambos paneles.").format(n=len(only_a), n2=len(only_b), n3=len(diff)))

    def set_perito(self):
        t, ok = QInputDialog.getText(self, _("Datos del perito"), _("Nombre que aparecerá en los reportes:"), text=self.perito)
        if ok and t.strip():
            self.perito = t.strip()

    def set_hidden(self, on):
        self.show_hidden = on
        for p in self.panes:
            for t in p.tab_list():
                t.set_hidden(on)
            p.update_status()

    def swap_panes(self):
        lp = [t.path for t in self.left.tab_list()]
        rp = [t.path for t in self.right.tab_list()]
        li, ri = self.left.tabs.currentIndex(), self.right.tabs.currentIndex()
        self._set_tabs(self.left, rp, ri)
        self._set_tabs(self.right, lp, li)

    def _set_tabs(self, pane, paths, cur):
        while pane.tabs.count():
            w = pane.tabs.widget(0)
            pane.tabs.removeTab(0)
            w.deleteLater()
        for p in paths or [os.path.expanduser("~")]:
            pane.add_tab(p, activate=False)
        pane.tabs.setCurrentIndex(max(0, min(cur, pane.tabs.count() - 1)))

    # ---------------- favoritos y unidades ----------------
    # ---------------- favoritos ----------------
    def is_favorite(self, p):
        return p in self._fav_set

    def set_favorites(self, paths):
        seen, out = set(), []
        for p in paths:
            if p and p not in seen:
                seen.add(p)
                out.append(p)
        self.favorites = out
        self._fav_set = set(out)
        self.fav_names = {k: v for k, v in self.fav_names.items() if k in self._fav_set}
        self.settings.setValue("favorites", self.favorites)
        self.settings.setValue("fav_names", json.dumps(self.fav_names))
        self.favoritesChanged.emit()
        for pane in self.panes:
            for t in pane.tab_list():
                t.view.viewport().update()
        self.tree.viewport().update()

    def add_favorite(self, p=None):
        p = os.path.abspath(p or self.active.path)
        if p not in self._fav_set:
            self.set_favorites(self.favorites + [p])
            self.statusBar().showMessage(_("♥ Agregado a favoritos: {p}").format(p=p), 4000)

    def remove_favorite(self, p):
        if p in self._fav_set:
            self.set_favorites([x for x in self.favorites if x != p])
            self.statusBar().showMessage(_("Quitado de favoritos: {p}").format(p=p), 4000)

    def toggle_favorite(self, p):
        if self.is_favorite(p):
            self.remove_favorite(p)
        else:
            self.add_favorite(p)

    def set_fav_name(self, p, name):
        if name and name != (os.path.basename(p.rstrip(os.sep)) or p):
            self.fav_names[p] = name
        else:
            self.fav_names.pop(p, None)
        self.set_favorites(self.favorites)

    def _fav_targets(self):
        t = self.active.tab()
        dirs = [p for p in t.selected_paths() if os.path.isdir(p)]
        return dirs or [t.path]

    def toggle_favorite_selection(self):
        targets = self._fav_targets()
        if all(self.is_favorite(p) for p in targets):
            for p in targets:
                self.remove_favorite(p)
        else:
            for p in targets:
                self.add_favorite(p)

    def _fill_favorites(self):
        m = self.fav_menu
        m.clear()
        m.addAction(self.acts["fav_add"])
        m.addAction(_("Administrar favoritos…")).triggered.connect(lambda: FavoritesDialog(self).exec_())
        m.addSeparator()
        home = os.path.expanduser("~")
        places = [(_("Carpeta personal"), home)]
        for name in ("Escritorio", "Desktop", "Documentos", "Documents", "Descargas", "Downloads", "Imágenes", "Pictures"):
            p = os.path.join(home, name)
            if os.path.isdir(p):
                places.append((name, p))
        if IS_WINDOWS:
            for d in QDir.drives():
                places.append((QDir.toNativeSeparators(d.absoluteFilePath()), d.absoluteFilePath()))
        else:
            places.append((_("Raíz del sistema"), "/"))
        for name, p in places:
            m.addAction(std_icon("folder", QStyle.SP_DirIcon), name).triggered.connect(lambda _, p=p: self.active.tab().navigate(p))
        m.addAction(self.acts["fav_p"])
        if self.favorites:
            m.addSeparator()
            for p in self.favorites:
                label = self.fav_names.get(p) or os.path.basename(p.rstrip(os.sep)) or p
                a = m.addAction(QIcon(), f"♥  {label}")
                a.setToolTip(p)
                a.setEnabled(os.path.isdir(p))
                a.triggered.connect(lambda _, p=p: self.active.tab().navigate(p))

    def fill_usb_menu(self, sub, d):
        """Acciones para una unidad externa (abrir, proteger, extracción, imagen, desmontar, montar)."""
        mp = d["mountpoint"]
        if mp:
            sub.addAction(_("Abrir  {mp}").format(mp=mp)).triggered.connect(lambda _, p=mp: (self.show_window(), self.active.tab().navigate(p)))
            if self.usb_is_locked(d):
                sub.addAction(_("🔓 Desbloquear: permitir escribir")).triggered.connect(lambda _, d=d: self.usb_set_writable(d, True))
            else:
                sub.addAction(_("🔒 Bloquear: solo lectura")).triggered.connect(lambda _, d=d: self.usb_set_writable(d, False))
            sub.addSeparator()
            sub.addAction(_("Extracción forense de archivos…")).triggered.connect(
                lambda _, d=d: self.open_extraction(disk=d.get("disk") or d["path"], source=d["mountpoint"]))
            sub.addAction(_("Copia forense bit a bit…")).triggered.connect(
                lambda _, d=d: self.open_imaging(preselect=d.get("disk") or d["path"]))
            sub.addAction(_("Copia de entrega A esta unidad (cadena de custodia)…")).triggered.connect(
                lambda _, d=d: self.open_entrega(d))
            sub.addSeparator()
            sub.addAction(_("Desmontar")).triggered.connect(lambda _, d=d: self.usb_unmount(d))
            sub.addAction(_("Expulsar (desmontar y apagar)")).triggered.connect(lambda _, d=d: self.usb_unmount(d, True))
        elif d["fstype"] not in UNMOUNTABLE_FS:
            sub.addAction(_("Montar en solo lectura")).triggered.connect(lambda _, d=d: self.usb_mount(d))
            sub.addAction(_("Montar en lectura y escritura")).triggered.connect(lambda _, d=d: self.usb_mount(d, True))
            sub.addAction(_("Copia forense bit a bit…")).triggered.connect(
                lambda _, d=d: self.open_imaging(preselect=d.get("disk") or d["path"]))
            sub.addAction(_("Copia de entrega A esta unidad (cadena de custodia)…")).triggered.connect(
                lambda _, d=d: self.open_entrega(d))
        else:
            a = sub.addAction(_("No se puede montar aquí ({v})").format(v=d['fstype']))
            a.setEnabled(False)

    def _fill_drives(self, menu=None):
        m = menu or self.drives_menu
        m.clear()
        if IS_WINDOWS:
            self._fill_drives_windows(m)
            return
        usb = read_usb_devices() or {}
        if usb:
            sec = m.addAction(_("Unidades externas (USB, CD/DVD, discos)"))
            sec.setEnabled(False)
        for d in usb.values():
            mp = d["mountpoint"]
            prot = " 🔒" if mp and mp in self.protected_roots else ""
            ro = _(" · SOLO LECTURA") if mp and mount_is_ro(mp) else ""
            sub = m.addMenu(std_icon("drive-removable-media", QStyle.SP_DriveHDIcon),
                            f"{usb_label(d)}{prot}{ro}" + ("" if mp else _("  — sin montar")))
            self.fill_usb_menu(sub, d)
        others = [x for x in list_mounts() if x[0] not in {d["mountpoint"] for d in usb.values()}]
        if others:
            m.addSeparator()
            for mp, dev, fs, ro in others:
                try:
                    cap = human_size(shutil.disk_usage(mp).total)
                except OSError:
                    cap = "?"
                m.addAction(std_icon("drive-harddisk", QStyle.SP_DriveHDIcon),
                            f"{mp}   ({dev}, {fs}, {cap}{_(', SOLO LECTURA') if ro else ''})").triggered.connect(
                    lambda _, p=mp: self.active.tab().navigate(p))
        if not usb and not others:
            a = m.addAction(_("No hay unidades externas conectadas"))
            a.setEnabled(False)
        m.addSeparator()
        m.addAction(_("Raíz del sistema  /")).triggered.connect(lambda: self.active.tab().navigate("/"))

    # ---------------- menú contextual ----------------
    def _fill_drives_windows(self, m):
        """Unidades de Windows (C:, D:, memorias USB…) para abrirlas en el panel activo."""
        for v in QStorageInfo.mountedVolumes():
            if not v.isValid() or not v.isReady():
                continue
            root = QDir.toNativeSeparators(v.rootPath())
            name = v.displayName() if v.displayName() != v.rootPath() else ""
            free = _("Libre: {v} de {v2}").format(v=human_size(v.bytesAvailable()), v2=human_size(v.bytesTotal()))
            label = f"{root}  {name}  —  {free}" if name else f"{root}  —  {free}"
            if v.isReadOnly():
                label += _(", SOLO LECTURA")
            a = m.addAction(std_icon("drive-harddisk", QStyle.SP_DriveHDIcon), label)
            a.triggered.connect(lambda _, p=v.rootPath(): self.active.tab().navigate(p))
        if not m.actions():
            a = m.addAction(_("No hay unidades externas conectadas"))
            a.setEnabled(False)

    def context_menu(self, pane, view, pos):
        self.set_active(pane)
        A = self.acts
        m = QMenu(self)
        targets = self._fav_targets()
        allfav = all(self.is_favorite(p) for p in targets)
        A["fav_add"].setText((_("Quitar de favoritos") if allfav else _("♥ Agregar a favoritos"))
                             + (f" ({len(targets)})" if len(targets) > 1 else ""))
        for k in ("open", "fav_add", None, "copy", "copy_v", "move", None, "copy_clip", "cut_clip", "paste_clip", "copy_path", None,
                  "rename", "batch", None, "perms", "props", "hash", "pkg_new", None, "trash", "delete", None, "new_folder", "new_file", "terminal"):
            if k is None:
                m.addSeparator()
            else:
                m.addAction(A[k])
        m.exec_(view.viewport().mapToGlobal(pos))

    # ---------------- tema ----------------
    def resolve_theme(self, theme_id):
        """Tema a usar para un id (Sistema → HF Azul claro u oscuro según el sistema operativo)."""
        theme_id = temas.LEGACY.get(theme_id, theme_id)
        if theme_id == temas.SYSTEM_ID:
            return temas.find(temas.HF_BLUE_DARK if system_prefers_dark() else temas.HF_BLUE)
        return temas.find(theme_id) or temas.find(temas.HF_BLUE)

    def apply_theme(self, theme_id):
        global CURRENT_THEME
        theme_id = temas.LEGACY.get(theme_id, theme_id)
        t = self.resolve_theme(theme_id)
        if t is None or (not theme_id == temas.SYSTEM_ID and temas.find(theme_id) is None):
            theme_id = temas.SYSTEM_ID
            t = self.resolve_theme(theme_id)
        self.theme = theme_id
        CURRENT_THEME = t
        app = QApplication.instance()
        app.setStyle(QStyleFactory.create("Fusion"))
        app.setPalette(temas.palette(t))
        self.dark = t["dark"]
        c = t["colors"]
        qss = temas.stylesheet(t, indicator_dir())
        qss += (f"QWidget#titulo_panel {{ background: {temas.mix(c['window'], c['header_bg'], 0.6)}; }}\n"
                "QToolButton#cerrar_panel:hover { background: #c0392b; border-color: #c0392b; }\n")
        qss += (f"QTreeView#arbol_carpetas {{ background: {c['tree_bg']}; color: {c['tree_text']}; }}\n"
                f"QListWidget#lista_unidades, QListWidget#lista_favoritos {{ background: {c['tree_bg']}; "
                f"color: {c['tree_text']}; }}\n")
        idir = indicator_dir()
        if idir:
            fn = os.path.join(idir, f"cerrar_{c['tab_text'].lstrip('#')}.svg")
            try:
                if not os.path.exists(fn):
                    with open(fn, "w") as fh:
                        fh.write("<svg xmlns='http://www.w3.org/2000/svg' width='16' height='16'><path d='M4.5 4.5l7 7M11.5 4.5l-7 7' "
                                 f"stroke='{c['tab_text']}' stroke-width='1.8' stroke-linecap='round'/></svg>")
                qss += (f"QTabBar::close-button {{ image: url({fn.replace(chr(92), '/')}); subcontrol-position: right; }}\n"
                        f"QTabBar::close-button:hover {{ background: {temas.mix(c['tab_bg'], c['accent'], 0.35)}; "
                        "border-radius: 3px; }\n")
            except OSError:
                pass
        app.setStyleSheet(qss)
        if hasattr(self, "brand_lbl"):
            self.brand_lbl.setText(f"HF <b style='color:{c['brand']}'>File Explorer</b>")
        f = t.get("font") or {}
        if f.get("family") and f.get("size"):
            from PyQt5.QtGui import QFont
            font = QFont(f["family"], int(f["size"]))
            font.setBold(bool(f.get("bold")))
            for p in getattr(self, "panes", []):
                for i in range(p.tabs.count()) if hasattr(p, "tabs") else []:
                    w = p.tabs.widget(i)
                    if hasattr(w, "view"):
                        w.view.setFont(font)
            self._theme_font = True
        elif getattr(self, "_theme_font", False):
            for p in getattr(self, "panes", []):
                for i in range(p.tabs.count()) if hasattr(p, "tabs") else []:
                    w = p.tabs.widget(i)
                    if hasattr(w, "view"):
                        w.view.setFont(QApplication.font())
            self._theme_font = False
        retint_icons(self)
        for w in QApplication.topLevelWidgets():
            if w is not self:
                retint_icons(w)
        self.update_active_style()
        for p in getattr(self, "panes", []):
            for v in p.findChildren(QAbstractItemView):
                v.viewport().update()
        if hasattr(self, "fav_panel"):
            self.fav_panel.list and self.fav_panel.refresh()
        if hasattr(self, "drives_panel"):
            self.drives_panel.refresh(force=True)
        if hasattr(self, "shield_btn"):
            self.update_shield()
        if hasattr(self, "theme_group"):
            self._fill_theme_menu()

    def _fill_theme_menu(self):
        m = self.theme_menu
        m.clear()
        for a in self.theme_group.actions():
            self.theme_group.removeAction(a)
        items = [(temas.SYSTEM_ID, _("Sistema (claro u oscuro según el equipo)"))]
        user = []
        for t in temas.all_themes():
            (items if t.get("builtin") else user).append((t["id"], _(t["name"]) if t.get("builtin") else t["name"]))

        def add(tid, label):
            a = QAction(label, self, checkable=True)
            a.setChecked(tid == self.theme)
            a.triggered.connect(lambda _, tid=tid: self.apply_theme(tid))
            self.theme_group.addAction(a)
            m.addAction(a)
        for tid, label in items:
            add(tid, label)
        if user:
            m.addSection(_("Mis temas"))
            for tid, label in user:
                add(tid, label)
        m.addSeparator()
        m.addAction(std_icon("palette"), _("Administrar temas…"), self.manage_themes)
        m.addAction(std_icon("download"), _("Importar tema (Directory Opus .dlt o .hftema)…"),
                    lambda: self.manage_themes(action="import"))
        m.addAction(std_icon("web"), _("Buscar temas de Directory Opus en internet"),
                    lambda: QDesktopServices.openUrl(QUrl(OPUS_THEMES_URL)))

    def manage_themes(self, action=None):
        dlg = ThemeManager(self)
        if action == "import":
            QTimer.singleShot(0, dlg.import_file)
        dlg.exec_()
        self._fill_theme_menu()

    # ---------------- ayuda ----------------
    def show_shortcuts(self):
        txt = _("""<table cellpadding=3>
<tr><td><b>Tab</b></td><td>Cambiar de panel</td></tr>
<tr><td><b>Enter / doble clic</b></td><td>Abrir carpeta o archivo</td></tr>
<tr><td><b>Retroceso, Alt+↑</b></td><td>Subir a la carpeta padre</td></tr>
<tr><td><b>Alt+← / Alt+→</b></td><td>Atrás / Adelante</td></tr>
<tr><td><b>Ctrl+L</b></td><td>Escribir ruta</td></tr>
<tr><td><b>Ctrl+T / Ctrl+W</b></td><td>Nueva pestaña / Cerrar pestaña</td></tr>
<tr><td><b>F2</b></td><td>Renombrar (con varios seleccionados: renombrado masivo)</td></tr>
<tr><td><b>Ctrl+M</b></td><td>Renombrado masivo</td></tr>
<tr><td><b>F3</b></td><td>Mostrar/ocultar Visor</td></tr>
<tr><td><b>Ctrl+1 / Ctrl+2 / Ctrl+3</b></td><td>Mostrar/ocultar paneles Propiedades / Metadatos / Hash</td></tr>
<tr><td><b>Ctrl+Shift+0</b></td><td>Restablecer el diseño de columnas</td></tr>
<tr><td><b>Mover paneles</b></td><td>Arrastre el título de cualquier panel (incluidos Panel 1 y Panel 2) a cualquier orilla o sobre otro panel para ponerlo en pestañas. Doble clic en el título = flotante / volver a acoplar</td></tr>
<tr><td><b>Ctrl+Shift+9</b></td><td>Mostrar todos los paneles</td></tr>
<tr><td><b>Ctrl+Z</b></td><td>Deshacer último renombrado (también masivo)</td></tr>
<tr><td><b>Ctrl+,</b></td><td>Preferencias</td></tr>
<tr><td><b>F4</b></td><td>Permisos y propietario</td></tr>
<tr><td><b>F5 / Shift+F5</b></td><td>Copiar al otro panel / Copia verificada con SHA-256</td></tr>
<tr><td><b>F6</b></td><td>Mover al otro panel</td></tr>
<tr><td><b>F7</b></td><td>Nueva carpeta</td></tr>
<tr><td><b>Supr / F8</b></td><td>Enviar a la papelera</td></tr>
<tr><td><b>Shift+Supr</b></td><td>Eliminar permanentemente</td></tr>
<tr><td><b>F9</b></td><td>Abrir terminal en la carpeta</td></tr>
<tr><td><b>F10 / Ctrl+Shift+H</b></td><td>Calcular hash de la selección</td></tr>
<tr><td><b>Alt+Enter</b></td><td>Propiedades y metadatos (MAC + creación)</td></tr>
<tr><td><b>Ctrl+H</b></td><td>Mostrar archivos ocultos</td></tr>
<tr><td><b>Ctrl+Shift+F</b></td><td>Incluir subcarpetas: todos los archivos en una lista</td></tr>
<tr><td><b>Ctrl+F</b></td><td>Buscar archivos (nombre y contenido)</td></tr>
<tr><td><b>Ctrl+E</b></td><td>Exportar listado forense de la carpeta</td></tr>
<tr><td><b>Ctrl+K</b></td><td>Comparar paneles</td></tr>
<tr><td><b>Ctrl+Shift+L</b></td><td>Proteger/desproteger panel (solo lectura)</td></tr>
<tr><td><b>Ctrl+Shift+I</b></td><td>Copia forense bit a bit (imagen o clon) con acta y bitácora</td></tr>
<tr><td><b>Ctrl+Shift+E</b></td><td>Extracción forense de archivos con manifiesto de hashes, acta y bitácora</td></tr>
<tr><td><b>Ctrl+Shift+P</b></td><td>Crear paquete .hfx para HexaForensic o BioClave</td></tr>
<tr><td><b>Ctrl+U</b></td><td>Intercambiar paneles</td></tr>
<tr><td><b>Ctrl+=</b></td><td>El otro panel muestra esta misma carpeta</td></tr>
<tr><td><b>Ctrl+I / Ctrl++</b></td><td>Invertir selección / Seleccionar por patrón</td></tr>
<tr><td><b>Ctrl+C / X / V</b></td><td>Copiar / Cortar / Pegar (compatible con el explorador de Ubuntu)</td></tr>
<tr><td><b>Ctrl+D / clic en ♡</b></td><td>Agregar o quitar de favoritos (carpeta seleccionada o la actual)</td></tr>
<tr><td><b>Ctrl+4</b></td><td>Panel de Favoritos (acoplable a izquierda/derecha o flotante)</td></tr>
<tr><td><b>Unidades externas</b></td><td>Memorias USB, CD/DVD, discos duros externos y tarjetas se abren en una pestaña con 🔒 (solo lectura). El escudo 🛡 de la barra de estado muestra si la protección está activa y permite cambiarla. Menú Unidades: proteger, montar en solo lectura, desmontar o expulsar</td></tr>
<tr><td><b>Arrastrar</b></td><td>Copia; con Shift al soltar, mueve</td></tr>
</table>""")
        QMessageBox.information(self, _("Atajos de teclado"), txt)

    def about(self):
        repo = APP_REPO.replace("https://", "")
        link = lambda url, text: f"<a href='{url}'>{html.escape(text)}</a>"
        dlg = QDialog(self)
        dlg.setWindowTitle(_("Acerca de {APP_NAME}").format(APP_NAME=APP_NAME))
        icon = QLabel()
        icon.setPixmap(app_icon().pixmap(72, 72))
        icon.setAlignment(Qt.AlignTop)
        text = QLabel()
        text.setTextFormat(Qt.RichText)
        text.setWordWrap(True)
        text.setOpenExternalLinks(True)
        text.setMinimumWidth(480)
        text.setText(
            f"<h3>{APP_NAME}</h3><p>" + _("Versión {v}").format(v=APP_VERSION) + "</p>"
            "<p><b>" + _("Desarrollado por:") + f"</b><br>{APP_AUTHOR}<br>{APP_AUTHOR_ROLE}<br>"
            f"{link(APP_WEB, APP_WEB.replace('https://', ''))} · {link('mailto:' + APP_EMAIL, APP_EMAIL)}</p>"
            "<p>" + _("Explorador de archivos seguro para Linux y Windows: doble panel, hash, copia verificada, "
                      "unidades USB protegidas en solo lectura, copia y extracción forense con acta y bitácora, "
                      "y Certificación Digital Hash.") + "</p>"
            "<p>" + _("Parte de <b>Hexa Forensic Framework</b>, junto con HexaForensic y BioClave. "
                      "Cada programa funciona por separado y se pasan información con paquetes .hfx.")
            + f"<br>{link('https://hexaforensic.com', 'hexaforensic.com')}</p>"
            "<p>" + _("Software libre bajo la licencia <b>GPL-3.0 o posterior</b>.") + "<br>"
            + _("Código fuente:") + f" {link(APP_REPO, repo)}<br>"
            + _("Manual:") + f" {link(APP_REPO + '/wiki', repo + '/wiki')}<br>"
            + _("Descargas y actualizaciones:") + f" {link(APP_REPO + '/releases/latest', repo + '/releases')}<br>"
            + _("Errores y sugerencias:") + f" {link(APP_REPO + '/issues', repo + '/issues')}</p>"
            "<p><small>" + _("La protección de panel es a nivel de la aplicación; para evidencia original "
                             "use además un bloqueador de escritura o monte la unidad como solo lectura.") + "</small></p>")
        row = QHBoxLayout()
        row.addWidget(icon)
        row.addWidget(text, 1)
        lay = QVBoxLayout(dlg)
        lay.setSizeConstraint(QVBoxLayout.SetFixedSize)
        lay.addLayout(row)
        bb = QDialogButtonBox(QDialogButtonBox.Ok)
        bb.accepted.connect(dlg.accept)
        lay.addWidget(bb)
        dlg.exec_()

    # ---------------- persistencia ----------------
    def _restore(self):
        s = self.settings
        for pane, key in ((self.left, "left"), (self.right, "right")):
            paths = s.value(f"{key}_tabs", [], type=list) or [os.path.expanduser("~")]
            for p in paths:
                pane.add_tab(p if os.path.isdir(p) else os.path.expanduser("~"), activate=False)
            pane.tabs.setCurrentIndex(min(s.value(f"{key}_cur", 0, type=int), pane.tabs.count() - 1))
            pane.set_locked(s.value(f"{key}_locked", False, type=bool))
        g = s.value("geometry")
        if g:
            self.restoreGeometry(g)
        st = s.value("state_v5")
        self.apply_layout(self.layout_name)
        if st:
            self.restoreState(st)

    def closeEvent(self, e):
        self.save_settings()
        if self.prefs["usb_background"] and not self.quitting:
            e.ignore()
            self.hide()
            if self.tray and not self._tray_hint_shown:
                self._tray_hint_shown = True
                self.notify(_("Sigue vigilando unidades USB"),
                            _("La aplicación quedó en segundo plano. Use el ícono de la bandeja o Salir (Ctrl+Q) para cerrarla."))
            return
        for pane in self.panes:
            for t in pane.tab_list():
                if t.flat_worker:
                    t.flat_worker.cancel()
                    t.flat_worker.wait(2000)
        for pnl in (self.props_panel, self.meta_panel, self.hash_panel):
            pnl.stop_all()
        if getattr(self, "cdh_window", None) is not None:
            self.cdh_window.close()
        for disk, lg in list(self.device_logs.items()):
            lg.close(_("Programa cerrado; fin de la bitácora"))
        self.device_logs.clear()
        if self.general_log is not None:
            self.general_log.close(_("Programa cerrado"))
            self.general_log = None
        for w in list(self.workers):
            w.cancel()
            w.wait(3000)
        for w in list(self.cmd_workers):
            w.wait(3000)
        self.usb.stop()
        if self.tray:
            self.tray.hide()
        super().closeEvent(e)
        QApplication.quit()

    def set_language(self, code):
        """Guarda el idioma y reinicia el programa para aplicarlo."""
        self.settings.setValue("language", code)
        self.settings.sync()
        new = i18n.closest(code) if code != "auto" else i18n.system_language()
        if new == i18n.current:
            return
        if QMessageBox.question(
                self, APP_NAME,
                _("El idioma se aplicará al reiniciar el programa. ¿Reiniciar ahora?") + "\n\n"
                + "The language will change after restarting. Restart now?") == QMessageBox.Yes:
            self.restart_app()

    def restart_app(self):
        self.save_settings()
        from PyQt5.QtNetwork import QLocalServer
        QLocalServer.removeServer(f"hf-file-explorer-{getpass.getuser()}")
        args = [a for a in sys.argv[1:] if a != "--bandeja"]
        if getattr(sys, "frozen", False):          # ejecutable de Windows
            srv = getattr(QApplication.instance(), "_hf_server", None)
            if srv:
                srv.close()                        # libera la instancia única antes de abrir la nueva
            subprocess.Popen([sys.executable] + args)
            QApplication.instance().quit()
            return
        script = os.path.abspath(sys.argv[0])
        os.execv(sys.executable, [sys.executable, script] + args)

    def save_settings(self):
        s = self.settings
        for pane, key in ((self.left, "left"), (self.right, "right")):
            s.setValue(f"{key}_tabs", [t.path for t in pane.tab_list()])
            s.setValue(f"{key}_cur", pane.tabs.currentIndex())
            s.setValue(f"{key}_locked", pane.locked)
        s.setValue("geometry", self.saveGeometry())
        s.setValue("state_v5", self.saveState())
        s.setValue("layout", self.layout_name)
        for k, v in self.prefs.items():
            s.setValue(f"pref_{k}", v)
        s.setValue("show_hidden", self.show_hidden)
        s.setValue("favorites", self.favorites)
        s.setValue("fav_names", json.dumps(self.fav_names))
        s.setValue("perito", self.perito)
        s.setValue("theme", self.theme)
        s.sync()


def _unhandled(tipo, valor, tb):
    """Un error inesperado se informa sin cerrar el programa (PyQt lo cerraría por defecto)."""
    import traceback
    texto = "".join(traceback.format_exception(tipo, valor, tb))
    sys.stderr.write(texto)
    try:
        d = os.path.join(os.path.expanduser("~"), ".cache", "hf-file-explorer")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "errores.log"), "a", encoding="utf-8") as f:
            f.write(f"--- {datetime.datetime.now().isoformat()} {APP_NAME} {APP_VERSION}\n{texto}\n")
    except OSError:
        pass


def use_system_title_bar():
    """En Ubuntu con Wayland, Qt 5 dibuja su propia barra de título con botones diminutos
    (minimizar, maximizar, cerrar). Se usa XWayland para que GNOME ponga su barra normal,
    con botones de tamaño y estilo del sistema. Si el usuario fijó QT_QPA_PLATFORM, se respeta."""
    if IS_WINDOWS or sys.platform == "darwin" or os.environ.get("QT_QPA_PLATFORM"):
        return
    wayland = os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland" or os.environ.get("WAYLAND_DISPLAY")
    if wayland and os.environ.get("DISPLAY"):
        os.environ["QT_QPA_PLATFORM"] = "xcb"


def main():
    sys.excepthook = _unhandled
    use_system_title_bar()
    if IS_WINDOWS:     # icono propio en la barra de tareas de Windows
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("hectorfe.HFFileExplorer")
        except Exception:
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName("HectorFuentes")
    app.setDesktopFileName("mx.hectorfe.HFFileExplorer")
    app.setWindowIcon(app_icon())
    i18n.install_qt_translator(app)
    MainWindow._default_style = app.style().objectName()
    from PyQt5.QtNetwork import QLocalServer, QLocalSocket
    background = "--bandeja" in sys.argv
    start = [a for a in sys.argv[1:] if os.path.isdir(a)]
    name = f"hf-file-explorer-{getpass.getuser()}"
    sock = QLocalSocket()
    sock.connectToServer(name)
    if sock.waitForConnected(500):
        # Ya hay una instancia abierta: pedirle que se muestre y salir
        if not background:
            if IS_WINDOWS:
                try:      # permite que la ventana ya abierta pase al frente
                    import ctypes
                    ctypes.windll.user32.AllowSetForegroundWindow(-1)
                except Exception:
                    pass
            token = os.environ.get("DESKTOP_STARTUP_ID") or os.environ.get("XDG_ACTIVATION_TOKEN") or ""
            sock.write(("show\t" + (os.path.abspath(start[0]) if start else "") + "\t" + token).encode())
            sock.flush()
            sock.waitForBytesWritten(1000)
        sock.disconnectFromServer()
        return
    QLocalServer.removeServer(name)
    server = QLocalServer()
    server.listen(name)
    app._hf_server = server
    app.setQuitOnLastWindowClosed(False)
    w = MainWindow()

    def incoming():
        c = server.nextPendingConnection()
        if c:
            c.readyRead.connect(lambda c=c: w.handle_message(bytes(c.readAll()).decode(errors="replace")))
    server.newConnection.connect(incoming)
    if background and not w.prefs["usb_background"]:
        set_autostart(False)
        return
    if not background:
        w.show()
    if start:
        w.left.tab().navigate(start[0])
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
