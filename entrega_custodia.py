# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano <perito@hectorfe.com>
"""
Copia de entrega con cadena de custodia (HF File Explorer).

Prepara una unidad USB para entregar evidencia:
  1. Si la unidad no está vacía, la borra de forma segura (1 a 3 pasadas) y la formatea
     (exFAT o FAT32) con adquisicion_helper.py (pkexec).
  2. Copia los archivos y carpetas elegidos conservando fechas y horas, sin modificar el
     origen (lectura con O_NOATIME), y calcula el hash de cada archivo al leerlo.
  3. Verifica cada copia releyéndola desde la unidad.
  4. Graba el manifiesto de hashes, el acta y la bitácora en la unidad y en la carpeta de
     donde se copiaron los archivos.
"""
import os
import csv
import html
import stat
import time
import shutil
import hashlib
import datetime
import subprocess

from PyQt5.QtCore import QThread, pyqtSignal, QUrl, QTimer
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit, QPushButton, QCheckBox, QComboBox,
    QGroupBox, QFileDialog, QMessageBox, QStackedWidget, QWidget, QScrollArea, QListWidget, QSpinBox,
    QAbstractItemView)

from i18n import _
from forense_adquisicion import (AuditLog, CaseBox, ProgressPage, HelperWorker, write_acta, seal_documents,
                                 sha256_of, hsize, now_str, stamp, safe_name, device_details, device_text,
                                 ALGO_TITLE, info_button)

COPY_CHUNK = 4 * 1024 * 1024
FAT32_MAX = 4 * 1024 ** 3 - 1
# Lo que los sistemas crean solos en una unidad: no cuenta para decidir si está vacía
SYSTEM_ENTRIES = {"System Volume Information", "$RECYCLE.BIN", "RECYCLER", ".Trashes", ".Spotlight-V100",
                  ".fseventsd", "lost+found", ".DS_Store", "desktop.ini", "Thumbs.db"}


def is_under(path, root):
    path, root = os.path.realpath(path), os.path.realpath(root)
    return path == root or path.startswith(root.rstrip(os.sep) + os.sep)


def disk_partitions(disk):
    """[(ruta, fs, punto de montaje)] de las particiones de un disco (o el disco mismo si no tiene)."""
    try:
        r = subprocess.run(["lsblk", "-lnpo", "NAME,TYPE,FSTYPE,MOUNTPOINT", disk], capture_output=True, text=True,
                           timeout=10)
    except (OSError, subprocess.SubprocessError):
        return []
    out = []
    for ln in r.stdout.splitlines():
        parts = ln.split(None, 3)
        if len(parts) >= 2 and parts[1] in ("part", "disk"):
            out.append((parts[0], parts[2] if len(parts) > 2 else "", parts[3] if len(parts) > 3 else ""))
    parts = [x for x in out if x[0] != disk]
    return parts or [x for x in out if x[2] or x[1]]


def drive_contents(mountpoints):
    """Archivos y bytes que hay en la unidad (sin contar lo que crea el sistema)."""
    files, size = 0, 0
    for mp in mountpoints:
        try:
            top = os.listdir(mp)
        except OSError:
            continue
        for name in top:
            if name in SYSTEM_ENTRIES or name.startswith(".Trash-"):
                continue
            p = os.path.join(mp, name)
            if os.path.isdir(p) and not os.path.islink(p):
                for root, ds, fs in os.walk(p):
                    for f in fs:
                        files += 1
                        try:
                            size += os.lstat(os.path.join(root, f)).st_size
                        except OSError:
                            pass
                if not os.listdir(p):
                    files += 1
            else:
                files += 1
                try:
                    size += os.lstat(p).st_size
                except OSError:
                    pass
    return files, size


def open_noatime(p):
    try:
        from plataforma import open_noatime as o
        return o(p)
    except ImportError:
        return open(p, "rb")


class CustodyCopyWorker(QThread):
    """Copia archivos y carpetas a la unidad de entrega con hash y verificación de cada archivo."""
    progress = pyqtSignal("qint64", "qint64", str)
    event = pyqtSignal(str)
    finished_ok = pyqtSignal(dict)

    def __init__(self, sources, dst, algos, verify):
        super().__init__()
        self.sources, self.dst, self.algos, self.verify = sources, dst, algos, verify
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def _plan(self):
        files, dirs, total, errors, used = [], [], 0, [], set()
        for src in self.sources:
            src = src.rstrip(os.sep) or os.sep
            top = os.path.basename(src) or "unidad"
            name, n = top, 2
            while name.lower() in used:
                name = f"{top} ({n})"
                n += 1
            used.add(name.lower())
            if os.path.isdir(src) and not os.path.islink(src):
                dirs.append((src, name))
                for root, ds, fs in os.walk(src, followlinks=False, onerror=lambda e: errors.append(str(e))):
                    ds.sort(key=str.lower)
                    rel_root = os.path.join(name, os.path.relpath(root, src)) if root != src else name
                    for d in ds:
                        dirs.append((os.path.join(root, d), os.path.normpath(os.path.join(rel_root, d))))
                    for f in sorted(fs, key=str.lower):
                        p = os.path.join(root, f)
                        try:
                            st = os.lstat(p)
                        except OSError as ex:
                            errors.append(f"{p}: {ex.strerror}")
                            continue
                        files.append((p, os.path.normpath(os.path.join(rel_root, f)), st))
                        if stat.S_ISREG(st.st_mode):
                            total += st.st_size
            else:
                try:
                    st = os.lstat(src)
                    files.append((src, name, st))
                    if stat.S_ISREG(st.st_mode):
                        total += st.st_size
                except OSError as ex:
                    errors.append(f"{src}: {ex.strerror}")
        return files, dirs, total, errors

    def run(self):
        rows = []
        files, dirs, total, errors = self._plan()
        self.event.emit(_("Inventario: {n} archivos, {n2} carpetas, {v}").format(n=len(files), n2=len(dirs), v=hsize(total)))
        for _src, rel in dirs:
            try:
                os.makedirs(os.path.join(self.dst, rel), exist_ok=True)
            except OSError as ex:
                errors.append(f"{rel}: {ex.strerror}")
        done, last = 0, 0.0
        for p, rel, st in files:
            if self._cancel:
                break
            out = os.path.join(self.dst, rel)
            row = {"ruta": rel.replace(os.sep, "/"), "origen": p, "tamano": st.st_size,
                   "modificado": now_str(st.st_mtime), "acceso": now_str(st.st_atime), "cambio": now_str(st.st_ctime),
                   "permisos": stat.filemode(st.st_mode), "verificacion": "", "fecha_copia": "", "error": ""}
            try:
                if not stat.S_ISREG(st.st_mode):
                    row["error"] = _("No es un archivo normal (omitido)")
                    rows.append(row)
                    continue
                if os.path.lexists(out):
                    raise OSError(17, _("Ya existe en la unidad"))
                hs = {a: hashlib.new(a) for a in self.algos}
                with open_noatime(p) as fi, open(out, "wb") as fo:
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
                        for h in hs.values():
                            h.update(b)
                        done += len(b)
                        if time.time() - last > 0.25:
                            last = time.time()
                            self.progress.emit(done, total, rel)
                    fo.flush()
                    os.fsync(fo.fileno())
                if self._cancel:
                    os.remove(out)
                    break
                # Fechas y horas del original (las tomadas ANTES de leerlo)
                os.utime(out, ns=(st.st_atime_ns, st.st_mtime_ns))
                for a, h in hs.items():
                    row[a] = h.hexdigest()
                got = os.stat(out).st_mtime
                row["fecha_copia"] = _("Conservada") if abs(got - st.st_mtime) <= 2 else \
                    _("Distinta: {v}").format(v=now_str(got))
                if self.verify:
                    vh = {a: hashlib.new(a) for a in self.algos}
                    with open(out, "rb") as f:
                        if hasattr(os, "posix_fadvise"):
                            try:      # se descarta la caché para leer lo que quedó grabado en la unidad
                                os.posix_fadvise(f.fileno(), 0, 0, os.POSIX_FADV_DONTNEED)
                            except OSError:
                                pass
                        for b in iter(lambda: f.read(COPY_CHUNK), b""):
                            for h in vh.values():
                                h.update(b)
                    ok = all(vh[a].hexdigest() == row[a] for a in self.algos)
                    row["verificacion"] = _("Coincide") if ok else _("NO COINCIDE")
                    if not ok:
                        errors.append(_("Hash distinto tras copiar: {rel}").format(rel=rel))
                    os.utime(out, ns=(st.st_atime_ns, st.st_mtime_ns))   # la relectura no cambia la fecha
            except OSError as ex:
                row["error"] = ex.strerror or str(ex)
                errors.append(f"{rel}: {row['error']}")
            rows.append(row)
        for src, rel in reversed(dirs):
            try:
                sst = os.lstat(src)
                os.utime(os.path.join(self.dst, rel), ns=(sst.st_atime_ns, sst.st_mtime_ns))
            except OSError:
                pass
        self.progress.emit(done, total, "")
        self.finished_ok.emit({"rows": rows, "errors": errors, "files": len(files), "dirs": len(dirs),
                               "bytes": done, "total": total, "cancelled": self._cancel})


class EntregaDialog(QDialog):
    TITLE = _("Copia de entrega con cadena de custodia")

    def __init__(self, main, d, sources):
        super().__init__(main)
        self.main = main
        self.d = d
        self.disk = d.get("disk") or d["path"]
        self.setWindowTitle(self.TITLE)
        self.resize(860, 760)
        self.helper = self.worker = self.audit = None
        self.mp = None
        outer = QVBoxLayout(self)
        self.stack = QStackedWidget()
        outer.addWidget(self.stack, 1)
        cfg = QWidget()
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setWidget(cfg)
        lay = QVBoxLayout(cfg)

        g0 = QGroupBox(_("Unidad de entrega (destino)"))
        f0 = QVBoxLayout(g0)
        name = d.get("label") or d.get("model") or os.path.basename(self.disk)
        self.dest_lbl = QLabel()
        self.dest_lbl.setWordWrap(True)
        f0.addWidget(QLabel(f"<b>{html.escape(name)}</b> · {html.escape(self.disk)} · {hsize(d.get('size') or 0)}"))
        f0.addWidget(self.dest_lbl)
        lay.addWidget(g0)

        g1 = QGroupBox(_("Archivos y carpetas a copiar (origen)"))
        v1 = QVBoxLayout(g1)
        self.list = QListWidget()
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.setMinimumHeight(120)
        v1.addWidget(self.list)
        row = QHBoxLayout()
        for text, slot in ((_("Agregar archivos…"), self._add_files), (_("Agregar carpeta…"), self._add_dir),
                           (_("Quitar"), self._remove)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            row.addWidget(b)
        row.addStretch()
        self.src_total = QLabel()
        row.addWidget(self.src_total)
        v1.addLayout(row)
        lay.addWidget(g1)

        g2 = QGroupBox(_("Preparación de la unidad"))
        f2 = QFormLayout(g2)
        wrow = QHBoxLayout()
        self.wipe = QCheckBox(_("Borrar de forma segura y formatear antes de copiar"))
        wrow.addWidget(self.wipe)
        wrow.addWidget(info_button(_(
            "Sobrescribe TODO el dispositivo (también el espacio libre y lo borrado) para que nada de lo que tenía "
            "se pueda recuperar; luego crea una partición y un sistema de archivos nuevos. Sin esta casilla, una unidad "
            "con datos solo se formatea (formato rápido). Necesita la contraseña de administrador."), self))
        wrow.addStretch()
        f2.addRow(wrow)
        self.passes = QSpinBox()
        self.passes.setRange(1, 3)
        self.passes.setValue(2)
        self.passes.setSuffix(_(" pasada(s)"))
        self.passes.setToolTip(_("1: ceros · 2: aleatorio y ceros · 3: aleatorio, aleatorio y ceros"))
        f2.addRow(_("Pasadas de borrado:"), self.passes)
        self.fs = QComboBox()
        if shutil.which("mkfs.exfat"):
            self.fs.addItem(_("exFAT (recomendado: archivos de más de 4 GB; Windows, Mac y Linux)"), "exfat")
        if shutil.which("mkfs.vfat"):
            self.fs.addItem(_("FAT32 (máxima compatibilidad; archivos de hasta 4 GB)"), "vfat")
        f2.addRow(_("Sistema de archivos:"), self.fs)
        self.label = QLineEdit("EVIDENCIA")
        self.label.setMaxLength(11)
        f2.addRow(_("Nombre de la unidad:"), self.label)
        self.quick_note = QLabel()
        self.quick_note.setWordWrap(True)
        self.quick_note.setStyleSheet("color: #d68910;")
        f2.addRow(self.quick_note)
        self.wipe.toggled.connect(self._prep_changed)
        lay.addWidget(g2)

        g3 = QGroupBox(_("Hash y verificación"))
        h3 = QHBoxLayout(g3)
        self.algos = {}
        for a, on in (("md5", True), ("sha1", False), ("sha256", True)):
            cb = QCheckBox(ALGO_TITLE[a])
            cb.setChecked(on)
            self.algos[a] = cb
            h3.addWidget(cb)
        self.verify = QCheckBox(_("Verificar cada archivo releyéndolo de la unidad"))
        self.verify.setChecked(True)
        h3.addWidget(self.verify)
        h3.addStretch()
        lay.addWidget(g3)
        self.case = CaseBox(getattr(main, "perito", ""), getattr(main, "settings", None))
        lay.addWidget(self.case)
        self.case.expediente.textChanged.connect(self._auto_label)
        lay.addStretch()
        self.stack.addWidget(sc)
        self.prog = ProgressPage()
        self.stack.addWidget(self.prog)

        bb = QHBoxLayout()
        self.open_btn = QPushButton(_("Abrir la unidad"))
        self.open_btn.hide()
        self.open_btn.clicked.connect(self._open_drive)
        self.acta_btn = QPushButton(_("Ver acta"))
        self.acta_btn.hide()
        self.acta_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.acta)))
        self.eject_btn = QPushButton(_("Expulsar la unidad"))
        self.eject_btn.hide()
        self.eject_btn.clicked.connect(self._eject)
        bb.addWidget(self.open_btn)
        bb.addWidget(self.acta_btn)
        bb.addWidget(self.eject_btn)
        bb.addStretch()
        self.start_btn = QPushButton(_("Iniciar copia de entrega"))
        self.start_btn.setDefault(True)
        self.start_btn.clicked.connect(self.start)
        self.cancel_btn = QPushButton(_("Cerrar"))
        self.cancel_btn.clicked.connect(self._cancel_or_close)
        bb.addWidget(self.start_btn)
        bb.addWidget(self.cancel_btn)
        outer.addLayout(bb)

        for s in sources:
            self._add(s)
        self._check_drive()

    # ---------- origen ----------
    def _add(self, p):
        p = os.path.abspath(p)
        if not os.path.exists(p):
            return
        for mp in self._target_mounts():
            if is_under(p, mp):
                return
        if p not in [self.list.item(i).text() for i in range(self.list.count())]:
            self.list.addItem(p)
        self._update_total()

    def _add_files(self):
        fs, _f = QFileDialog.getOpenFileNames(self, _("Agregar archivos"), self._last_dir())
        for f in fs:
            self._add(f)

    def _add_dir(self):
        d = QFileDialog.getExistingDirectory(self, _("Agregar carpeta"), self._last_dir())
        if d:
            self._add(d)

    def _last_dir(self):
        if self.list.count():
            return os.path.dirname(self.list.item(self.list.count() - 1).text())
        return os.path.expanduser("~")

    def _remove(self):
        for it in self.list.selectedItems():
            self.list.takeItem(self.list.row(it))
        self._update_total()

    def sources(self):
        return [self.list.item(i).text() for i in range(self.list.count())]

    def _update_total(self):
        total, big = 0, 0
        for s in self.sources():
            if os.path.isdir(s):
                for root, _ds, fs in os.walk(s):
                    for f in fs:
                        try:
                            sz = os.lstat(os.path.join(root, f)).st_size
                        except OSError:
                            continue
                        total += sz
                        big = max(big, sz)
            else:
                try:
                    sz = os.lstat(s).st_size
                    total += sz
                    big = max(big, sz)
                except OSError:
                    pass
        self.total, self.biggest = total, big
        self.src_total.setText(_("Total: {v}").format(v=hsize(total)))

    def _auto_label(self, text):
        lbl = safe_name(text).upper().replace("_", "")[:11]
        if lbl:
            self.label.setText(lbl)

    # ---------- destino ----------
    def _target_mounts(self):
        return [mp for _p, _fs, mp in disk_partitions(self.disk) if mp]

    def _check_drive(self):
        parts = disk_partitions(self.disk)
        mps = [mp for _p, _fs, mp in parts if mp]
        known = [p for p, fs, _mp in parts if fs]
        n, size = drive_contents(mps)
        if mps:
            self.empty = n == 0
            txt = _("Vacía: se puede copiar sin borrar.") if self.empty else \
                _("NO está vacía: contiene {n} archivo(s) ({v}). Se formateará antes de copiar.").format(n=n, v=hsize(size))
        elif known:
            self.empty = False
            txt = _("No está montada; no se puede revisar su contenido. Se formateará antes de copiar.")
        else:
            self.empty = False
            txt = _("No tiene un sistema de archivos reconocible. Se borrará y formateará antes de copiar.")
        self.dest_lbl.setText(txt)
        self.wipe.setChecked(not self.empty)
        self._prep_changed()

    def _prep_changed(self, *_a):
        """Con la casilla: borrado seguro + formato. Sin ella: si la unidad tiene algo, formato rápido."""
        secure = self.wipe.isChecked()
        fmt = secure or not getattr(self, "empty", True)
        self.passes.setEnabled(secure)
        self.fs.setEnabled(fmt)
        self.label.setEnabled(fmt)
        if not secure and fmt:
            self.quick_note.setText(_("Sin borrado seguro se hará un FORMATO RÁPIDO: es más rápido, pero lo que tenía "
                                      "la memoria se podría recuperar con herramientas forenses."))
        elif not secure:
            self.quick_note.setText(_("La memoria está vacía: se copiará sin formatear."))
        else:
            self.quick_note.setText("")

    # ---------- proceso ----------
    def _event(self, msg):
        self.prog.add(msg)
        if self.audit:
            self.audit.log(msg)

    def start(self):
        srcs = self.sources()
        if not srcs:
            QMessageBox.warning(self, self.TITLE, _("Agregue al menos un archivo o carpeta para copiar."))
            return
        algos = [a for a, cb in self.algos.items() if cb.isChecked()]
        if not algos:
            QMessageBox.warning(self, self.TITLE, _("Elija al menos un algoritmo de hash."))
            return
        self._update_total()
        if self.total > (self.d.get("size") or 0) * 0.98 and self.d.get("size"):
            QMessageBox.warning(self, self.TITLE, _("Los archivos ({v}) no caben en la unidad ({v2}).").format(
                v=hsize(self.total), v2=hsize(self.d.get("size"))))
            return
        do_wipe = self.wipe.isChecked() or not self.empty      # sin la casilla: formato rápido
        quick = not self.wipe.isChecked()
        fs = self.fs.currentData()
        if do_wipe and not fs:
            QMessageBox.warning(self, self.TITLE, _("Falta el programa para formatear (instale exfatprogs o dosfstools)."))
            return
        if do_wipe and fs == "vfat" and self.biggest > FAT32_MAX:
            QMessageBox.warning(self, self.TITLE, _("Hay archivos de más de 4 GB: FAT32 no los admite. Elija exFAT."))
            return
        if do_wipe:
            name = self.d.get("label") or self.d.get("model") or self.disk
            if quick:
                txt = _("Se FORMATEARÁ la unidad (formato rápido):\n\n{n}  ({dev}, {v})\n\n"
                        "Se perderá lo que tiene, aunque podría recuperarse con herramientas forenses.\n\n"
                        "¿Continuar?").format(n=name, dev=self.disk, v=hsize(self.d.get("size") or 0))
            else:
                txt = _("Se BORRARÁ TODO el contenido de la unidad:\n\n{n}  ({dev}, {v})\n\n"
                        "Se sobrescribirá {p} vez/veces completa y se formateará. Lo que tenía no se podrá recuperar.\n\n"
                        "¿Continuar?").format(n=name, dev=self.disk, v=hsize(self.d.get("size") or 0), p=self.passes.value())
            r = QMessageBox.warning(self, self.TITLE, txt, QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if r != QMessageBox.Yes:
                return
        self.algos_sel, self.srcs = algos, srcs
        self.case_data = self.case.data()
        self.t0, self.inicio = time.time(), now_str()
        self.stamp = stamp()
        self.info_before = device_details(self.disk)
        self.preparacion = ""
        log_base = getattr(self.main, "prefs", {}).get("log_dir") or os.path.expanduser("~/Documents/Bitacoras_Forenses")
        self.log_dir = os.path.join(log_base, f"{self.stamp}_ENTREGA_{os.path.basename(self.disk)}")
        os.makedirs(self.log_dir, exist_ok=True)
        self.audit = AuditLog(self.log_dir, self.TITLE, [
            _("Expediente: {v}").format(v=self.case_data['expediente']), _("Indicio: {v}").format(v=self.case_data['indicio']),
            _("Descripción: {v}").format(v=self.case_data['descripcion']), _("Perito: {v}").format(v=self.case_data['perito'])],
            nombre="bitacora.log")
        self.audit.log(_("Unidad de entrega:\n") + device_text(self.info_before))
        self.audit.log(_("Origen: {v}").format(v="; ".join(srcs)))
        if self.main is not None:
            self.main.imaging_disks.add(self.disk)
            self.main.disk_choice[self.disk] = "entrega"
        self.stack.setCurrentIndex(1)
        self.start_btn.setEnabled(False)
        self.cancel_btn.setText(_("Cancelar"))
        if do_wipe:
            passes = 0 if quick else self.passes.value()
            fsname = "exFAT" if fs == "exfat" else "FAT32"
            if quick:
                self.preparacion = _("Formato rápido (sin borrado seguro): tabla de particiones nueva y formato {fs} «{l}»").format(
                    fs=fsname, l=self.label.text() or "EVIDENCIA")
            else:
                self.preparacion = _("Borrado seguro de todo el dispositivo en {n} pasada(s) ({p}), tabla de particiones "
                                     "nueva y formato {fs} «{l}»").format(
                    n=passes, p={1: _("ceros"), 2: _("aleatorio y ceros"), 3: _("aleatorio, aleatorio y ceros")}[passes],
                    fs=fsname, l=self.label.text() or "EVIDENCIA")
            self._event(_("Preparación: {v}").format(v=self.preparacion))
            for p, _fs, mp in disk_partitions(self.disk):
                if mp:
                    subprocess.run(["udisksctl", "unmount", "-b", p], capture_output=True, timeout=60)
            self.helper = HelperWorker(["wipe", "--dst", self.disk, "--passes", str(passes), "--fs", fs,
                                        "--label", self.label.text() or "EVIDENCIA"], os.geteuid() != 0)
            self.helper.progress.connect(lambda ph, dn, tt: self.prog.update(ph, dn, tt))
            self.helper.event.connect(self._event)
            self.helper.finished_ok.connect(self._wiped)
            self.helper.start()
        else:
            self.preparacion = _("Sin borrado: la unidad estaba vacía")
            self._event(self.preparacion)
            self._mount_and_copy()

    def _wiped(self, r):
        if r["status"] == "CANCELLED" or getattr(self, "cancelling", False):
            self._fail(_("Cancelado por el usuario. La memoria quedó a medio borrar y sin formato: para usarla, "
                         "vuelva a hacer la copia de entrega (o formátela)."))
            return
        if r["status"] != "DONE":
            self._fail(_("No se pudo preparar la unidad: {v}").format(v=r.get("error") or r["status"]))
            return
        self._event(_("Unidad formateada.") if "--passes" in self.helper.args and
                    self.helper.args[self.helper.args.index("--passes") + 1] == "0" else _("Unidad borrada y formateada."))
        self.part = r.get("part")
        QTimer.singleShot(1500, self._mount_and_copy)

    def _mount_and_copy(self, tries=0):
        parts = disk_partitions(self.disk)
        mounted = [(p, mp) for p, _fs, mp in parts if mp]
        if not mounted:
            if tries == 0:
                for p, fs, _mp in parts:
                    if fs:
                        subprocess.run(["udisksctl", "mount", "-b", p], capture_output=True, timeout=60)
            if tries < 20:
                QTimer.singleShot(500, lambda: self._mount_and_copy(tries + 1))
                return
            self._fail(_("No se pudo montar la unidad de entrega."))
            return
        p, mp = mounted[0]
        if self._is_ro(mp):
            subprocess.run(["udisksctl", "unmount", "-b", p], capture_output=True, timeout=60)
            subprocess.run(["udisksctl", "mount", "-b", p, "-o", "rw"], capture_output=True, timeout=60)
            QTimer.singleShot(800, lambda: self._mount_and_copy(tries + 1))
            return
        self.mp, self.part = mp, p
        if self.main is not None:
            self.main.protected_roots.discard(mp)
            self.main.live_mode[p] = "rw"
            self.main.refresh_locks()
        if not os.access(mp, os.W_OK):
            self._fail(_("No se puede escribir en la unidad ({mp}).").format(mp=mp))
            return
        self._event(_("Unidad montada en {mp}").format(mp=mp))
        self.worker = CustodyCopyWorker(self.srcs, mp, self.algos_sel, self.verify.isChecked())
        self.worker.progress.connect(lambda dn, tt, cur: (self.prog.update(_("Copiando y calculando hashes"), dn, tt),
                                                          cur and self.prog.detail.setText(self.prog.detail.text() + "\n" + cur)))
        self.worker.event.connect(self._event)
        self.worker.finished_ok.connect(self._copied)
        self.worker.start()

    @staticmethod
    def _is_ro(mp):
        try:
            with open("/proc/self/mounts") as f:
                for ln in f:
                    p = ln.split()
                    if len(p) > 3 and p[1].replace("\\040", " ") == mp:
                        return "ro" in p[3].split(",")
        except OSError:
            pass
        return False

    def _write_record(self, folder, r, dur, verif):
        """Manifiesto, hashes, acta y bitácora en una carpeta."""
        rows = r["rows"]
        os.makedirs(folder, exist_ok=True)
        man = os.path.join(folder, "manifiesto_hashes.csv")
        cols = ["ruta", "tamano", "modificado", "acceso", "cambio", "permisos"] + self.algos_sel + \
               ["verificacion", "fecha_copia", "origen", "error"]
        with open(man, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow([_("Ruta en la unidad"), _("Tamaño (bytes)"), _("Modificado"), _("Último acceso"), _("Cambio (ctime)"),
                        _("Permisos")] + [ALGO_TITLE[a] for a in self.algos_sel] +
                       [_("Verificación"), _("Fecha en la copia"), _("Ruta de origen"), _("Error")])
            for row in rows:
                w.writerow([row.get(c, "") for c in cols])
        sums = []
        for a in self.algos_sel:
            p = os.path.join(folder, f"hashes.{a}")
            with open(p, "w", encoding="utf-8") as f:
                for row in rows:
                    if row.get(a):
                        f.write(f"{row[a]}  {row['ruta']}\n")
            sums.append(p)
        man_hash = sha256_of(man)
        info_after = device_details(self.disk)
        acta = {"caso": self.case_data, "titulo": self.TITLE, "nombre_archivo": "acta_entrega",
                "operacion": _("Copia de entrega a unidad USB con cadena de custodia"),
                "metodo": _("Lectura del origen sin modificarlo (O_NOATIME); hash de cada archivo durante la lectura; "
                            "escritura en la unidad y verificación releyendo cada copia; fechas de modificación y "
                            "acceso del original aplicadas a cada copia"),
                "inicio": self.inicio, "fin": now_str(), "duracion": str(datetime.timedelta(seconds=int(dur))),
                "herramienta": getattr(self.main, "tool_name", "HF File Explorer"),
                "dispositivo": {"ruta": "; ".join(self.srcs)}, "origen": "; ".join(self.srcs),
                "estado_origen": _("Solo se leyó; no se modificó"),
                "destino": self.mp, "dispositivo_destino": info_after, "preparacion": self.preparacion,
                "fechas": _("Se conservaron la fecha y hora de modificación y de último acceso de cada archivo. "
                            "La fecha de creación en la unidad es la de la copia."),
                "archivos": r["files"], "carpetas": r["dirs"], "bytes": r["bytes"], "hash_manifiesto": man_hash,
                "verificacion": verif, "errores_txt": "; ".join(r["errors"][:30]) + (" …" if len(r["errors"]) > 30 else ""),
                "bitacora": _("bitacora.log (con su SHA-256 en bitacora.log.sha256)")}
        hp, tp = write_acta(folder, acta)
        return hp, [hp, tp, man] + sums

    def _copied(self, r):
        self.cancel_btn.setEnabled(True)
        dur = time.time() - self.t0
        bad = [x for x in r["rows"] if x.get("verificacion") == _("NO COINCIDE")]
        if r["cancelled"]:
            verif = _("CANCELADA por el usuario (la copia está incompleta)")
        elif bad or r["errors"]:
            verif = _("CON OBSERVACIONES: {n} archivo(s) con hash distinto, {n2} error(es)").format(n=len(bad), n2=len(r["errors"]))
        else:
            verif = (_("CORRECTA: todos los archivos copiados coinciden con su hash de origen") if self.verify.isChecked()
                     else _("Copia terminada (sin verificación de la copia)"))
        self.audit.log(_("Resultado: {verif}. Archivos: {v}. Bytes: {v2}").format(verif=verif, v=r['files'], v2=r['bytes']))
        for e in r["errors"][:200]:
            self.audit.log(_("Error: {e}").format(e=e))
        self.audit.close(_("Fin de la copia de entrega"))
        name = f"CADENA_DE_CUSTODIA_{self.stamp}"
        # 1) En la unidad de entrega
        usb_folder = os.path.join(self.mp, name)
        places = []
        try:
            hp, docs = self._write_record(usb_folder, r, dur, verif)
            shutil.copy2(self.audit.path, usb_folder)
            for x in (self.audit.path + ".sha256",):
                if os.path.exists(x):
                    shutil.copy2(x, usb_folder)
            seal_documents(usb_folder, docs + [os.path.join(usb_folder, "bitacora.log")])
            self.acta = hp
            places.append(usb_folder)
        except OSError as ex:
            self._event(_("No se pudo grabar el registro en la unidad: {e}").format(e=ex))
        # 2) En la carpeta de donde se copiaron (si se puede escribir y no está protegida)
        try:
            base = os.path.commonpath([os.path.dirname(s.rstrip(os.sep)) or os.sep for s in self.srcs])
        except ValueError:
            base = os.path.dirname(self.srcs[0])
        src_folder = os.path.join(base, name)
        protected = self.main.protected(base) if self.main is not None and hasattr(self.main, "protected") else False
        if usb_folder in places and not protected and os.access(base, os.W_OK):
            try:
                shutil.copytree(usb_folder, src_folder)
                places.append(src_folder)
            except OSError as ex:
                self._event(_("No se pudo grabar el registro en el origen: {e}").format(e=ex))
        if len(places) < 2:
            # Si el origen está protegido o es de solo lectura, el registro queda en la carpeta de bitácoras
            try:
                dst = os.path.join(self.log_dir, name)
                if usb_folder in places and not os.path.exists(dst):
                    shutil.copytree(usb_folder, dst)
                    places.append(dst)
                    self._event(_("El origen está protegido o es de solo lectura: el registro se guardó también en {v}").format(v=dst))
            except OSError:
                pass
        try:
            os.sync()
        except AttributeError:
            pass
        if self.main is not None:
            self.main.imaging_disks.discard(self.disk)
            if hasattr(self.main, "audit"):
                self.main.audit(_("Copia de entrega a {dev}: {verif}. Registro en: {v}").format(
                    dev=self.disk, verif=verif, v="; ".join(places)))
        ok = not (r["cancelled"] or bad or r["errors"])
        color = "#1e8e3e" if ok else "#c0392b"
        self.prog.phase.setText(_("Terminado"))
        self.prog.result.setText(
            _("<b style='color:{color}'>{v}</b><br>{n} archivos · {s} · duración {t}<br>"
              "Hashes y acta grabados en:<br>{p}<br>Verificable en la unidad con "
              "<tt>sha256sum -c {f}/hashes.sha256</tt>").format(
                color=color, v=html.escape(verif), n=r["files"], s=hsize(r["bytes"]),
                t=datetime.timedelta(seconds=int(dur)), p="<br>".join(html.escape(x) for x in places), f=name))
        self.cancel_btn.setText(_("Cerrar"))
        self.open_btn.show()
        if getattr(self, "acta", None):
            self.acta_btn.show()
        self.eject_btn.show()

    def _fail(self, msg):
        self._event(msg)
        if self.audit:
            self.audit.close(_("Fin con error"))
        if self.main is not None:
            self.main.imaging_disks.discard(self.disk)
        self.prog.phase.setText(_("Cancelado") if getattr(self, "cancelling", False) else _("Error"))
        self.prog.result.setText(f"<b style='color:#c0392b'>{html.escape(msg)}</b>")
        self.cancel_btn.setEnabled(True)
        self.cancel_btn.setText(_("Cerrar"))

    def _open_drive(self):
        if self.main is not None and self.mp:
            self.main.other_pane().tab().navigate(self.mp)
        elif self.mp:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.mp))

    def _eject(self):
        os.sync()
        for p, _fs, mp in disk_partitions(self.disk):
            if mp:
                subprocess.run(["udisksctl", "unmount", "-b", p], capture_output=True, timeout=60)
        r = subprocess.run(["udisksctl", "power-off", "-b", self.disk], capture_output=True, text=True, timeout=60)
        QMessageBox.information(self, self.TITLE, _("Ya puede retirar la unidad.") if r.returncode == 0 else
                                _("Se desmontó la unidad. Ya puede retirarla."))
        self.eject_btn.setEnabled(False)

    def _running(self):
        return (self.helper and self.helper.isRunning()) or (self.worker and self.worker.isRunning())

    def _cancel_or_close(self):
        if self._running():
            if getattr(self, "cancelling", False):
                return
            if QMessageBox.question(self, self.TITLE, _("¿Cancelar la operación en curso?")) == QMessageBox.Yes:
                self.cancelling = True
                if self.helper and self.helper.isRunning():
                    self.helper.cancel()
                if self.worker and self.worker.isRunning():
                    self.worker.cancel()
                self.cancel_btn.setEnabled(False)
                self.cancel_btn.setText(_("Cancelando…"))
                self.prog.phase.setText(_("Cancelando… la unidad termina de grabar lo pendiente (unos segundos)"))
                self._event(_("Cancelación pedida por el usuario"))
            return
        if self.main is not None:
            self.main.imaging_disks.discard(self.disk)
        self.reject()

    def closeEvent(self, e):
        if self._running():
            e.ignore()
            self._cancel_or_close()
            return
        super().closeEvent(e)

    def reject(self):
        if self._running():
            self._cancel_or_close()
            return
        super().reject()
