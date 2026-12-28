# SPDX-License-Identifier: GPL-3.0-or-later
"""Prueba básica de la interfaz sin pantalla (QT_QPA_PLATFORM=offscreen)."""
import os
import sys
import tempfile
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

try:
    from PyQt5.QtWidgets import QApplication
    from PyQt5.QtCore import QEventLoop, QTimer
    HAY_QT = True
except ImportError:
    HAY_QT = False


def esperar(ms=400):
    lazo = QEventLoop()
    QTimer.singleShot(ms, lazo.quit)
    lazo.exec_()


@unittest.skipUnless(HAY_QT, "PyQt5 no está instalado")
class PruebasInterfaz(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.TemporaryDirectory()
        os.environ["HOME"] = cls.home.name
        os.environ["XDG_CONFIG_HOME"] = os.path.join(cls.home.name, ".config")
        cls.app = QApplication.instance() or QApplication([])
        import HFFileExplorer as E
        cls.E = E
        cls.w = E.MainWindow()
        cls.w.prefs["usb_ask"] = False
        cls.w.show()
        esperar()

    @classmethod
    def tearDownClass(cls):
        cls.w.quitting = True
        cls.w.close()
        cls.home.cleanup()

    def test_ventana_y_paneles(self):
        self.assertEqual(self.w.windowTitle(), self.E.APP_NAME)
        self.assertTrue(self.w.left_dock.isVisible() and self.w.right_dock.isVisible())

    def test_navegar(self):
        self.w.left.tab().navigate(self.home.name)
        esperar()
        norm = lambda p: os.path.normcase(os.path.realpath(p))
        self.assertEqual(norm(self.w.left.path), norm(self.home.name))

    def test_proteccion_bloquea_escritura(self):
        self.w.protected_roots.add(self.home.name)
        self.assertTrue(self.w.protected(os.path.join(self.home.name, "x")))
        self.w.protected_roots.discard(self.home.name)
        self.assertFalse(self.w.protected(os.path.join(self.home.name, "x")))

    def test_disenos(self):
        for clave, _ in self.E.MainWindow.LAYOUTS:
            self.w.apply_layout(clave)
            esperar(150)
        self.w.apply_layout("tres_der")

    def test_incluir_subcarpetas(self):
        base = os.path.join(self.home.name, "plana")
        for i in range(30):
            d = os.path.join(base, f"c{i}", "sub")
            os.makedirs(d)
            for j in range(100):
                open(os.path.join(d, f"a{j}.txt"), "w").close()
        self.w.left.tab().navigate(base)
        esperar(200)
        self.w.left.flat_btn.setChecked(True)
        for _i in range(100):
            if not self.w.left.tab().flat_loading:
                break
            esperar(100)
        self.assertEqual(self.w.left.tab().flat_model.rowCount(), 3000)
        self.w.left.flat_btn.setChecked(False)
        self.assertFalse(self.w.left.tab().flat)

    def test_unidad_se_abre_en_panel_configurado(self):
        E = self.E
        mp = os.path.join(self.home.name, "media", "USB")
        os.makedirs(mp, exist_ok=True)
        dev = {"path": "/dev/sdz1", "disk": "/dev/sdz", "label": "USB", "fstype": "vfat", "size": 1,
               "mountpoint": mp, "model": "X", "kind": "Memoria USB"}
        orig = (E.read_usb_devices, E.mount_is_ro)
        E.read_usb_devices, E.mount_is_ro = (lambda: {"/dev/sdz1": dev}), (lambda m: True)
        try:
            self.w.prefs["usb_target"] = "Panel 2"
            self.w.disk_choice["/dev/sdz"] = "lectura"
            self.w._ensure_open("/dev/sdz")
            self.assertTrue(any(t.path == mp for t in self.w.right.tab_list()))
            self.assertIn(mp, self.w.protected_roots)
        finally:
            E.read_usb_devices, E.mount_is_ro = orig
            self.w.protected_roots.discard(mp)
            self.w.prefs["usb_target"] = "Panel 1"

    @unittest.skipIf(sys.platform == "win32", "el bloqueo en vivo de unidades es solo de Linux por ahora")
    def test_bloquear_desbloquear_usb_en_vivo(self):
        E = self.E
        mp = os.path.join(self.home.name, "media", "MEMO")
        os.makedirs(mp, exist_ok=True)
        dev = {"path": "/dev/sdy1", "disk": "/dev/sdy", "label": "MEMO", "fstype": "vfat", "size": 1,
               "mountpoint": mp, "model": "X", "kind": "Memoria USB"}
        ro = {"v": True}
        cmds = []
        orig = (E.read_usb_devices, E.mount_is_ro, self.w._run_cmd, E.shutil.which)
        E.shutil.which = lambda c: "/usr/bin/" + c
        E.read_usb_devices = lambda: {"/dev/sdy1": dev}
        E.mount_is_ro = lambda m: ro["v"] if m == mp else False
        known = self.w.usb.known
        self.w.usb.known = {"/dev/sdy1": dev}

        def fake_run(c, tag, cb):
            cmds.append(c)
            ro["v"] = c[-1][-1] == "ro"
            cb(tag, 0, "")
        self.w._run_cmd = fake_run
        try:
            self.w.protected_roots.add(mp)
            self.w.left.tab().navigate(mp)
            esperar(100)
            self.assertTrue(self.w.left.is_protected_view())
            self.w.left._lock_clicked(False)             # candado: desbloquear
            self.assertNotIn(mp, self.w.protected_roots)
            self.assertFalse(ro["v"])                     # se volvió a montar para escribir
            self.assertEqual(cmds[-1][-1][-1], "rw")
            self.assertFalse(self.w.left.is_protected_view())
            self.w.left._lock_clicked(True)              # candado: bloquear
            self.assertIn(mp, self.w.protected_roots)
            self.assertTrue(ro["v"])
            self.assertTrue(self.w.left.is_protected_view())
        finally:
            E.read_usb_devices, E.mount_is_ro = orig[0], orig[1]
            self.w._run_cmd = orig[2]
            E.shutil.which = orig[3]
            self.w.usb.known = known
            self.w.protected_roots.discard(mp)
            self.w.live_mode.clear()
            self.w.left.tab().navigate(self.home.name)

    def _unidad(self, nombre, montada=True, ro=False):
        """Unidad simulada que responde a udisksctl; devuelve (estado, comandos)."""
        from unittest import mock
        E = self.E
        mp = os.path.join(self.home.name, "media", nombre)
        os.makedirs(mp, exist_ok=True)
        e = {"mp": mp if montada else None, "ro": ro, "falla_rw": False}
        base = {"path": f"/dev/{nombre}1", "disk": f"/dev/{nombre}", "label": nombre, "fstype": "vfat", "size": 1,
                "model": "X", "kind": "Memoria USB"}
        leer = lambda: {base["path"]: dict(base, mountpoint=e["mp"])}
        cmds = []

        def run(cs, tag, cb):
            rc = 0
            for c in cs:
                cmds.append(" ".join([c[1]] + c[5:]) if c[1] == "mount" else c[1])
                if c[1] == "unmount":
                    e["mp"] = None
                elif c[-1] == "rw" and e["falla_rw"]:
                    rc = 1
                    break
                else:
                    e["mp"], e["ro"] = mp, c[-1] == "ro"
            cb(tag, rc, "" if rc == 0 else "write-protected")
        for p in (mock.patch.object(E, "read_usb_devices", leer), mock.patch.object(self.w, "_run_cmd", run),
                  mock.patch.object(E, "mount_is_ro", lambda m: m == mp and bool(e["mp"]) and e["ro"]),
                  mock.patch.object(E.shutil, "which", lambda c: "/usr/bin/" + c),
                  mock.patch.object(self.w.usb, "known", leer()), mock.patch.object(self.w.usb, "reader", leer)):
            p.start()
            self.addCleanup(p.stop)

        def limpiar():
            self.w.protected_roots.discard(mp)
            self.w.live_mode.pop(base["path"], None)
            self.w.disk_choice.pop(base["disk"], None)
            for pane in self.w.panes:
                for t in pane.tab_list():
                    if t.path.startswith(mp):
                        t.navigate(self.home.name)
        self.addCleanup(limpiar)
        return e, cmds, leer

    def _elegir(self, d, opcion):
        import forense_adquisicion as F
        from unittest import mock

        def aceptar(dlg):
            next(b for b in dlg.group.buttons() if b.property("key") == opcion).setChecked(True)
            return 1
        with mock.patch.object(F.DeviceActionDialog, "exec_", aceptar):
            self.w.ask_device_action(d)

    @unittest.skipIf(sys.platform == "win32", "solo Linux por ahora")
    def test_aviso_lectura_y_escritura(self):
        for montada, ro in ((True, False), (True, True), (False, False)):
            with self.subTest(montada=montada, ro=ro):
                e, cmds, leer = self._unidad(f"rw{int(montada)}{int(ro)}", montada, ro)
                d = list(leer().values())[0]
                self._elegir(d, "escritura")
                esperar(700)
                self.assertTrue(e["mp"])
                self.assertFalse(e["ro"])
                self.assertFalse(self.w.usb_is_locked(list(leer().values())[0]))
                self.assertTrue(any(t.path == e["mp"] for p in self.w.panes for t in p.tab_list()))
                self.doCleanups()

    @unittest.skipIf(sys.platform == "win32", "solo Linux por ahora")
    def test_aviso_solo_lectura_monta_en_ro(self):
        e, cmds, leer = self._unidad("solo", True, False)
        self._elegir(list(leer().values())[0], "lectura")
        esperar(700)
        self.assertEqual(cmds, ["unmount", "mount ro"])
        self.assertIn(e["mp"], self.w.protected_roots)

    @unittest.skipIf(sys.platform == "win32", "solo Linux por ahora")
    def test_cada_cambio_desmonta_y_monta(self):
        e, cmds, leer = self._unidad("cambio", True, False)      # montada rw, protegida solo por el programa
        self.w.protected_roots.add(e["mp"])
        self.w.usb_set_writable(list(leer().values())[0], True)
        self.assertEqual(cmds, ["unmount", "mount rw"])
        self.w.usb_set_writable(list(leer().values())[0], False)
        self.assertEqual(cmds[2:], ["unmount", "mount ro"])

    @unittest.skipIf(sys.platform == "win32", "solo Linux por ahora")
    def test_unidad_con_seguro_queda_en_solo_lectura(self):
        from unittest import mock
        e, cmds, leer = self._unidad("seguro", True, True)
        e["falla_rw"] = True
        with mock.patch.object(self.E.QMessageBox, "warning") as aviso:
            self.w.usb_set_writable(list(leer().values())[0], True)
        self.assertEqual(aviso.call_count, 1)
        self.assertTrue(e["mp"] and e["ro"])
        self.assertTrue(self.w.usb_is_locked(list(leer().values())[0]))

    @unittest.skipIf(sys.platform == "win32", "solo Linux por ahora")
    def test_unidad_ignorada_se_abre_despues(self):
        e, cmds, leer = self._unidad("ignorada", False)
        self.w.disk_choice["/dev/ignorada"] = "ignorar"
        self.w.usb_mount(list(leer().values())[0], True)
        esperar(900)
        self.assertTrue(any(t.path == e["mp"] for p in self.w.panes for t in p.tab_list()))
        self.assertFalse(e["ro"])

    def test_copiar_con_ventana_de_progreso(self):
        src = os.path.join(self.home.name, "origen_copia")
        sub = os.path.join(src, "sub")
        os.makedirs(sub)
        for i in range(5):
            with open(os.path.join(sub if i % 2 else src, f"v{i}.dav"), "wb") as f:
                f.write(os.urandom(3 * 1024 * 1024))
        dst = os.path.join(self.home.name, "destino_copia")
        os.makedirs(dst)
        self.w.run_op("copy", [src], dst)
        w = self.w.workers[-1]
        for _i in range(300):
            if w not in self.w.workers:
                break
            esperar(50)
        dlgs = [d for d in QApplication.topLevelWidgets() if isinstance(d, self.E.OpProgressDialog)]
        self.assertTrue(dlgs)
        d = dlgs[-1]
        self.assertEqual(len(d.rows), 5)
        self.assertEqual(d.n_done, 5)
        self.assertTrue(all("✓" in it.text(2) for it in d.rows.values()))
        for i in range(5):
            self.assertTrue(os.path.exists(os.path.join(dst, "origen_copia", "sub" if i % 2 else "", f"v{i}.dav")))

    def test_panel_unidades(self):
        self.assertTrue(self.w.drives_dock.isVisible())
        self.w.drives_panel.refresh(force=True)
        self.assertGreater(self.w.drives_panel.list.count(), 0)   # al menos «Sistema /» o C:

    def test_temas(self):
        import temas
        for t in [temas.SYSTEM_ID] + [x["id"] for x in temas.BUILTIN] + ["Oscuro"]:
            self.w.apply_theme(t)
            esperar(50)
            self.assertFalse(self.E.std_icon("go-up").isNull())
        self.assertEqual(self.w.theme, "oscuro")          # nombre antiguo convertido
        self.w.apply_theme("no-existe")
        self.assertEqual(self.w.theme, temas.SYSTEM_ID)
        self.assertIn(self.w.resolve_theme(temas.SYSTEM_ID)["id"], (temas.HF_BLUE, temas.HF_BLUE_DARK))
        dlg = self.E.ThemeManager(self.w)
        self.assertGreaterEqual(dlg.list.count(), len(temas.BUILTIN) + 1)
        dlg.close()


if __name__ == "__main__":
    unittest.main()
