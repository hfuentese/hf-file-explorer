# SPDX-License-Identifier: GPL-3.0-or-later
"""Pruebas del sistema de temas y del convertidor de Directory Opus (.dlt)."""
import io
import json
import os
import sys
import tempfile
import unittest
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

try:
    from PyQt5.QtWidgets import QApplication
    HAY_QT = True
except ImportError:
    HAY_QT = False

DLT_XML = """<?xml version="1.0" encoding="UTF-8"?>
<opus_theme_nc name="Prueba Opus" author="Alguien" color_set_bank="dark">
  <fonts><files>Cascadia Mono/-12,400,0,0,0,1,0,100,10</files></fonts>
  <colors version="13">
    <named_colors fd_background_source="#282A36" fd_files_unselected_text="#F8F8F2"
       fd_dirs_unselected_text="#BD93F9" fd_files_selected_background="#44475A"
       fd_files_selected_text="#50FA7B" vs_header_background="#44475A" vs_header_text="#F8F8F2"
       foldertab_sel_background="#454B83" opusstatusbar_text="#FF79C6"/>
  </colors>
</opus_theme_nc>"""


def dlt(xml):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("theme.xml", xml)
        z.writestr("preview.jpg", b"\xff\xd8")
    return b.getvalue()


@unittest.skipUnless(HAY_QT, "PyQt5 no está instalado")
class PruebasTemas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.TemporaryDirectory()
        os.environ["HOME"] = cls.home.name
        os.environ["XDG_CONFIG_HOME"] = os.path.join(cls.home.name, ".config")
        os.environ["APPDATA"] = os.path.join(cls.home.name, "AppData")
        cls.app = QApplication.instance() or QApplication([])
        import temas
        cls.T = temas

    def test_convertir_opus(self):
        t = self.T.import_bytes(dlt(DLT_XML), "x.dlt")
        self.assertEqual(t["name"], "Prueba Opus")
        self.assertTrue(t["dark"])
        self.assertEqual(t["colors"]["base"], "#282a36")
        self.assertEqual(t["colors"]["folder_text"], "#bd93f9")
        self.assertEqual(t["colors"]["selection_text"], "#50fa7b")
        self.assertEqual(t["font"], {"family": "Cascadia Mono", "size": 10, "bold": False})
        for k in self.T.ROLE_KEYS:                       # todo color queda definido
            self.assertRegex(t["colors"][k], r"^#[0-9a-f]{6}$")

    def test_opus_con_pocos_colores_es_legible(self):
        xml = '<opus_theme_nc name="Mini"><colors><named_colors fd_background_source="#FFFFFF" ' \
              'fd_files_unselected_text="#FEFEFE"/></colors></opus_theme_nc>'
        t = self.T.import_bytes(dlt(xml))
        self.assertFalse(t["dark"])
        self.assertGreaterEqual(self.T.contrast(t["colors"]["file_text"], t["colors"]["base"]), 3.0)

    def test_archivos_invalidos(self):
        for data in (b"hola", dlt("<otra_cosa/>"), json.dumps({"x": 1}).encode()):
            with self.assertRaises(self.T.ThemeError):
                self.T.import_bytes(data)

    def test_guardar_exportar_importar(self):
        t = self.T.import_bytes(dlt(DLT_XML))
        tid = self.T.save_user_theme(t)
        self.assertEqual(self.T.find(tid)["name"], "Prueba Opus")
        fn = os.path.join(self.home.name, "t.hftema")
        self.T.export_theme(self.T.find(tid), fn)
        t2 = self.T.import_file(fn)
        self.assertEqual(t2["colors"], self.T.find(tid)["colors"])
        self.T.delete_user_theme(tid)
        self.assertIsNone(self.T.find(tid))

    def test_temas_incluidos_legibles(self):
        for t in self.T.BUILTIN:
            c = self.T.normalize(t)["colors"]
            for fg, bg in (("file_text", "base"), ("folder_text", "base"), ("icon", "toolbar_bg"),
                           ("selection_text", "selection")):
                self.assertGreaterEqual(self.T.contrast(c[fg], c[bg]), 3.0, (t["id"], fg))

    def test_tema_base_azul(self):
        self.assertEqual([t["id"] for t in self.T.BUILTIN[:2]], [self.T.HF_BLUE, self.T.HF_BLUE_DARK])
        for t in self.T.BUILTIN:
            c = self.T.normalize(t)["colors"]
            for fg in ("menubar_text", "brand"):
                self.assertGreaterEqual(self.T.contrast(c[fg], c["menubar_bg"]), 3.0, (t["id"], fg))

    def test_tema_anterior_sin_barra_de_menus(self):
        """Los temas guardados antes de la 1.12 usan su propio fondo en la barra de menús."""
        t = self.T.normalize({"name": "Viejo", "dark": False,
                              "colors": {"window": "#eee8d5", "window_text": "#073642", "accent": "#cb4b16"}})
        self.assertEqual(t["colors"]["menubar_bg"], "#eee8d5")
        self.assertEqual(t["colors"]["menubar_text"], "#073642")
        self.assertEqual(t["colors"]["brand"], "#cb4b16")

    def test_iconos(self):
        import iconos_ui
        for name in iconos_ui.PATHS:
            self.assertFalse(self.T.icon(name, "#333333").isNull(), name)


if __name__ == "__main__":
    unittest.main()
