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
        dlg = self.E.ThemeManager(self.w)
        self.assertGreaterEqual(dlg.list.count(), len(temas.BUILTIN) + 1)
        dlg.close()


if __name__ == "__main__":
    unittest.main()
