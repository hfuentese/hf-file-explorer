# SPDX-License-Identifier: GPL-3.0-or-later
"""Paquetes .hfx: creación, comprobación, extracción y ventanas."""
import json
import os
import sys
import tempfile
import time
import unittest
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import intercambio  # noqa: E402

try:
    from PyQt5.QtWidgets import QApplication
    HAY_QT = True
except ImportError:
    HAY_QT = False


class Base(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = t.name
        self.src = os.path.join(self.d, "USB")
        os.makedirs(os.path.join(self.src, "sub"))
        for rel, b in (("huella.png", b"\x89PNG datos"), (os.path.join("sub", "nota.txt"), b"hola")):
            with open(os.path.join(self.src, rel), "wb") as f:
                f.write(b)
            os.utime(os.path.join(self.src, rel), (1600000005, 1600000000))

    def alterar(self, origen, cambio):
        destino = os.path.join(self.d, "alterado.hfx")
        with zipfile.ZipFile(origen) as z:
            m = {n: z.read(n) for n in z.namelist()}
        cambio(m)
        with zipfile.ZipFile(destino, "w") as z:
            for n, b in m.items():
                z.writestr(n, b)
        return destino


class PruebasFormato(Base):
    def crear(self):
        p = os.path.join(self.d, "a.hfx")
        intercambio.create(p, "HexaForensic", "0.11.0", {"expediente": "917/2026"},
                           [{"ruta": "a.txt", "origen": b"uno"}, {"ruta": "b.txt", "origen": b"dos"}])
        return p

    def test_detecta_archivo_alterado_y_no_lo_extrae(self):
        mal = self.alterar(self.crear(), lambda m: m.update({"archivos/a.txt": b"otro"}))
        with intercambio.Package(mal) as p:
            self.assertEqual(p.verify(), {"archivos/a.txt": "altered"})
            with self.assertRaises(intercambio.PackageError):
                p.extract(p.files[0], os.path.join(self.d, "x"))
            self.assertFalse(os.path.exists(os.path.join(self.d, "x", "a.txt")))

    def test_rechaza_rutas_peligrosas(self):
        for ruta in ("../x", "archivos/../../x", "/x", "archivos/C:/x"):
            def cambio(m, ruta=ruta):
                i = json.loads(m[intercambio.MANIFEST])
                i["archivos"][0]["ruta"] = ruta
                m[intercambio.MANIFEST] = json.dumps(i).encode()
            p = os.path.join(self.d, "a.hfx")
            if os.path.exists(p):
                os.remove(p)
            with self.assertRaises(intercambio.PackageError) as e:
                intercambio.Package(self.alterar(self.crear(), cambio))
            self.assertEqual(e.exception.code, "unsafe")


@unittest.skipUnless(HAY_QT, "requiere PyQt5")
class PruebasVentanas(Base):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def esperar(self, dlg):
        t0 = time.time()
        while time.time() - t0 < 20 and dlg.busy():
            self.app.processEvents()
            time.sleep(0.01)
        self.app.processEvents()
        self.assertFalse(dlg.busy())

    def test_crear_abrir_y_extraer(self):
        import intercambio_ui as U
        c = U.CreateDialog(None, [self.src], self.d)
        c.case.expediente.setText("917/2026")
        c.start()
        self.esperar(c)
        self.assertIn("SHA-256", c.result.text())
        o = U.OpenDialog(None, c.path)
        self.esperar(o)
        self.assertEqual(o.problems, {})
        self.assertEqual(o.pkg.case["expediente"], "917/2026")
        destino = os.path.join(self.d, "salida")
        os.makedirs(destino)
        o.extract_to(destino)
        self.esperar(o)
        f = os.path.join(o.folder, "USB", "sub", "nota.txt")
        with open(f, "rb") as h:
            self.assertEqual(h.read(), b"hola")
        self.assertEqual(int(os.stat(f).st_mtime), 1600000000)
        self.assertEqual(int(os.stat(os.path.join(self.src, "huella.png")).st_mtime), 1600000000)
        o.reject()

    def test_abrir_alterado_avisa_y_extrae_solo_lo_integro(self):
        import intercambio_ui as U
        p = os.path.join(self.d, "a.hfx")
        intercambio.create(p, "BioClave", "1.4.0", {}, U.collect([self.src])[0])
        o = U.OpenDialog(None, self.alterar(p, lambda m: m.update({"archivos/USB/huella.png": b"x"})))
        self.esperar(o)
        self.assertEqual(o.problems, {"archivos/USB/huella.png": "altered"})
        self.assertTrue(o.extract_btn.isEnabled())
        destino = os.path.join(self.d, "salida")
        os.makedirs(destino)
        o.extract_to(destino)
        self.esperar(o)
        self.assertEqual(os.listdir(os.path.join(o.folder, "USB")), ["sub"])
        o.reject()

    @unittest.skipIf(sys.platform == "win32", "los enlaces requieren permisos en Windows")
    def test_no_sigue_enlaces(self):
        import intercambio_ui as U
        os.symlink("/etc/hostname", os.path.join(self.src, "enlace"))
        os.symlink("/etc", os.path.join(self.src, "carpeta"))
        items, omitidos = U.collect([self.src])
        self.assertEqual([i["ruta"] for i in items], ["USB/huella.png", "USB/sub/nota.txt"])
        self.assertEqual(len(omitidos), 2)


if __name__ == "__main__":
    unittest.main()
