# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano <perito@hectorfe.com>
"""Ventanas para crear y abrir paquetes .hfx (intercambio con HexaForensic y BioClave).

El formato y su lectura están en intercambio.py; aquí solo está la interfaz.
"""
import datetime
import os
import stat

from PyQt5.QtCore import Qt, QThread, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices
from PyQt5.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                             QMessageBox, QProgressBar, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)

import intercambio
from forense_adquisicion import CaseBox, hsize, safe_name, stamp
from i18n import _
from plataforma import open_noatime


def error_text(e):
    """Mensaje de un error de paquete en el idioma del programa."""
    if not isinstance(e, intercambio.PackageError):
        return str(e)
    t = {"not_package": _("El archivo no es un paquete .hfx."),
         "newer": _("El paquete se creó con una versión más nueva. Actualice el programa."),
         "manifest": _("El índice del paquete está dañado."),
         "unsafe": _("El paquete contiene una ruta no permitida."),
         "empty": _("No hay archivos para el paquete."),
         "changed": _("Un archivo cambió mientras se leía."),
         "altered": _("El archivo no coincide con su SHA-256."),
         "exists": _("Ya existe un archivo con ese nombre."),
         "cancelled": _("Operación cancelada")}.get(e.code, str(e))
    return f"{t}\n{e.name}" if e.name else t


def collect(paths):
    """(archivos para el paquete, omitidos). Entra en las carpetas; no sigue enlaces simbólicos."""
    items, skipped = [], []

    def add(p, rel):
        try:
            st = os.lstat(p)
        except OSError:
            skipped.append(p)
            return
        if not stat.S_ISREG(st.st_mode):
            skipped.append(p)
            return
        items.append({"ruta": rel, "origen": p, "procedencia": p, "tamano": st.st_size,
                      "modificado": datetime.datetime.fromtimestamp(st.st_mtime).astimezone().isoformat(timespec="seconds")})

    for p in paths:
        base = os.path.basename(os.path.normpath(p))
        if os.path.isdir(p) and not os.path.islink(p):
            for d, dirs, files in os.walk(p, onerror=lambda e: skipped.append(e.filename)):
                skipped.extend(os.path.join(d, x) for x in dirs if os.path.islink(os.path.join(d, x)))
                dirs.sort()
                for f in sorted(files):
                    full = os.path.join(d, f)
                    add(full, os.path.join(base, os.path.relpath(full, p)).replace(os.sep, "/"))
        else:
            add(p, base)
    return items, skipped


class Task(QThread):
    """Ejecuta fn(progreso, cancelado) fuera de la ventana."""
    progress = pyqtSignal(int)          # milésimas
    result = pyqtSignal(object, object)  # resultado, error

    def __init__(self, fn, total):
        super().__init__()
        self.fn, self.total, self.stop = fn, max(1, total), False

    def run(self):
        last = [-1]

        def progress(done):
            v = min(1000, int(done * 1000 / self.total))
            if v != last[0]:
                last[0] = v
                self.progress.emit(v)
        try:
            self.result.emit(self.fn(progress, lambda: self.stop), None)
        except Exception as e:  # noqa: BLE001 - se muestra en la ventana
            self.result.emit(None, e)


class _TaskDialog(QDialog):
    """Diálogo con una tarea en curso: no se cierra a medias."""
    task = None

    def busy(self):
        return self.task is not None and self.task.isRunning()

    def run_task(self, fn, total, done):
        self.bar.setValue(0)
        self.bar.show()
        self.task = Task(fn, total)
        self.task.progress.connect(self.bar.setValue)
        self.task.result.connect(done)
        self.task.start()

    def reject(self):
        if self.busy():
            self.task.stop = True
            return
        super().reject()

    def closeEvent(self, e):
        if self.busy():
            self.task.stop = True
            e.ignore()
            return
        super().closeEvent(e)


class CreateDialog(_TaskDialog):
    def __init__(self, main, sources, folder):
        super().__init__(main if hasattr(main, "statusBar") else None)
        self.main = main
        self.setWindowTitle(_("Crear paquete para HexaForensic o BioClave"))
        self.setMinimumWidth(620)
        self.items, self.skipped = collect(sources)
        self.total = sum(i["tamano"] for i in self.items)
        lay = QVBoxLayout(self)
        intro = QLabel(_("Un solo archivo .hfx con los archivos elegidos, su SHA-256 y los datos del caso. "
                         "Se abre en HexaForensic, en BioClave o en otro HF File Explorer. Los originales no se modifican."))
        intro.setWordWrap(True)
        lay.addWidget(intro)
        t = _("<b>{n} archivo(s)</b> · {size}").format(n=len(self.items), size=hsize(self.total))
        if self.skipped:
            t += "<br>" + _("Se omiten {n} enlaces o archivos que no se pueden leer.").format(n=len(self.skipped))
        lay.addWidget(QLabel(t))
        self.case = CaseBox(getattr(main, "perito", ""), getattr(main, "settings", None))
        lay.addWidget(self.case)
        row = QHBoxLayout()
        name = safe_name(os.path.basename(os.path.normpath(sources[0]))) if len(sources) == 1 else "PAQUETE"
        self.dest = QLineEdit(os.path.join(folder, f"{name}_{stamp()}{intercambio.EXT}"))
        browse = QPushButton(_("Examinar…"))
        browse.clicked.connect(self._browse)
        row.addWidget(self.dest, 1)
        row.addWidget(browse)
        form = QFormLayout()
        form.addRow(_("Guardar en:"), row)
        lay.addLayout(form)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.hide()
        lay.addWidget(self.bar)
        self.result = QLabel("")
        self.result.setWordWrap(True)
        self.result.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.result)
        self.buttons = QDialogButtonBox()
        self.create_btn = self.buttons.addButton(_("Crear paquete"), QDialogButtonBox.ActionRole)
        self.create_btn.setDefault(True)
        self.create_btn.setEnabled(bool(self.items))
        self.create_btn.clicked.connect(self.start)
        self.buttons.addButton(QDialogButtonBox.Close).setText(_("Cerrar"))
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)

    def _browse(self):
        p, _f = QFileDialog.getSaveFileName(self, _("Crear paquete para HexaForensic o BioClave"), self.dest.text(), "HFX (*.hfx)",
                                            options=QFileDialog.DontConfirmOverwrite)
        if p:
            self.dest.setText(p if p.lower().endswith(intercambio.EXT) else p + intercambio.EXT)

    def start(self):
        dest = os.path.abspath(os.path.expanduser(self.dest.text().strip()))
        if not dest.lower().endswith(intercambio.EXT):
            dest += intercambio.EXT
        guard = getattr(self.main, "guard", None)
        if guard and not guard(os.path.dirname(dest)):
            return
        case = self.case.data()
        tool = getattr(self.main, "tool_name", "HF File Explorer")
        version = tool.rsplit(" ", 1)[-1] if tool[-1:].isdigit() else ""
        self.path = dest
        self.create_btn.setEnabled(False)
        self.result.setText("")

        def work(progress, cancelled):
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            return intercambio.create(dest, "HF File Explorer", version, case, self.items, opener=open_noatime,
                                      progress=progress, cancelled=cancelled)
        self.run_task(work, self.total, self._done)

    def _done(self, index, error):
        self.bar.hide()
        if error:
            self.create_btn.setEnabled(True)
            self.result.setText("")
            if getattr(error, "code", "") != "cancelled":
                QMessageBox.warning(self, "HF File Explorer", error_text(error))
            return
        self.result.setText(_("Paquete creado y comprobado: {n} archivo(s).").format(n=len(index["archivos"]))
                            + f"\n{self.path}\nSHA-256: {index['sha256']}")
        if hasattr(self.main, "audit"):
            self.main.audit(_("Creó el paquete {path} con {n} archivo(s). SHA-256: {sha}").format(
                path=self.path, n=len(index["archivos"]), sha=index["sha256"]))


class OpenDialog(_TaskDialog):
    def __init__(self, main, path):
        super().__init__(main if hasattr(main, "statusBar") else None)
        self.main, self.path = main, path
        self.pkg = intercambio.Package(path)
        self.problems = None
        self.folder = None
        self.total = sum(e["bytes"] for e in self.pkg.files)
        self.setWindowTitle(_("Paquete de intercambio") + " — " + os.path.basename(path))
        self.resize(820, 560)
        lay = QVBoxLayout(self)
        form = QFormLayout()
        case = self.pkg.case
        for label, value in ((_("Creado con:"), self.pkg.origin), (_("Fecha:"), self.pkg.index.get("creado")),
                             (_("Expediente / causa:"), case.get("expediente")), (_("Indicio / evidencia:"), case.get("indicio")),
                             (_("Descripción:"), case.get("descripcion")), (_("Perito:"), case.get("perito")),
                             (_("Observaciones:"), case.get("notas"))):
            if value:
                v = QLabel(str(value))
                v.setTextFormat(Qt.PlainText)      # viene de un archivo ajeno: nunca como HTML
                v.setWordWrap(True)
                v.setTextInteractionFlags(Qt.TextSelectableByMouse)
                form.addRow(label, v)
        lay.addLayout(form)
        self.table = QTableWidget(len(self.pkg.files), 4)
        self.table.setHorizontalHeaderLabels([_("Archivo"), _("Tamaño"), _("Comprobación"), "SHA-256"])
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setColumnWidth(2, 170)
        for i, e in enumerate(self.pkg.files):
            for c, text in enumerate((e["ruta"][len(intercambio.PREFIX):], hsize(e["bytes"]), "…", e["sha256"])):
                it = QTableWidgetItem(text)
                if c == 0 and e.get("procedencia"):
                    it.setData(Qt.ToolTipRole, str(e["procedencia"]).replace("<", "‹"))
                self.table.setItem(i, c, it)
        lay.addWidget(self.table, 1)
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        lay.addWidget(self.bar)
        self.result = QLabel(_("Comprobando el SHA-256 de cada archivo…"))
        self.result.setWordWrap(True)
        self.result.setTextFormat(Qt.PlainText)
        self.result.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.result)
        self.buttons = QDialogButtonBox()
        self.extract_btn = self.buttons.addButton(_("Extraer archivos…"), QDialogButtonBox.ActionRole)
        self.extract_btn.setEnabled(False)
        self.extract_btn.clicked.connect(self.extract)
        self.open_btn = self.buttons.addButton(_("Abrir carpeta del resultado"), QDialogButtonBox.ActionRole)
        self.open_btn.clicked.connect(self._open_folder)
        self.open_btn.hide()
        self.buttons.addButton(QDialogButtonBox.Close).setText(_("Cerrar"))
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        self.finished.connect(lambda _r: self.pkg.close())
        self.run_task(self.pkg.verify, self.total, self._verified)

    def _verified(self, problems, error):
        self.bar.hide()
        if error:
            if getattr(error, "code", "") == "cancelled":
                self.reject_later()
            else:
                self.result.setText(error_text(error))
            return
        self.problems = problems
        for i, e in enumerate(self.pkg.files):
            p = problems.get(e["ruta"])
            it = self.table.item(i, 2)
            it.setText("✔ " + _("Coincide") if not p else "✘ " + (_("Falta") if p == "missing" else _("NO COINCIDE")))
            it.setForeground(Qt.darkGreen if not p else Qt.red)
        extra = sum(1 for p in problems.values() if p == "unlisted")
        good = len(self.pkg.files) - (len(problems) - extra)
        if not problems:
            self.result.setText(_("Paquete íntegro: los {n} archivos coinciden con su SHA-256.").format(n=good))
        else:
            self.result.setText(_("ATENCIÓN: {bad} archivo(s) faltan o no coinciden y {extra} no están en el índice. "
                                  "Solo se extraen los {n} que coinciden.").format(bad=len(problems) - extra, extra=extra, n=good))
        self.extract_btn.setEnabled(good > 0)
        if hasattr(self.main, "audit"):
            self.main.audit(_("Abrió el paquete {path}: {n} archivo(s) íntegros, {bad} con problemas").format(
                path=self.path, n=good, bad=len(problems)))

    def reject_later(self):
        self.task.wait()
        super().reject()

    def extract(self):
        base = QFileDialog.getExistingDirectory(self, _("Extraer archivos…"), os.path.dirname(self.path))
        if base:
            self.extract_to(base)

    def extract_to(self, base):
        guard = getattr(self.main, "guard", None)
        if guard and not guard(base):
            return
        stem = safe_name(os.path.splitext(os.path.basename(self.path))[0])
        folder, n = os.path.join(base, stem), 1
        while os.path.exists(folder):
            n += 1
            folder = os.path.join(base, f"{stem}_{n}")
        files = [e for e in self.pkg.files if e["ruta"] not in self.problems]
        self.folder = folder
        self.extract_btn.setEnabled(False)

        def work(progress, cancelled):
            os.makedirs(folder)
            done = 0
            for e in files:
                if cancelled():
                    raise intercambio.PackageError("cancelled")
                self.pkg.extract(e, folder)
                done += e["bytes"]
                progress(done)
            return len(files)
        self.run_task(work, sum(e["bytes"] for e in files), self._extracted)

    def _extracted(self, n, error):
        self.bar.hide()
        self.extract_btn.setEnabled(True)
        if error:
            self.result.setText(error_text(error))
            return
        self.result.setText(_("{n} archivo(s) extraídos y comprobados en: {folder}").format(n=n, folder=self.folder))
        self.open_btn.show()
        if hasattr(self.main, "audit"):
            self.main.audit(_("{n} archivo(s) extraídos y comprobados en: {folder}").format(n=n, folder=self.folder))

    def _open_folder(self):
        if hasattr(self.main, "active"):
            self.main.active.tab().navigate(self.folder)
            self.accept()
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.folder))
