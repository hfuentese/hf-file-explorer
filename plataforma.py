# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano
"""Diferencias entre sistemas operativos (Linux y Windows).

Todo lo que depende del sistema vive aquí, para que el resto del programa sea
igual en ambos: dueño de un archivo, fecha de creación, lectura sin alterar la
fecha de último acceso, papelera, terminal y nombres de archivo válidos.
"""

import functools
import os
import shutil
import subprocess
import sys

IS_WINDOWS = sys.platform.startswith("win")
IS_LINUX = sys.platform.startswith("linux")

try:                      # solo existen en Linux/Unix
    import pwd
    import grp
except ImportError:       # Windows
    pwd = grp = None

# Lectura binaria (Windows convierte saltos de línea si falta O_BINARY) y, en Linux,
# sin actualizar la fecha de último acceso cuando el sistema lo permite.
READ_FLAGS = os.O_RDONLY | getattr(os, "O_BINARY", 0)
NOATIME_FLAGS = READ_FLAGS | getattr(os, "O_NOATIME", 0)

# Caracteres que no se permiten en nombres de archivo
INVALID_NAME_CHARS = '\\/:*?"<>|' if IS_WINDOWS else "/"
WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                    *(f"LPT{i}" for i in range(1, 10))}


def open_noatime(path):
    """Abre un archivo en solo lectura binaria sin alterar el último acceso (cuando se puede)."""
    try:
        fd = os.open(path, NOATIME_FLAGS)
    except PermissionError:
        fd = os.open(path, READ_FLAGS)
    return os.fdopen(fd, "rb")


def access(path, mode):
    """os.access sin seguir enlaces simbólicos cuando el sistema lo permite (Windows no)."""
    if os.access in os.supports_follow_symlinks:
        return os.access(path, mode, follow_symlinks=False)
    return os.access(path, mode)


def name_is_valid(name):
    if not name or name in (".", "..") or "\0" in name:
        return False
    if any(c in name for c in INVALID_NAME_CHARS):
        return False
    if IS_WINDOWS:
        if name.rstrip(" .") != name or name.split(".")[0].upper() in WINDOWS_RESERVED:
            return False
    return True


# ---------------------------------------------------------------- dueño del archivo
@functools.lru_cache(maxsize=8192)
def _windows_owner(path):
    """Dueño del archivo en Windows (DOMINIO\\usuario) con la API de seguridad."""
    try:
        import ctypes
        from ctypes import wintypes
        advapi = ctypes.WinDLL("advapi32", use_last_error=True)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        OWNER_SECURITY_INFORMATION = 1
        SE_FILE_OBJECT = 1
        sid = ctypes.c_void_p()
        sd = ctypes.c_void_p()
        r = advapi.GetNamedSecurityInfoW(ctypes.c_wchar_p(path), SE_FILE_OBJECT, OWNER_SECURITY_INFORMATION,
                                         ctypes.byref(sid), None, None, None, ctypes.byref(sd))
        if r != 0:
            return ""
        try:
            name = ctypes.create_unicode_buffer(256)
            dom = ctypes.create_unicode_buffer(256)
            nl, dl = wintypes.DWORD(256), wintypes.DWORD(256)
            use = wintypes.DWORD()
            if advapi.LookupAccountSidW(None, sid, name, ctypes.byref(nl), dom, ctypes.byref(dl), ctypes.byref(use)):
                return f"{dom.value}\\{name.value}" if dom.value else name.value
            return ""
        finally:
            kernel.LocalFree(sd)
    except Exception:
        return ""


def owner_of(st, path=None):
    """«usuario:grupo» en Linux; «DOMINIO\\usuario» en Windows."""
    if IS_WINDOWS:
        return _windows_owner(path) if path else ""
    try:
        u = pwd.getpwuid(st.st_uid).pw_name
    except (KeyError, AttributeError):
        u = str(st.st_uid)
    try:
        g = grp.getgrgid(st.st_gid).gr_name
    except (KeyError, AttributeError):
        g = str(st.st_gid)
    return f"{u}:{g}"


# ---------------------------------------------------------------- fechas
def birth_time(path, st=None):
    """Fecha de creación del archivo, o None si el sistema no la registra."""
    try:
        st = st or os.stat(path)
        bt = getattr(st, "st_birthtime", None)
        if bt:
            return bt
    except OSError:
        return None
    if IS_WINDOWS:
        return st.st_ctime            # en Windows, st_ctime es la fecha de creación
    try:
        r = subprocess.run(["stat", "-c", "%W", "--", path], capture_output=True, text=True, timeout=5)
        v = r.stdout.strip()
        if r.returncode == 0 and v not in ("", "0", "-", "?"):
            return float(v)
    except Exception:
        pass
    return None


def change_time(st):
    """Fecha de cambio de metadatos (ctime). Windows no la expone: devuelve None."""
    return None if IS_WINDOWS else st.st_ctime


# ---------------------------------------------------------------- papelera y terminal
def move_to_trash(path):
    """Envía a la papelera. Devuelve '' si salió bien o el mensaje de error."""
    if IS_WINDOWS:
        from PyQt5.QtCore import QFile
        res = QFile.moveToTrash(path)
        ok = res[0] if isinstance(res, tuple) else bool(res)
        return "" if ok else path
    try:
        r = subprocess.run(["gio", "trash", "--", path], capture_output=True, text=True)
        return "" if r.returncode == 0 else f"{path}: {r.stderr.strip()}"
    except FileNotFoundError:
        return None                  # no hay 'gio'


def open_terminal(path):
    if IS_WINDOWS:
        flags = getattr(subprocess, "CREATE_NEW_CONSOLE", 0)
        if shutil.which("wt"):
            subprocess.Popen(["wt", "-d", path])
        elif shutil.which("powershell"):
            subprocess.Popen(["powershell", "-NoExit"], cwd=path, creationflags=flags)
        else:
            subprocess.Popen(["cmd", "/K"], cwd=path, creationflags=flags)
        return True
    cands = [["gnome-terminal", f"--working-directory={path}"],
             ["konsole", "--workdir", path],
             ["xfce4-terminal", f"--working-directory={path}"],
             ["x-terminal-emulator"], ["xterm"]]
    for c in cands:
        if shutil.which(c[0]):
            subprocess.Popen(c, cwd=path)
            return True
    return False


def resource_dirs(module_file):
    """Carpetas donde buscar recursos (idiomas, icono): junto al código y, si es un
    ejecutable de PyInstaller, en su carpeta interna."""
    dirs = [os.path.dirname(os.path.abspath(module_file))]
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        dirs.insert(0, meipass)
    return dirs


def bring_to_front(win_id, startup_id=""):
    """Pone al frente una ventana ya abierta cuando se intenta abrir el programa otra vez.
    En Linux (X11/XWayland) pide la activación al gestor de ventanas como lo hace un panel
    o la barra de tareas (_NET_ACTIVE_WINDOW con origen «pager»), que GNOME sí respeta;
    así no aparece el aviso «HF File Explorer está listo». En Windows no hace nada aquí:
    la segunda instancia ya autorizó el cambio con AllowSetForegroundWindow."""
    if IS_WINDOWS or sys.platform == "darwin":
        return False
    try:
        import ctypes
        import ctypes.util
        lib = ctypes.util.find_library("X11")
        if not lib or not os.environ.get("DISPLAY"):
            return False
        x = ctypes.cdll.LoadLibrary(lib)
        x.XOpenDisplay.restype = ctypes.c_void_p
        x.XOpenDisplay.argtypes = [ctypes.c_char_p]
        x.XInternAtom.restype = ctypes.c_ulong
        x.XInternAtom.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int]
        x.XDefaultRootWindow.restype = ctypes.c_ulong
        x.XDefaultRootWindow.argtypes = [ctypes.c_void_p]
        x.XSendEvent.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_long, ctypes.c_void_p]
        x.XFlush.argtypes = [ctypes.c_void_p]
        x.XCloseDisplay.argtypes = [ctypes.c_void_p]
        x.XRaiseWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
        x.XMapRaised.argtypes = [ctypes.c_void_p, ctypes.c_ulong]

        class XClientMessageEvent(ctypes.Structure):
            _fields_ = [("type", ctypes.c_int), ("serial", ctypes.c_ulong), ("send_event", ctypes.c_int),
                        ("display", ctypes.c_void_p), ("window", ctypes.c_ulong), ("message_type", ctypes.c_ulong),
                        ("format", ctypes.c_int), ("data", ctypes.c_long * 5)]

        class XEvent(ctypes.Union):
            _fields_ = [("xclient", XClientMessageEvent), ("pad", ctypes.c_long * 24)]

        dpy = x.XOpenDisplay(None)
        if not dpy:
            return False
        try:
            ts = 0
            if "_TIME" in startup_id:
                try:
                    ts = int(startup_id.rsplit("_TIME", 1)[1].split("_")[0])
                except ValueError:
                    ts = 0
            root = x.XDefaultRootWindow(dpy)
            ev = XEvent()
            ev.xclient.type = 33                      # ClientMessage
            ev.xclient.send_event = 1
            ev.xclient.display = dpy
            ev.xclient.window = int(win_id)
            ev.xclient.message_type = x.XInternAtom(dpy, b"_NET_ACTIVE_WINDOW", 0)
            ev.xclient.format = 32
            ev.xclient.data[0] = 2                    # origen: «pager» (como la barra de tareas)
            ev.xclient.data[1] = ts
            ev.xclient.data[2] = 0
            mask = (1 << 20) | (1 << 19)              # SubstructureRedirect | SubstructureNotify
            if startup_id:
                # Termina el aviso de inicio de la segunda instancia (el «cargando…» del lanzador)
                x.XCreateSimpleWindow.restype = ctypes.c_ulong
                x.XCreateSimpleWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.c_int, ctypes.c_int,
                                                  ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_ulong,
                                                  ctypes.c_ulong]
                x.XDestroyWindow.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
                tmp = x.XCreateSimpleWindow(dpy, root, -100, -100, 1, 1, 0, 0, 0)
                msg = ('remove: ID="' + startup_id.replace('"', '') + '"').encode() + b"\0"
                begin = x.XInternAtom(dpy, b"_NET_STARTUP_INFO_BEGIN", 0)
                more = x.XInternAtom(dpy, b"_NET_STARTUP_INFO", 0)
                for i in range(0, len(msg), 20):
                    sev = XEvent()
                    sev.xclient.type = 33
                    sev.xclient.send_event = 1
                    sev.xclient.display = dpy
                    sev.xclient.window = tmp
                    sev.xclient.message_type = begin if i == 0 else more
                    sev.xclient.format = 8
                    chunk = msg[i:i + 20].ljust(20, b"\0")
                    ctypes.memmove(ctypes.addressof(sev.xclient.data), chunk, 20)
                    x.XSendEvent(dpy, root, 0, 1 << 22, ctypes.byref(sev))   # PropertyChangeMask
                x.XFlush(dpy)
                x.XDestroyWindow(dpy, tmp)
            x.XMapRaised(dpy, int(win_id))
            x.XSendEvent(dpy, root, 0, mask, ctypes.byref(ev))
            x.XFlush(dpy)
            return True
        finally:
            x.XCloseDisplay(dpy)
    except Exception:
        return False
