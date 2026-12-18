# SPDX-License-Identifier: GPL-3.0-or-later
"""Copia de entrega con cadena de custodia: hashes, fechas conservadas y registro en ambos lugares."""
import hashlib
import os
import sys
import tempfile
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

try:
    from PyQt5.QtWidgets import QApplication
    HAY_QT = True
except ImportError:
    HAY_QT = False


@unittest.skipUnless(HAY_QT and sys.platform.startswith("linux"), "solo Linux con PyQt5")
class PruebasEntrega(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.home = tempfile.TemporaryDirectory()
        os.environ["HOME"] = cls.home.name
        cls.app = QApplication.instance() or QApplication([])
        import entrega_custodia
        cls.EC = entrega_custodia

    def test_copia_con_cadena_de_custodia(self):
        EC = self.EC
        caso = os.path.join(self.home.name, "Casos", "7707-2026")
        os.makedirs(os.path.join(caso, "VIDEOS", "sub"))
        viejo = 1600000000
        datos = {}
        for rel, n in (("VIDEOS/a.dav", 3), ("VIDEOS/sub/b.mp4", 1), ("Nota.txt", 0)):
            p = os.path.join(caso, rel)
            b = os.urandom(n * 1024 * 1024 + 77)
            with open(p, "wb") as f:
                f.write(b)
            os.utime(p, (viejo + 5, viejo))
            datos[rel] = hashlib.sha256(b).hexdigest()
        usb = os.path.join(self.home.name, "media", "EVIDENCIA")
        os.makedirs(usb)
        orig = (EC.disk_partitions, EC.device_details)
        EC.disk_partitions = lambda disk: [("/dev/sdz1", "exfat", usb)]
        EC.device_details = lambda disk: {"ruta": disk, "tamano": 8 * 1024 ** 3}
        try:
            d = {"path": "/dev/sdz1", "disk": "/dev/sdz", "label": "USB", "size": 8 * 1024 ** 3}
            dlg = EC.EntregaDialog(None, d, [os.path.join(caso, "VIDEOS"), os.path.join(caso, "Nota.txt")])
            self.assertTrue(dlg.empty)
            dlg.start()
            t0 = time.time()
            while time.time() - t0 < 60 and not (dlg.worker and dlg.worker.isFinished() and dlg.eject_btn.isVisibleTo(dlg)):
                self.app.processEvents()
                time.sleep(0.05)
            for rel, h in datos.items():
                p = os.path.join(usb, rel)
                with open(p, "rb") as f:
                    self.assertEqual(hashlib.sha256(f.read()).hexdigest(), h)
                self.assertEqual(int(os.stat(p).st_mtime), viejo)          # fecha conservada
                self.assertEqual(int(os.stat(os.path.join(caso, rel)).st_mtime), viejo)   # origen sin cambios
            reg = [x for x in os.listdir(usb) if x.startswith("CADENA_DE_CUSTODIA_")]
            self.assertEqual(len(reg), 1)
            for lugar in (usb, caso):
                carpeta = os.path.join(lugar, reg[0])
                for f in ("manifiesto_hashes.csv", "hashes.sha256", "hashes.md5", "acta_entrega.html", "bitacora.log"):
                    self.assertTrue(os.path.exists(os.path.join(carpeta, f)), (lugar, f))
            with open(os.path.join(usb, reg[0], "hashes.sha256")) as f:
                lineas = dict(reversed(x.strip().split("  ", 1)) for x in f if x.strip())
            self.assertEqual(lineas, datos)
        finally:
            EC.disk_partitions, EC.device_details = orig

    def test_unidad_con_archivos_obliga_a_borrar(self):
        EC = self.EC
        usb = os.path.join(self.home.name, "usb_llena")
        os.makedirs(os.path.join(usb, "System Volume Information"))
        with open(os.path.join(usb, "viejo.docx"), "w") as f:
            f.write("x")
        orig = EC.disk_partitions
        EC.disk_partitions = lambda disk: [("/dev/sdy1", "vfat", usb)]
        try:
            dlg = EC.EntregaDialog(None, {"path": "/dev/sdy1", "disk": "/dev/sdy", "size": 1 << 30}, [])
            self.assertFalse(dlg.empty)
            self.assertTrue(dlg.wipe.isChecked())
            self.assertTrue(dlg.wipe.isEnabled())          # se puede quitar: formato rápido
            dlg.wipe.setChecked(False)
            self.assertTrue(dlg.fs.isEnabled())
            self.assertFalse(dlg.passes.isEnabled())
            self.assertIn("FORMATO RÁPIDO", dlg.quick_note.text())
        finally:
            EC.disk_partitions = orig


if __name__ == "__main__":
    unittest.main()
