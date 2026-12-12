# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano <perito@hectorfe.com>
"""
Certificación Digital Hash — ventana integrada en HF File Explorer (Qt).

Usa el mismo núcleo que la aplicación independiente «Certificación Digital Hash»
(certificacion_core.py): mismos algoritmos, columnas, detección de idénticos,
versión de ejecutables y formatos de exportación, y el mismo archivo de configuración.

Autor: M.C. Héctor Fuentes Estolano.
"""
import os

from i18n import _
import threading
import subprocess
import urllib.parse

from PyQt5.QtCore import (Qt, QAbstractTableModel, QModelIndex, QThread, pyqtSignal, QTimer, QUrl)
from PyQt5.QtGui import QColor, QKeySequence, QDesktopServices, QFont, QIcon
from PyQt5.QtWidgets import (
    QMainWindow, QTableView, QAbstractItemView, QHeaderView, QAction, QActionGroup, QMenu,
    QFileDialog, QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit, QCheckBox,
    QComboBox, QDialogButtonBox, QPushButton, QListWidget, QListWidgetItem, QSpinBox,
    QTableWidget, QTableWidgetItem, QMessageBox, QApplication, QFontDialog, QToolBar, QStyle,
    QScrollArea, QWidget)

import certificacion_core as core
from certificacion_core import COL_KEYS, COL_TITLE, COL_DEFAULT_VISIBLE, COL_DEFAULT_WIDTH, HASH_KEYS, HASH_TITLE, \
    GROUP_COLORS, SAVE_FORMATS

CLIP_COLOR = QColor("#FFFF00")
ODD_LIGHT, ODD_DARK = QColor("#EEEEEE"), QColor("#3A3A3A")
TEXT_ON_COLOR = QColor("#000000")
ERROR_COLOR = QColor("#C00000")

SAVE_DESC = {"text": _("Archivo de texto"), "tab": _("Texto delimitado por tabuladores"), "tabular": _("Tabla de texto"),
             "html": _("HTML horizontal"), "verhtml": _("HTML vertical"), "xml": "XML", "csv": _("Delimitado por comas (CSV)")}


def _is_dark():
    return QApplication.palette().color(QApplication.palette().Window).lightness() < 128


# ======================================================================================
# Modelo de la tabla
# ======================================================================================
class RecordModel(QAbstractTableModel):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.records = []          # orden visible
        self.row_of = {}           # rid -> fila
        self.keys = []

    @property
    def opts(self):
        return self.win.opts

    def set_keys(self, keys):
        self.beginResetModel()
        self.keys = list(keys)
        self.endResetModel()

    def _reindex(self):
        self.row_of = {r.rid: i for i, r in enumerate(self.records)}

    def add(self, recs):
        if not recs:
            return
        n = len(self.records)
        self.beginInsertRows(QModelIndex(), n, n + len(recs) - 1)
        self.records.extend(recs)
        self.endInsertRows()
        self._reindex()

    def remove(self, recs):
        ids = {r.rid for r in recs}
        self.beginResetModel()
        self.records = [r for r in self.records if r.rid not in ids]
        self.endResetModel()
        self._reindex()

    def clear(self):
        self.beginResetModel()
        self.records = []
        self.row_of = {}
        self.endResetModel()

    def row_changed(self, rid):
        i = self.row_of.get(rid)
        if i is not None:
            self.dataChanged.emit(self.index(i, 0), self.index(i, len(self.keys) - 1))

    def all_changed(self):
        if self.records:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.records) - 1, len(self.keys) - 1))

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.records)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.keys)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole and section < len(self.keys):
            return COL_TITLE[self.keys[section]]
        return None

    def _clip_match(self, rec):
        ch = self.win.clip_hash
        if not ch or not self.opts.mark_hash_in_clipboard:
            return False
        for hk, hv in rec.hashes.items():
            s = ("%08x" % hv) if hk == "crc32" else hv
            if s == ch or (hk == "crc32" and str(hv) == ch):
                return True
        return False

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        rec = self.records[index.row()]
        key = self.keys[index.column()]
        if role == Qt.DisplayRole:
            return core.fmt_value(rec, key, self.opts)
        if role == Qt.ToolTipRole:
            if not self.opts.show_info_tip:
                return None
            v = core.fmt_value(rec, key, self.opts)
            return v or None
        if role == Qt.BackgroundRole:
            if self._clip_match(rec):
                return CLIP_COLOR
            if self.opts.mark_identicals and rec.group:
                return QColor(GROUP_COLORS[(rec.group - 1) % len(GROUP_COLORS)])
            if self.opts.mark_odd_even and index.row() % 2 == 1:
                return ODD_DARK if _is_dark() else ODD_LIGHT
            return None
        if role == Qt.ForegroundRole:
            if rec.status == "error":
                return ERROR_COLOR
            if self._clip_match(rec) or (self.opts.mark_identicals and rec.group):
                return TEXT_ON_COLOR
            return None
        if role == Qt.TextAlignmentRole and key in ("size", "pid"):
            return int(Qt.AlignRight | Qt.AlignVCenter)
        if role == Qt.FontRole and key in HASH_KEYS and self.win.mono_hashes:
            f = QFont("Monospace")
            f.setStyleHint(QFont.TypeWriter)
            return f
        return None

    def sort(self, column, order=Qt.AscendingOrder):
        if column < 0 or column >= len(self.keys):
            return
        key = self.keys[column]
        self.layoutAboutToBeChanged.emit()
        try:
            self.records.sort(key=lambda r: core.sort_value(r, key, self.opts), reverse=(order == Qt.DescendingOrder))
        except TypeError:
            self.records.sort(key=lambda r: str(core.sort_value(r, key, self.opts)),
                              reverse=(order == Qt.DescendingOrder))
        self._reindex()
        self.layoutChanged.emit()


class DropTable(QTableView):
    """Tabla que acepta archivos y carpetas arrastrados (desde los paneles o desde otro explorador)."""
    dropped = pyqtSignal(list)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self.setDragDropMode(QAbstractItemView.DropOnly)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            e.ignore()

    def dragMoveEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
        else:
            e.ignore()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        e.acceptProposedAction()
        if paths:
            self.dropped.emit(paths)


# ======================================================================================
# Hilo de cálculo (misma cola que la aplicación original)
# ======================================================================================
class HashThread(QThread):
    changed = pyqtSignal(int)
    idle = pyqtSignal()

    def __init__(self, win):
        super().__init__()
        self.win = win

    def run(self):
        w = self.win
        while True:
            with w.queue_lock:
                if not w.queue or w.stop_req:
                    break
                rid = w.queue.pop(0)
            rec = w.by_id.get(rid)
            if rec is None:
                continue
            w.current_rec = rec
            self.changed.emit(rid)
            core.compute(rec, w.opts,
                         stop_flag=lambda: w.stop_req or rec.rid not in w.by_id,
                         progress_cb=(lambda r: self.changed.emit(r.rid)) if w.opts.live_hashes else None)
            w.batch_done += 1
            self.changed.emit(rid)
        w.current_rec = None
        self.idle.emit()


# ======================================================================================
# Diálogos
# ======================================================================================
class FolderDialog(QDialog):
    def __init__(self, parent, opts, start):
        super().__init__(parent)
        self.setWindowTitle(_("Agregar carpeta"))
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(_("Carpeta a analizar:")))
        row = QHBoxLayout()
        self.edit = QLineEdit(start)
        b = QPushButton(_("Examinar…"))
        b.clicked.connect(self._browse)
        row.addWidget(self.edit)
        row.addWidget(b)
        lay.addLayout(row)
        self.sub = QCheckBox(_("Agregar los archivos de las subcarpetas"))
        self.sub.setChecked(opts.add_subfolders)
        lay.addWidget(self.sub)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, _("Seleccione una carpeta"), self.edit.text())
        if d:
            self.edit.setText(d)


class WildcardDialog(QDialog):
    def __init__(self, parent, opts, start):
        super().__init__(parent)
        self.setWindowTitle(_("Agregar por comodín"))
        self.setMinimumWidth(560)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(_("Escriba un comodín con ruta completa, por ejemplo: /home/usuario/*.jpg")))
        self.edit = QLineEdit(opts.wildcard or os.path.join(start, "*"))
        lay.addWidget(self.edit)
        row = QHBoxLayout()
        row.addWidget(QLabel(_("Profundidad de subcarpetas:")))
        self.combo = QComboBox()
        self.combo.addItem(_("No analizar subcarpetas"), 0)
        for i in range(1, 11):
            self.combo.addItem(str(i), i)
        self.combo.addItem(_("Infinita"), -1)
        idx = self.combo.findData(opts.wildcard_depth)
        self.combo.setCurrentIndex(idx if idx >= 0 else 0)
        row.addWidget(self.combo)
        row.addStretch()
        lay.addLayout(row)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def values(self):
        return self.edit.text().strip(), self.combo.currentData()


class ProcessDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(_("Seleccionar proceso"))
        self.resize(760, 520)
        lay = QVBoxLayout(self)
        procs = core.list_processes()
        self.t = QTableWidget(len(procs), 3)
        self.t.setHorizontalHeaderLabels([_("ID de proceso"), _("Nombre de proceso"), _("Ruta de proceso")])
        self.t.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.t.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.t.verticalHeader().hide()
        for i, (pid, name, exe) in enumerate(procs):
            it = QTableWidgetItem()
            it.setData(Qt.DisplayRole, pid)
            self.t.setItem(i, 0, it)
            self.t.setItem(i, 1, QTableWidgetItem(name))
            self.t.setItem(i, 2, QTableWidgetItem(exe or _("(no accesible)")))
        self.t.setSortingEnabled(True)
        self.t.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.t.doubleClicked.connect(self.accept)
        lay.addWidget(self.t)
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            lay.addWidget(QLabel(_("Nota: sin privilegios de administrador solo se pueden leer los procesos propios.")))
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def selected(self):
        rows = sorted({i.row() for i in self.t.selectedIndexes()})
        return [(int(self.t.item(r, 0).data(Qt.DisplayRole)), self.t.item(r, 1).text()) for r in rows]


class ColumnsDialog(QDialog):
    def __init__(self, parent, order, visible, widths):
        super().__init__(parent)
        self.setWindowTitle(_("Elegir columnas"))
        self.resize(460, 540)
        self.widths = dict(widths)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel(_("Marque las columnas visibles y ordénelas con Subir/Bajar:")))
        row = QHBoxLayout()
        self.lst = QListWidget()
        for k in order:
            it = QListWidgetItem(COL_TITLE[k])
            it.setData(Qt.UserRole, k)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if visible.get(k, True) else Qt.Unchecked)
            self.lst.addItem(it)
        row.addWidget(self.lst, 1)
        col = QVBoxLayout()
        for text, slot in ((_("Subir"), lambda: self._move(-1)), (_("Bajar"), lambda: self._move(1)),
                           (_("Mostrar"), lambda: self._set(True)), (_("Ocultar"), lambda: self._set(False)),
                           (_("Predeterminado"), self._default)):
            b = QPushButton(text)
            b.clicked.connect(slot)
            col.addWidget(b)
        col.addWidget(QLabel(_("Ancho:")))
        self.w = QSpinBox()
        self.w.setRange(10, 2000)
        self.w.valueChanged.connect(self._width_changed)
        col.addWidget(self.w)
        col.addStretch()
        row.addLayout(col)
        lay.addLayout(row)
        self.lst.currentRowChanged.connect(self._sel)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.lst.setCurrentRow(0)

    def _key(self, r=None):
        it = self.lst.item(self.lst.currentRow() if r is None else r)
        return it.data(Qt.UserRole) if it else None

    def _sel(self, r):
        k = self._key(r)
        if k:
            self.w.blockSignals(True)
            self.w.setValue(self.widths.get(k, 100))
            self.w.blockSignals(False)

    def _width_changed(self, v):
        k = self._key()
        if k:
            self.widths[k] = v

    def _move(self, d):
        r = self.lst.currentRow()
        if 0 <= r + d < self.lst.count():
            it = self.lst.takeItem(r)
            self.lst.insertItem(r + d, it)
            self.lst.setCurrentRow(r + d)

    def _set(self, on):
        it = self.lst.currentItem()
        if it:
            it.setCheckState(Qt.Checked if on else Qt.Unchecked)

    def _default(self):
        self.lst.clear()
        for k in COL_KEYS:
            it = QListWidgetItem(COL_TITLE[k])
            it.setData(Qt.UserRole, k)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if COL_DEFAULT_VISIBLE[k] else Qt.Unchecked)
            self.lst.addItem(it)
        self.widths = dict(COL_DEFAULT_WIDTH)

    def result_values(self):
        order, vis = [], {}
        for i in range(self.lst.count()):
            it = self.lst.item(i)
            k = it.data(Qt.UserRole)
            order.append(k)
            vis[k] = it.checkState() == Qt.Checked
        return order, vis, self.widths


class PropertiesDialog(QDialog):
    def __init__(self, parent, rec, opts):
        super().__init__(parent)
        self.setWindowTitle(_("Propiedades"))
        self.resize(760, 640)
        outer = QVBoxLayout(self)
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        inner = QWidget()
        f = QFormLayout(inner)
        for k in COL_KEYS:
            if k in HASH_KEYS and not opts.hash_types.get(k):
                continue
            le = QLineEdit(core.fmt_value(rec, k, opts))
            le.setReadOnly(True)
            le.setCursorPosition(0)
            f.addRow(COL_TITLE[k] + ":", le)
        sc.setWidget(inner)
        outer.addWidget(sc)
        bb = QDialogButtonBox(QDialogButtonBox.Ok)
        bb.accepted.connect(self.accept)
        outer.addWidget(bb)


class FindDialog(QDialog):
    def __init__(self, parent, on_find):
        super().__init__(parent)
        self.setWindowTitle(_("Buscar"))
        self.on_find = on_find
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        row.addWidget(QLabel(_("Buscar:")))
        self.edit = QLineEdit()
        self.edit.returnPressed.connect(lambda: self.on_find(self.edit.text(), self.case.isChecked(), True))
        row.addWidget(self.edit)
        lay.addLayout(row)
        self.case = QCheckBox(_("Coincidir mayúsculas y minúsculas"))
        lay.addWidget(self.case)
        b = QHBoxLayout()
        for text, fwd in ((_("Buscar siguiente"), True), (_("Buscar anterior"), False)):
            btn = QPushButton(text)
            btn.clicked.connect(lambda _, f=fwd: self.on_find(self.edit.text(), self.case.isChecked(), f))
            b.addWidget(btn)
        c = QPushButton(_("Cerrar"))
        c.clicked.connect(self.close)
        b.addWidget(c)
        lay.addLayout(b)


# ======================================================================================
# Ventana principal de Certificación Digital Hash
# ======================================================================================
class CertificacionHashWindow(QMainWindow):
    TITLE = _("Certificación Digital Hash")

    def __init__(self, explorer=None):
        super().__init__(explorer, Qt.Window)
        self.explorer = explorer
        self.setWindowTitle(self.TITLE)
        self.setWindowIcon(explorer.windowIcon() if explorer else QIcon.fromTheme("security-high"))
        self.opts = core.Options()
        self.by_id = {}
        self.paths = set()
        self.queue = []
        self.queue_lock = threading.Lock()
        self.stop_req = False
        self.batch_total = self.batch_done = 0
        self.current_rec = None
        self.clip_hash = ""
        self.mono_hashes = True
        self.find_dlg = None
        self.thread = None

        self.col_order = list(COL_KEYS)
        self.col_visible = dict(COL_DEFAULT_VISIBLE)
        self.col_width = dict(COL_DEFAULT_WIDTH)
        geom = (1150, 620)
        cp = core.load_config(self.opts)
        if cp is not None and cp.has_section("Columns"):
            c = cp["Columns"]
            order = [k for k in c.get("Order", "").split(",") if k in COL_KEYS]
            if order:
                self.col_order = order + [k for k in COL_KEYS if k not in order]
            for k in COL_KEYS:
                if "V." + k in c:
                    self.col_visible[k] = c.get("V." + k) == "1"
                if "W." + k in c:
                    try:
                        self.col_width[k] = max(10, int(c.get("W." + k)))
                    except ValueError:
                        pass
        if cp is not None and cp.has_section("WinPos"):
            try:
                geom = (int(cp["WinPos"].get("Width", 1150)), int(cp["WinPos"].get("Height", 620)))
            except ValueError:
                pass
        self.resize(*geom)

        self.model = RecordModel(self)
        self.view = DropTable()
        self.view.dropped.connect(lambda ps: self.add_paths(ps, subfolders=self.opts.dragdrop_subfolders))
        self.view.setModel(self.model)
        self.view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.view.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.view.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.view.setSortingEnabled(True)
        self.view.verticalHeader().hide()
        self.view.verticalHeader().setDefaultSectionSize(self.view.fontMetrics().height() + 8)
        self.view.horizontalHeader().setSectionsMovable(True)
        self.view.horizontalHeader().setHighlightSections(False)
        self.view.setWordWrap(False)
        self.view.setContextMenuPolicy(Qt.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self._popup)
        self.view.doubleClicked.connect(lambda *_: self.on_properties())
        self.view.selectionModel().selectionChanged.connect(lambda *_: self._update_status())
        self.setCentralWidget(self.view)

        self.status_left = QLabel()
        self.status_right = QLabel()
        self.statusBar().addWidget(self.status_left, 1)
        self.statusBar().addPermanentWidget(self.status_right)

        self._build_menu()
        self._build_toolbar()
        self._rebuild_columns()
        self._apply_view_options()
        QApplication.clipboard().dataChanged.connect(self._on_clip_change)
        self._on_clip_change()
        self._update_status()

    # ------------------------------------------------------------------ menús
    def _a(self, menu, text, slot, sc=None, check=None, icon=None):
        a = QAction(text, self)
        if sc:
            a.setShortcuts([QKeySequence(x) for x in sc] if isinstance(sc, (list, tuple)) else [QKeySequence(sc)])
            a.setShortcutContext(Qt.WindowShortcut)
        if icon is not None:
            a.setIcon(icon)
        if check is not None:
            a.setCheckable(True)
            a.setChecked(check)
            a.toggled.connect(slot)
        else:
            a.triggered.connect(lambda *_: slot())
        if menu is not None:
            menu.addAction(a)
        return a

    def _build_menu(self):
        o = self.opts
        st = self.style()
        mb = self.menuBar()
        A = self.acts = {}
        m = mb.addMenu(_("&Archivo"))
        A["add_files"] = self._a(m, _("Agregar archivos…"), self.on_add_files, "F2", icon=st.standardIcon(QStyle.SP_FileIcon))
        A["add_folder"] = self._a(m, _("Agregar carpeta…"), self.on_add_folder, "F3", icon=st.standardIcon(QStyle.SP_DirIcon))
        if os.path.isdir("/proc"):      # Linux; en Windows no hay /proc
            self._a(m, _("Agregar archivos de un proceso…"), self.on_add_process, "F4")
        self._a(m, _("Agregar por comodín…"), self.on_add_wildcard, "F6")
        m.addSeparator()
        self._a(m, _("Limpiar todo"), self.on_clear_all, "Ctrl+X")
        A["remove"] = self._a(m, _("Quitar de la lista"), self.on_remove_selected, "Del",
                              icon=st.standardIcon(QStyle.SP_DialogDiscardButton))
        self._a(m, _("Eliminar archivos seleccionados del disco…"), self.on_delete_selected, "Ctrl+Shift+Del")
        self._a(m, _("Mover a la papelera…"), self.on_trash_selected, "Shift+Del")
        m.addSeparator()
        A["save"] = self._a(m, _("Guardar elementos seleccionados…"), self.on_save_selected, "Ctrl+S",
                            icon=st.standardIcon(QStyle.SP_DialogSaveButton))
        self._a(m, _("Ir a la carpeta en el explorador"), self.on_open_folder)
        self._a(m, _("Abrir en el sitio web de VirusTotal"), self.on_virustotal, "Ctrl+R")
        A["props"] = self._a(m, _("Propiedades"), self.on_properties, "Alt+Return",
                             icon=st.standardIcon(QStyle.SP_FileDialogInfoView))
        m.addSeparator()
        self._a(m, _("Cerrar"), self.close, "Ctrl+W")

        m = mb.addMenu(_("&Editar"))
        A["find"] = self._a(m, _("Buscar…"), self.on_find, "Ctrl+F", icon=st.standardIcon(QStyle.SP_FileDialogContentsView))
        m.addSeparator()
        A["copy"] = self._a(m, _("Copiar elementos seleccionados"), self.on_copy_selected, "Ctrl+C",
                            icon=QIcon.fromTheme("edit-copy", st.standardIcon(QStyle.SP_DialogApplyButton)))
        self._a(m, _("Pegar archivos copiados"), self.on_paste, "Ctrl+V")
        m.addSeparator()
        for k, sc in (("md5", "F7"), ("sha1", "F8"), ("crc32", "F9"), ("sha256", "F11"),
                      ("sha384", "Ctrl+F7"), ("sha512", "Ctrl+F8")):
            self._a(m, _("Copiar {v}").format(v=HASH_TITLE[k]), (lambda kk: lambda: self.on_copy_hash(kk))(k), sc)
        m.addSeparator()
        self._a(m, _("Seleccionar todo"), self.view.selectAll, "Ctrl+A")
        self._a(m, _("Deseleccionar todo"), self.view.clearSelection, "Ctrl+D")

        m = mb.addMenu(_("&Ver"))
        self._a(m, _("Mostrar líneas de cuadrícula"), lambda v: self._set_opt("show_grid_lines", v), check=o.show_grid_lines)
        self._a(m, _("Mostrar información emergente"), lambda v: self._set_opt("show_info_tip", v), check=o.show_info_tip)
        self._a(m, _("Marcar filas pares/impares"), lambda v: self._set_opt("mark_odd_even", v), check=o.mark_odd_even)
        m.addSeparator()
        self._a(m, _("Reporte HTML - todos los elementos"), lambda: self.on_html_report(False))
        self._a(m, _("Reporte HTML - elementos seleccionados"), lambda: self.on_html_report(True))
        m.addSeparator()
        self._a(m, _("Elegir columnas…"), self.on_choose_columns)
        self._a(m, _("Ajustar columnas"), lambda: self.on_autosize(False), "Ctrl++")
        self._a(m, _("Ajustar columnas y encabezados"), lambda: self.on_autosize(True), "Shift++")
        m.addSeparator()
        A["refresh"] = self._a(m, _("Actualizar (recalcular)"), self.on_refresh, "F5",
                               icon=st.standardIcon(QStyle.SP_BrowserReload))

        m = mb.addMenu(_("&Opciones"))
        hm = m.addMenu(_("Tipos de hash"))
        self.hash_acts = {}
        for k in ("md5", "sha1", "crc32", "sha256", "sha512", "sha384"):
            self.hash_acts[k] = self._a(hm, HASH_TITLE[k], (lambda kk: lambda v: self._set_hash(kk, v))(k),
                                        check=o.hash_types[k])
        cm = m.addMenu(_("Formato de CRC32"))
        g = QActionGroup(self)
        for text, dec in ((_("Hexadecimal"), False), (_("Decimal"), True)):
            a = QAction(text, self, checkable=True)
            a.setChecked(o.crc32_decimal == dec)
            a.triggered.connect(lambda _, d=dec: self._set_opt("crc32_decimal", d))
            g.addAction(a)
            cm.addAction(a)
        dm = m.addMenu(_("Carpetas al arrastrar o pegar"))
        g2 = QActionGroup(self)
        for text, sub in ((_("Agregar solo los archivos de la carpeta base"), False),
                          (_("Agregar los archivos de la carpeta base y de todas sus subcarpetas"), True)):
            a = QAction(text, self, checkable=True)
            a.setChecked(o.dragdrop_subfolders == sub)
            a.triggered.connect(lambda _, s=sub: setattr(self.opts, "dragdrop_subfolders", s))
            g2.addAction(a)
            dm.addAction(a)
        m.addSeparator()
        self._a(m, _("Mostrar la hora en GMT"), lambda v: self._set_opt("time_in_gmt", v), check=o.time_in_gmt)
        self._a(m, _("Marcar el hash que está en el portapapeles"), lambda v: self._set_opt("mark_hash_in_clipboard", v),
                check=o.mark_hash_in_clipboard)
        self._a(m, _("Marcar hashes idénticos"), lambda v: self._set_opt("mark_identicals", v), check=o.mark_identicals)
        self._a(m, _("Mostrar hashes en mayúsculas"), lambda v: self._set_opt("uppercase", v), check=o.uppercase)
        self._a(m, _("Extraer información de versión (ejecutables Windows)"),
                lambda v: self._set_opt("extract_version", v, rehash=True), check=o.extract_version)
        self._a(m, _("Agregar línea de encabezado a CSV/tabulado"), lambda v: self._set_opt("add_header_line", v),
                check=o.add_header_line)
        self._a(m, _("Mostrar avance del hash en vivo"), lambda v: self._set_opt("live_hashes", v), check=o.live_hashes)
        m.addSeparator()
        self._a(m, _("Hashes en fuente monoespaciada"), lambda v: (setattr(self, "mono_hashes", v), self.model.all_changed()),
                check=True)
        self._a(m, _("Elegir otra fuente…"), self.on_select_font)
        self._a(m, _("Usar fuente predeterminada"), self.on_default_font)
        m.addSeparator()
        self._a(m, _("Siempre visible"), lambda v: self._set_opt("always_on_top", v), check=o.always_on_top)

        m = mb.addMenu(_("A&yuda"))
        self._a(m, _("Acerca de Certificación Digital Hash"), self.on_about)

    def _build_toolbar(self):
        tb = QToolBar(_("Herramientas"))
        tb.setObjectName("cdh_toolbar")
        for k in ("add_files", "add_folder", "remove", None, "save", "copy", "props", "find", None, "refresh"):
            if k is None:
                tb.addSeparator()
            else:
                tb.addAction(self.acts[k])
        self.stop_act = QAction(self.style().standardIcon(QStyle.SP_BrowserStop), _("Detener"), self)
        self.stop_act.triggered.connect(self.on_stop)
        self.stop_act.setEnabled(False)
        tb.addAction(self.stop_act)
        self.addToolBar(tb)

    def _popup(self, pos):
        idx = self.view.indexAt(pos)
        if idx.isValid() and not self.view.selectionModel().isRowSelected(idx.row(), QModelIndex()):
            self.view.selectRow(idx.row())
        m = QMenu(self)
        self._a(m, _("Guardar elementos seleccionados…"), self.on_save_selected)
        self._a(m, _("Copiar elementos seleccionados"), self.on_copy_selected)
        self._a(m, _("Pegar archivos copiados"), self.on_paste)
        m.addSeparator()
        for k in ("md5", "sha1", "crc32", "sha256", "sha384", "sha512"):
            if self.opts.hash_types.get(k):
                self._a(m, _("Copiar {v}").format(v=HASH_TITLE[k]), (lambda kk: lambda: self.on_copy_hash(kk))(k))
        m.addSeparator()
        self._a(m, _("Reporte HTML - todos los elementos"), lambda: self.on_html_report(False))
        self._a(m, _("Reporte HTML - elementos seleccionados"), lambda: self.on_html_report(True))
        m.addSeparator()
        self._a(m, _("Ir a la carpeta en el explorador"), self.on_open_folder)
        self._a(m, _("Abrir en el sitio web de VirusTotal"), self.on_virustotal)
        self._a(m, _("Propiedades"), self.on_properties)
        m.addSeparator()
        self._a(m, _("Actualizar"), self.on_refresh)
        self._a(m, _("Detener"), self.on_stop)
        m.exec_(self.view.viewport().mapToGlobal(pos))

    # ------------------------------------------------------------------ columnas
    def _visible_keys(self):
        keys = []
        for k in self.col_order:
            if not self.col_visible.get(k, True):
                continue
            if k in HASH_KEYS and not self.opts.hash_types.get(k):
                continue
            keys.append(k)
        return keys

    def _save_widths(self):
        h = self.view.horizontalHeader()
        for i, k in enumerate(self.model.keys):
            w = h.sectionSize(i)
            if w > 5:
                self.col_width[k] = w

    def _rebuild_columns(self):
        if self.model.keys:
            self._save_widths()
            h = self.view.horizontalHeader()
            vis_order = [self.model.keys[h.logicalIndex(i)] for i in range(h.count())]
            rest = [k for k in self.col_order if k not in vis_order]
            self.col_order = vis_order + rest
        self.model.set_keys(self._visible_keys())
        for i, k in enumerate(self.model.keys):
            self.view.setColumnWidth(i, self.col_width.get(k, 100))

    # ------------------------------------------------------------------ opciones
    def _set_opt(self, name, val, rehash=False):
        setattr(self.opts, name, val)
        if name == "mark_identicals":
            core.mark_identicals(list(self.by_id.values()), self.opts)
        self._apply_view_options()
        if rehash:
            self.on_refresh()
        self.model.all_changed()

    def _set_hash(self, key, val):
        self.opts.hash_types[key] = val
        self._rebuild_columns()
        self.on_refresh()

    def _apply_view_options(self):
        o = self.opts
        self.view.setShowGrid(o.show_grid_lines)
        f = QFont()
        if o.main_font:
            f.fromString(o.main_font) or f.setFamily(o.main_font)
        self.view.setFont(f if o.main_font else QApplication.font())
        flags = self.windowFlags()
        top = bool(flags & Qt.WindowStaysOnTopHint)
        if top != o.always_on_top:
            vis = self.isVisible()
            self.setWindowFlag(Qt.WindowStaysOnTopHint, o.always_on_top)
            if vis:
                self.show()

    def on_select_font(self):
        f, ok = QFontDialog.getFont(self.view.font(), self, _("Elegir fuente"))
        if ok:
            self.opts.main_font = f.toString()
            self._apply_view_options()

    def on_default_font(self):
        self.opts.main_font = ""
        self._apply_view_options()

    # ------------------------------------------------------------------ agregar / calcular
    def add_paths(self, paths, subfolders=True, **kw):
        recs = []
        for p in paths:
            if os.path.isdir(p):
                recs += [core.FileRecord(x, **kw) for x in core.iter_folder(p, subfolders)]
            elif os.path.exists(p):
                recs.append(core.FileRecord(p, **kw))
        self._add_records(recs)

    def sync_paths(self, paths, subfolders=True):
        """Deja en la lista solo los archivos seleccionados ahora en el explorador.
        Quita los que ya no están seleccionados y agrega los nuevos; los que siguen
        seleccionados conservan su hash (no se recalculan). Los archivos agregados a mano
        en esta ventana no se tocan."""
        wanted = []
        for p in paths:
            if os.path.isdir(p):
                wanted += list(core.iter_folder(p, subfolders))
            elif os.path.exists(p):
                wanted.append(p)
        want = set(wanted)
        sel = getattr(self, "from_selection", set())
        gone = [r for r in self.model.records if r.path in sel and r.path not in want]
        if gone:
            self._remove(gone)
        self.from_selection = want
        new = [p for p in wanted if p not in self.paths]
        self._add_records([core.FileRecord(p) for p in dict.fromkeys(new)])

    def _add_records(self, recs):
        new = []
        for r in recs:
            if r.path in self.paths:
                continue
            self.paths.add(r.path)
            self.by_id[r.rid] = r
            new.append(r)
        self.model.add(new)
        if new:
            self._enqueue([r.rid for r in new])
        self._update_status()

    def _enqueue(self, rids):
        with self.queue_lock:
            self.queue.extend(rids)
            self.batch_total += len(rids)
        self.stop_req = False
        if self.thread is None or not self.thread.isRunning():
            self.thread = HashThread(self)
            self.thread.changed.connect(self._row_changed)
            self.thread.idle.connect(self._work_finished)
            self.thread.start()
        self.stop_act.setEnabled(True)

    def _row_changed(self, rid):
        self.model.row_changed(rid)
        self._update_status()

    def _work_finished(self):
        with self.queue_lock:
            if self.stop_req:
                self.queue.clear()
                self.stop_req = False
            pending = bool(self.queue)
            if not pending:
                self.batch_total = self.batch_done = 0
        if pending:
            QTimer.singleShot(0, lambda: self._enqueue([]))
            return
        self.stop_act.setEnabled(False)
        core.mark_identicals(list(self.by_id.values()), self.opts)
        self.model.all_changed()
        self._update_status()

    def _update_status(self):
        n = len(self.by_id)
        sel = len(self.view.selectionModel().selectedRows()) if self.view.selectionModel() else 0
        s = _("{n} archivo(s)").format(n=n)
        if sel:
            s += _(", {sel} seleccionado(s)").format(sel=sel)
        self.status_left.setText(s)
        cur = self.current_rec
        if cur is not None:
            self.status_right.setText(_("Calculando %d/%d  %d%%… %s") % (
                min(self.batch_done + 1, self.batch_total), self.batch_total, cur.progress, cur.path))
        else:
            groups = len({r.group for r in self.by_id.values() if r.group})
            self.status_right.setText(_("{groups} grupo(s) de archivos idénticos").format(groups=groups) if groups else "")

    def on_add_files(self):
        start = self.explorer.active.path if self.explorer else os.path.expanduser("~")
        files, _f = QFileDialog.getOpenFileNames(self, _("Seleccione uno o más archivos"), start)
        if files:
            self.add_paths(files)

    def on_add_folder(self):
        start = self.explorer.active.path if self.explorer else os.path.expanduser("~")
        d = FolderDialog(self, self.opts, start)
        if d.exec_():
            folder = d.edit.text().strip()
            self.opts.add_subfolders = d.sub.isChecked()
            if folder and os.path.isdir(folder):
                self._add_records([core.FileRecord(p) for p in core.iter_folder(folder, self.opts.add_subfolders)])

    def on_add_wildcard(self):
        start = self.explorer.active.path if self.explorer else os.path.expanduser("~")
        d = WildcardDialog(self, self.opts, start)
        if d.exec_():
            wc, depth = d.values()
            self.opts.wildcard, self.opts.wildcard_depth = wc, depth
            if wc:
                self._add_records([core.FileRecord(p) for p in core.iter_wildcard(wc, depth)])

    def on_add_process(self):
        d = ProcessDialog(self)
        if d.exec_():
            sel = d.selected()
            recs = []
            for pid, name in sel:
                exe, files = core.process_files(pid)
                recs += [core.FileRecord(p, pid=pid, pname=name, ppath=exe) for p in files]
            if sel and not recs:
                QMessageBox.warning(self, self.TITLE, _("No se pudieron leer los archivos del proceso seleccionado.\n"
                                                      "Los procesos de otros usuarios requieren privilegios de administrador."))
            self._add_records(recs)

    def on_clear_all(self):
        with self.queue_lock:
            self.queue.clear()
            self.batch_total = self.batch_done = 0
        self.by_id.clear()
        self.paths.clear()
        self.from_selection = set()
        self.model.clear()
        self._update_status()

    def _selected(self):
        rows = sorted(i.row() for i in self.view.selectionModel().selectedRows())
        return [self.model.records[r] for r in rows if r < len(self.model.records)]

    def _all(self):
        return list(self.model.records)

    def _remove(self, recs):
        for r in recs:
            self.by_id.pop(r.rid, None)
            self.paths.discard(r.path)
        self.model.remove(recs)
        core.mark_identicals(list(self.by_id.values()), self.opts)
        self.model.all_changed()
        self._update_status()

    def on_remove_selected(self):
        self._remove(self._selected())

    def _guard(self, recs):
        if self.explorer and hasattr(self.explorer, "guard"):
            return self.explorer.guard(*[r.path for r in recs])
        return True

    def on_delete_selected(self):
        recs = self._selected()
        if not recs or not self._guard(recs):
            return
        if QMessageBox.warning(self, self.TITLE, _("¿ELIMINAR PERMANENTEMENTE {n} archivo(s) del disco?\nNo se podrá deshacer.").format(n=len(recs)), QMessageBox.Yes | QMessageBox.No,
                               QMessageBox.No) != QMessageBox.Yes:
            return
        ok, errs = [], []
        for r in recs:
            try:
                os.remove(r.path)
                ok.append(r)
            except OSError as e:
                errs.append(f"{r.path}: {e.strerror}")
        self._remove(ok)
        if errs:
            QMessageBox.warning(self, self.TITLE, "\n".join(errs[:20]))

    def on_trash_selected(self):
        recs = self._selected()
        if not recs or not self._guard(recs):
            return
        if QMessageBox.question(self, self.TITLE, _("¿Mover {n} archivo(s) a la papelera?").format(n=len(recs))) != QMessageBox.Yes:
            return
        ok, errs = [], []
        for r in recs:
            try:
                p = subprocess.run(["gio", "trash", "--", r.path], capture_output=True, text=True)
                (ok if p.returncode == 0 else errs).append(r if p.returncode == 0 else f"{r.path}: {p.stderr.strip()}")
            except FileNotFoundError:
                errs.append(_("No se encontró el comando 'gio'."))
                break
        self._remove(ok)
        if errs:
            QMessageBox.warning(self, self.TITLE, "\n".join(errs[:20]))

    def on_save_selected(self):
        recs = self._selected() or self._all()
        if not recs:
            return
        filters = [f"{SAVE_DESC[fid]} (*.{ext})" for fid, _d, ext, _s in SAVE_FORMATS]
        start = self.explorer.other_pane().path if self.explorer else os.path.expanduser("~")
        last = getattr(self, "_last_filter", 0)
        fn, flt = QFileDialog.getSaveFileName(self, _("Guardar lista de hashes"),
                                              os.path.join(start, "ListaHashes." + SAVE_FORMATS[last][2]),
                                              ";;".join(filters), filters[last])
        if not fn:
            return
        i = filters.index(flt) if flt in filters else 0
        self._last_filter = i
        fid, _d, ext, _s = SAVE_FORMATS[i]
        if not os.path.splitext(fn)[1]:
            fn += "." + ext
        if self.explorer and not self.explorer.guard(os.path.dirname(fn)):
            return
        try:
            with open(fn, "w", encoding="utf-8", newline="") as fh:
                fh.write(core.export_records(recs, self.model.keys, fid, self.opts))
            self.statusBar().showMessage(_("Guardado: {fn}").format(fn=fn), 6000)
        except Exception as e:  # noqa
            QMessageBox.warning(self, self.TITLE, str(e))

    def on_html_report(self, selected_only):
        recs = self._selected() if selected_only else self._all()
        if not recs:
            return
        start = self.explorer.other_pane().path if self.explorer else os.path.expanduser("~")
        fn, _f = QFileDialog.getSaveFileName(self, _("Reporte HTML"), os.path.join(start, "reporte_hashes.html"),
                                            _("HTML (*.html)"))
        if not fn:
            return
        if self.explorer and not self.explorer.guard(os.path.dirname(fn)):
            return
        title = _("Lista de hashes de archivos")
        if self.explorer and getattr(self.explorer, "perito", ""):
            title += f" — {self.explorer.perito}"
        with open(fn, "w", encoding="utf-8") as fh:
            fh.write(core.export_records(recs, self.model.keys, "html", self.opts, title=title))
        QDesktopServices.openUrl(QUrl.fromLocalFile(fn))

    def on_open_folder(self):
        recs = self._selected()
        if not recs:
            return
        p = recs[0].path
        if self.explorer:
            self.explorer.goto_file(p)
            self.explorer.show_window() if hasattr(self.explorer, "show_window") else self.explorer.raise_()
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(os.path.dirname(p)))

    def on_virustotal(self):
        recs = self._selected()
        if not recs:
            return
        r = recs[0]
        h = r.hashes.get("sha256") or (core.sha256_file(r.path) if os.path.isfile(r.path) else None)
        if h:
            QDesktopServices.openUrl(QUrl(core.virustotal_url(h)))

    def on_properties(self):
        recs = self._selected()
        if recs:
            PropertiesDialog(self, recs[0], self.opts).exec_()

    def on_find(self):
        if self.find_dlg is None:
            self.find_dlg = FindDialog(self, self._do_find)
        self.find_dlg.show()
        self.find_dlg.raise_()
        self.find_dlg.edit.setFocus()

    def _do_find(self, text, match_case, forward):
        if not text or not self.model.records:
            return
        t = text if match_case else text.lower()
        n = len(self.model.records)
        cur = self.view.currentIndex().row()
        rng = range(cur + 1, cur + 1 + n) if forward else range(cur - 1 + n, cur - 1, -1)
        for i in rng:
            r = self.model.records[i % n]
            for k in self.model.keys:
                v = core.fmt_value(r, k, self.opts)
                if (v if match_case else v.lower()).find(t) >= 0:
                    self.view.selectRow(i % n)
                    self.view.scrollTo(self.model.index(i % n, 0))
                    return
        QMessageBox.information(self, self.TITLE, _("No se encontró «{text}».").format(text=text))

    def on_copy_selected(self):
        recs = self._selected()
        if recs:
            QApplication.clipboard().setText(core.export_records(recs, self.model.keys, "tab", self.opts))

    def on_copy_hash(self, key):
        recs = self._selected()
        vals = [core.fmt_value(r, key, self.opts) for r in recs]
        vals = [v for v in vals if v]
        if vals:
            QApplication.clipboard().setText("\n".join(vals))

    def on_paste(self):
        md = QApplication.clipboard().mimeData()
        paths = []
        if md.hasFormat("x-special/gnome-copied-files"):
            lines = bytes(md.data("x-special/gnome-copied-files")).decode("utf-8", "ignore").splitlines()[1:]
            paths = [QUrl(u).toLocalFile() for u in lines if u.strip()]
        elif md.hasUrls():
            paths = [u.toLocalFile() for u in md.urls() if u.isLocalFile()]
        else:
            for line in (md.text() or "").splitlines():
                line = line.strip().strip('"')
                if line.startswith("file://"):
                    line = urllib.parse.unquote(line[7:])
                if line and os.path.exists(line):
                    paths.append(line)
        self.add_paths([p for p in paths if p], subfolders=self.opts.dragdrop_subfolders)

    def on_choose_columns(self):
        self._rebuild_columns()
        d = ColumnsDialog(self, self.col_order, self.col_visible, self.col_width)
        if d.exec_():
            self.col_order, self.col_visible, self.col_width = d.result_values()
            self.model.keys = []
            self._rebuild_columns()

    def on_autosize(self, headers):
        h = self.view.horizontalHeader()
        for i in range(len(self.model.keys)):
            self.view.resizeColumnToContents(i)
            if headers:
                w = h.fontMetrics().horizontalAdvance(self.model.headerData(i, Qt.Horizontal)) + 24
                if h.sectionSize(i) < w:
                    h.resizeSection(i, w)

    def on_refresh(self):
        recs = self._all()
        with self.queue_lock:
            self.queue.clear()
            self.batch_total = self.batch_done = 0
        for r in recs:
            r.status = "pending"
            r.hashes = {}
            r.group = 0
        self.model.all_changed()
        if recs:
            self._enqueue([r.rid for r in recs])

    def on_stop(self):
        self.stop_req = True

    def _on_clip_change(self):
        t = (QApplication.clipboard().text() or "").strip().lower()
        new = t if (t and len(t) <= 128 and all(c in "0123456789abcdef" for c in t)) else ""
        if new != self.clip_hash:
            self.clip_hash = new
            self.model.all_changed()

    def on_about(self):
        QMessageBox.about(self, _("Acerca de Certificación Digital Hash"),
                          _("<h3>Certificación Digital Hash {APP_VERSION}</h3><p>Desarrollado por <b>M.C. Héctor Fuentes Estolano</b><br>Perito en Informática Forense</p><p>Calcula MD5, SHA1, CRC32, SHA-256, SHA-512 y SHA-384 de uno o más archivos, marca archivos idénticos y exporta a texto, CSV, HTML y XML.</p><p>Integrado en HF File Explorer. Reimplementación independiente inspirada en HashMyFiles de NirSoft; no afiliada a NirSoft.</p>").format(APP_VERSION=core.APP_VERSION))

    # ------------------------------------------------------------------ cierre
    def save_config(self):
        self._rebuild_columns()
        cols = {"Order": ",".join(self.col_order)}
        for k in COL_KEYS:
            cols["V." + k] = "1" if self.col_visible.get(k, True) else "0"
            cols["W." + k] = str(self.col_width.get(k, 100))
        extra = {"Columns": cols, "WinPos": {"Width": str(self.width()), "Height": str(self.height())}}
        try:
            core.save_config(self.opts, extra)
        except Exception:
            pass

    def closeEvent(self, e):
        self.stop_req = True
        if self.thread is not None:
            self.thread.wait(5000)
        self.save_config()
        super().closeEvent(e)
