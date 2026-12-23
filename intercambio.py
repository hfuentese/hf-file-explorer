# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano <perito@hectorfe.com>
"""Paquete de intercambio .hfx de la familia HexaForensic, BioClave y HF File Explorer.

Es un ZIP con ``intercambio.json`` (programa de origen, datos del caso y SHA-256 de cada
archivo) y los archivos en ``archivos/``. Cada programa lleva su propia copia de este lector
y ninguno necesita tener instalados los otros. Formato: docs/15-intercambio.md.

Los hashes detectan daños y cambios accidentales. No son una firma: quien altere un paquete a
propósito puede recalcularlos. Por eso conviene anotar el SHA-256 del .hfx al entregarlo.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
import zipfile
from datetime import datetime

FORMAT = "hf-intercambio"
VERSION = 1
EXT = ".hfx"
MANIFEST = "intercambio.json"
PREFIX = "archivos/"
CHUNK = 1024 * 1024
MAX_MANIFEST = 64 * 1024 * 1024
STORED = {".zip", ".hfx", ".gz", ".7z", ".rar", ".jpg", ".jpeg", ".png", ".heic", ".webp", ".mp4", ".mov", ".mp3", ".m4a", ".pdf"}


class PackageError(Exception):
    """``code``: motivo (para traducirlo en la interfaz). ``name``: archivo afectado, si lo hay."""

    TEXT = {"not_package": "El archivo no es un paquete .hfx",
            "newer": "El paquete se creó con una versión más nueva: actualiza el programa",
            "manifest": "El índice del paquete está dañado",
            "unsafe": "El paquete contiene una ruta no permitida",
            "empty": "No hay archivos para el paquete",
            "changed": "Un archivo cambió mientras se leía",
            "altered": "El archivo no coincide con su SHA-256",
            "exists": "Ya existe un archivo con ese nombre",
            "cancelled": "Cancelado"}

    def __init__(self, code: str, name: str = ""):
        super().__init__(self.TEXT.get(code, code) + (f": {name}" if name else ""))
        self.code, self.name = code, name


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def safe_path(rel: str) -> str:
    """Ruta dentro de archivos/ sin caracteres que Windows no admite ni componentes peligrosos."""
    parts = []
    for p in rel.replace("\\", "/").split("/"):
        p = re.sub(r'[<>:"|?*\x00-\x1f]', "_", p).rstrip(". ")
        if re.fullmatch(r"(con|prn|aux|nul|com\d|lpt\d)(\..*)?", p, re.I):
            p = "_" + p
        if p:
            parts.append(p)
    return "/".join(parts) or "archivo"


def _is_safe(path) -> bool:
    return isinstance(path, str) and path.startswith(PREFIX) and path == PREFIX + safe_path(path[len(PREFIX):])


def create(dest, app: str, version: str, case: dict, items: list[dict], opener=None, progress=None, cancelled=None) -> dict:
    """Crea el paquete y lo relee para comprobarlo. Devuelve el índice más ``sha256`` del .hfx.

    Cada elemento de ``items``: ``ruta`` (relativa, dentro del paquete), ``origen`` (ruta en disco o
    bytes) y, si se conocen, ``tipo``, ``modificado`` y ``procedencia``.
    """
    if not items:
        raise PackageError("empty")
    dest = os.fspath(dest)
    if os.path.exists(dest):
        raise PackageError("exists", os.path.basename(dest))
    opener = opener or (lambda p: open(p, "rb"))
    tmp = dest + ".parcial"
    used: set[str] = set()
    entries = []
    done = 0
    stamp = time.localtime()[:6]
    try:
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
            for it in items:
                path = _unique(PREFIX + safe_path(it["ruta"]), used)
                src = it["origen"]
                zi = zipfile.ZipInfo(path, stamp)
                zi.external_attr = 0o644 << 16
                zi.compress_type = zipfile.ZIP_STORED if os.path.splitext(path)[1].lower() in STORED else zipfile.ZIP_DEFLATED
                h, size = hashlib.sha256(), 0
                if isinstance(src, bytes):
                    h.update(src)
                    size = len(src)
                    z.writestr(zi, src)
                else:
                    with opener(src) as f, z.open(zi, "w", force_zip64=True) as out:
                        while chunk := f.read(CHUNK):
                            if cancelled and cancelled():
                                raise PackageError("cancelled")
                            h.update(chunk)
                            size += len(chunk)
                            out.write(chunk)
                            if progress:
                                progress(done + size)
                done += size
                e = {"ruta": path, "nombre": it["ruta"].replace("\\", "/").rsplit("/", 1)[-1], "tipo": it.get("tipo") or "archivo",
                     "bytes": size, "sha256": h.hexdigest()}
                for k in ("modificado", "procedencia"):
                    if it.get(k):
                        e[k] = it[k]
                entries.append(e)
            index = {"formato": FORMAT, "version": VERSION, "origen": {"aplicacion": app, "version": version},
                     "creado": now_iso(), "caso": {k: str(v) for k, v in case.items() if v}, "archivos": entries}
            z.writestr(zipfile.ZipInfo(MANIFEST, stamp), json.dumps(index, ensure_ascii=False, indent=2).encode("utf-8"))
        with Package(tmp) as p:
            for problem in p.verify(cancelled=cancelled).items():
                raise PackageError("changed", problem[0])
        if os.path.exists(dest):
            raise PackageError("exists", os.path.basename(dest))
        os.replace(tmp, dest)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    index["sha256"] = file_sha256(dest)
    return index


def _unique(path: str, used: set[str]) -> str:
    base, ext = os.path.splitext(path)
    n = 1
    while path.lower() in used:  # Windows no distingue mayúsculas
        n += 1
        path = f"{base} ({n}){ext}"
    used.add(path.lower())
    return path


def file_sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(CHUNK):
            h.update(chunk)
    return h.hexdigest()


class Package:
    """Lectura de un .hfx. Comprueba el índice al abrir; ``verify`` comprueba el contenido."""

    def __init__(self, path):
        try:
            self.zf = zipfile.ZipFile(path)
        except (OSError, zipfile.BadZipFile) as e:
            if isinstance(e, OSError):
                raise
            raise PackageError("not_package") from e
        try:
            self._load()
        except BaseException:
            self.zf.close()
            raise

    def _load(self):
        names = [i.filename for i in self.zf.infolist() if not i.is_dir()]
        if MANIFEST not in names:
            raise PackageError("not_package")
        if self.zf.getinfo(MANIFEST).file_size > MAX_MANIFEST:
            raise PackageError("manifest")
        try:
            self.index = json.loads(self.zf.read(MANIFEST).decode("utf-8-sig"))
        except (ValueError, zipfile.BadZipFile, NotImplementedError, RuntimeError) as e:
            raise PackageError("manifest") from e
        if not isinstance(self.index, dict) or self.index.get("formato") != FORMAT:
            raise PackageError("not_package")
        version = self.index.get("version")
        if not isinstance(version, int) or version < 1:
            raise PackageError("manifest")
        if version > VERSION:
            raise PackageError("newer")
        files = self.index.get("archivos")
        if not isinstance(files, list) or not all(isinstance(e, dict) for e in files) or \
                not all(isinstance(self.index.get(k, {}), dict) for k in ("origen", "caso")):
            raise PackageError("manifest")
        for e in files:
            if not _is_safe(e.get("ruta")):
                raise PackageError("unsafe", str(e.get("ruta")))
            if not isinstance(e.get("sha256"), str) or not isinstance(e.get("bytes"), int):
                raise PackageError("manifest")
        listed = [e["ruta"].lower() for e in files]
        if len(set(listed)) != len(listed) or len(set(names)) != len(names):
            raise PackageError("manifest")
        self.files = files
        self.names = set(names)

    @property
    def origin(self) -> str:
        o = self.index.get("origen") or {}
        return " ".join(str(o[k]) for k in ("aplicacion", "version") if o.get(k)) or "?"

    @property
    def case(self) -> dict:
        return self.index.get("caso") or {}

    def _copy(self, entry: dict, out=None, tick=None, cancelled=None) -> bool:
        """Lee un archivo completo; True si coincide con el índice."""
        h, size = hashlib.sha256(), 0
        try:
            with self.zf.open(entry["ruta"]) as f:
                while chunk := f.read(CHUNK):
                    if cancelled and cancelled():
                        raise PackageError("cancelled")
                    size += len(chunk)
                    if size > entry["bytes"]:
                        return False
                    h.update(chunk)
                    if out:
                        out.write(chunk)
                    if tick:
                        tick(len(chunk))
        except (zipfile.BadZipFile, EOFError, NotImplementedError, RuntimeError, ValueError):
            return False
        except Exception as e:  # zlib.error: datos comprimidos dañados
            if type(e).__name__ == "error":
                return False
            raise
        return size == entry["bytes"] and h.hexdigest() == entry["sha256"].lower()

    def verify(self, progress=None, cancelled=None) -> dict[str, str]:
        """{ruta: problema}: «missing» (falta), «altered» (no coincide) o «unlisted» (no está en el índice)."""
        problems, done = {}, 0

        def tick(n):
            nonlocal done
            done += n
            if progress:
                progress(done)
        for e in self.files:
            if e["ruta"] not in self.names:
                problems[e["ruta"]] = "missing"
            elif not self._copy(e, tick=tick, cancelled=cancelled):
                problems[e["ruta"]] = "altered"
        for n in sorted(self.names - {e["ruta"] for e in self.files} - {MANIFEST}):
            problems[n] = "unlisted"
        return problems

    def extract(self, entry: dict, folder) -> str:
        """Extrae un archivo comprobando su SHA-256. No sobrescribe ni deja archivos a medias."""
        dest = os.path.join(os.fspath(folder), *entry["ruta"][len(PREFIX):].split("/"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        try:
            with open(dest, "xb") as out:
                ok = entry["ruta"] in self.names and self._copy(entry, out)
        except FileExistsError as e:
            raise PackageError("exists", entry["ruta"]) from e
        if not ok:
            os.remove(dest)
            raise PackageError("altered", entry["ruta"])
        try:
            ts = datetime.fromisoformat(entry["modificado"]).timestamp()
            os.utime(dest, (ts, ts))
        except (KeyError, TypeError, ValueError, OSError, OverflowError):
            pass
        return dest

    def close(self):
        self.zf.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
