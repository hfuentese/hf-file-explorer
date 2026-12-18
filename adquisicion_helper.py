#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 M.C. Héctor Fuentes Estolano <perito@hectorfe.com>
"""
Auxiliar de adquisición forense bit a bit (HF File Explorer).

Se ejecuta con privilegios (pkexec) cuando el usuario no puede leer el dispositivo.
Lee el ORIGEN en bloques, nunca escribe en él, y calcula los hashes mientras copia.

Modos:
  image  --src DISPOSITIVO --dst RUTA_BASE [--split BYTES] --algos md5,sha1,sha256 [--verify]
  clone  --src DISPOSITIVO --dst DISPOSITIVO_DESTINO --algos ... [--verify]
  wipe   --dst DISPOSITIVO --passes N --fs exfat|vfat --label NOMBRE
         Borrado seguro de una unidad USB (N pasadas; 0 = formato rápido sin sobrescribir), nueva tabla de
         particiones con una partición y sistema de archivos nuevo. Solo acepta unidades USB o extraíbles
         que no tengan montado el sistema.

Protocolo de salida (una línea por evento, en stdout):
  INFO total=<bytes> bs=<bytes>
  SEG <ruta>                       segmento creado
  PROG <bytes_leidos>
  BAD <offset> <bytes>             bloque ilegible (se rellenó con ceros)
  HASH <algoritmo> <hex>           hash del origen (calculado durante la lectura)
  VPROG <bytes>                    avance de la verificación
  VHASH <algoritmo> <hex>          hash de la copia (relectura de la imagen o del clon)
  SRC2 <algoritmo> <hex>           hash de una segunda lectura del origen (si --verify)
  PASS <n> <total> <patron>         inicio de una pasada de borrado (modo wipe)
  STEP <texto>                     paso del modo wipe (particiones, formato)
  PART <ruta>                      partición nueva (modo wipe)
  DONE | CANCELLED | ERROR <mensaje>
Cancelar: escribir «CANCEL» o cerrar la entrada estándar.
"""
import os
import sys
import time
import hashlib
import argparse
import threading

CANCEL = threading.Event()


def out(*a):
    sys.stdout.write(" ".join(str(x) for x in a) + "\n")
    sys.stdout.flush()


def watch_stdin():
    try:
        for line in sys.stdin:
            if line.strip().upper() == "CANCEL":
                CANCEL.set()
                return
    except Exception:
        pass
    CANCEL.set()          # entrada cerrada = el programa principal terminó


def dev_size(path):
    fd = os.open(path, os.O_RDONLY)
    try:
        return os.lseek(fd, 0, os.SEEK_END)
    finally:
        os.close(fd)


def chown_to_caller(path):
    uid = os.environ.get("PKEXEC_UID") or os.environ.get("SUDO_UID")
    if uid and os.geteuid() == 0:
        try:
            import pwd
            gid = pwd.getpwuid(int(uid)).pw_gid
            os.chown(path, int(uid), gid)
        except Exception:
            pass


def read_stream(src, total, bs, algos, sink=None, prog_tag="PROG", report_bad=True):
    """Lee src completo (hasta total), alimenta los hashes y opcionalmente un destino."""
    hs = {a: hashlib.new(a) for a in algos}
    fd = os.open(src, os.O_RDONLY | getattr(os, "O_NOATIME", 0) if os.geteuid() == 0 else os.O_RDONLY)
    done, last = 0, 0.0
    try:
        while done < total:
            if CANCEL.is_set():
                return None
            n = min(bs, total - done)
            try:
                os.lseek(fd, done, os.SEEK_SET)
                b = os.read(fd, n)
                if not b:
                    break
            except OSError:
                # Bloque ilegible: se relee por sectores de 512 y lo ilegible se rellena con ceros
                b = bytearray()
                for off in range(0, n, 512):
                    try:
                        os.lseek(fd, done + off, os.SEEK_SET)
                        s = os.read(fd, min(512, n - off))
                        if len(s) < min(512, n - off):
                            s = s + b"\0" * (min(512, n - off) - len(s))
                    except OSError:
                        s = b"\0" * min(512, n - off)
                        if report_bad:
                            out("BAD", done + off, len(s))
                    b += s
                b = bytes(b)
            for h in hs.values():
                h.update(b)
            if sink:
                sink(b)
            done += len(b)
            now = time.time()
            if now - last > 0.3:
                last = now
                out(prog_tag, done)
        out(prog_tag, done)
    finally:
        os.close(fd)
    return {a: h.hexdigest() for a, h in hs.items()}


class SplitWriter:
    def __init__(self, base, split):
        self.base, self.split = base, split
        self.idx, self.f, self.cur, self.files = 0, None, 0, []

    def _open(self):
        if self.f:
            self.f.close()
        self.idx += 1
        path = self.base if not self.split else f"{self.base}.{self.idx:03d}"
        self.f = open(path, "wb")
        self.cur = 0
        self.files.append(path)
        out("SEG", path)

    def write(self, b):
        if self.f is None:
            self._open()
        while b:
            if self.split and self.cur >= self.split:
                self._open()
            room = len(b) if not self.split else min(len(b), self.split - self.cur)
            self.f.write(b[:room])
            self.cur += room
            b = b[room:]

    def close(self):
        if self.f:
            self.f.flush()
            os.fsync(self.f.fileno())
            self.f.close()
        for p in self.files:
            chown_to_caller(p)


def hash_files(files, algos, bs):
    hs = {a: hashlib.new(a) for a in algos}
    done, last = 0, 0.0
    for p in files:
        with open(p, "rb") as f:
            while True:
                if CANCEL.is_set():
                    return None
                b = f.read(bs)
                if not b:
                    break
                for h in hs.values():
                    h.update(b)
                done += len(b)
                if time.time() - last > 0.3:
                    last = time.time()
                    out("VPROG", done)
    out("VPROG", done)
    return {a: h.hexdigest() for a, h in hs.items()}

SYSTEM_MOUNTS = ("/", "/boot", "/boot/efi", "/home", "/usr", "/var")


def _lsblk(dev, cols):
    import subprocess
    r = subprocess.run(["lsblk", "-lnpo", cols, dev], capture_output=True, text=True)
    return [ln.split(None, len(cols.split(",")) - 1) for ln in r.stdout.splitlines() if ln.strip()]


def check_wipe_target(dev):
    """Solo unidades USB o extraíbles, completas, sin partes del sistema montadas."""
    import stat as st_
    if not os.path.exists(dev) or not st_.S_ISBLK(os.stat(dev).st_mode):
        return "No es un dispositivo de bloques"
    name = os.path.basename(os.path.realpath(dev))
    if not os.path.exists(f"/sys/block/{name}"):
        return "Debe ser la unidad completa (no una partición)"
    rm = open(f"/sys/block/{name}/removable").read().strip() == "1"
    tran = ""
    for row in _lsblk(dev, "NAME,TRAN"):
        if len(row) > 1 and row[0] == dev:
            tran = row[1].strip()
    if not rm and tran != "usb":
        return "Solo se borran unidades USB o extraíbles"
    for row in _lsblk(dev, "NAME,MOUNTPOINT"):
        if len(row) > 1 and row[1].strip() in SYSTEM_MOUNTS:
            return "La unidad tiene montado el sistema"
    return ""


def wipe(dev, passes, fs, label, bs):
    import subprocess
    err = check_wipe_target(dev)
    if err:
        out("ERROR", err)
        return 2
    for row in _lsblk(dev, "NAME,MOUNTPOINT"):
        if len(row) > 1 and row[1].strip():
            subprocess.run(["umount", row[0]], capture_output=True)
    total = dev_size(dev)
    out("INFO", f"total={total}", f"bs={bs}")
    zeros = bytes(bs)
    # 0 pasadas = formato rápido (sin sobrescribir los datos)
    plan = {0: [], 1: ["ceros"], 2: ["aleatorio", "ceros"], 3: ["aleatorio", "aleatorio", "ceros"]}[passes]
    fd = os.open(dev, os.O_WRONLY)
    try:
        for i in range(passes):
            pat = plan[i]
            out("PASS", i + 1, passes, pat)
            os.lseek(fd, 0, os.SEEK_SET)
            done, last = 0, 0.0
            while done < total:
                if CANCEL.is_set():
                    out("CANCELLED")
                    return 1
                n = min(bs, total - done)
                b = os.urandom(n) if pat == "aleatorio" else (zeros if n == bs else bytes(n))
                w = os.write(fd, b)
                done += w
                if done % (64 * 1024 * 1024) < w:
                    # Se graba en la unidad cada 64 MB: el avance es el real y cancelar es inmediato
                    os.fdatasync(fd)
                    try:
                        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
                    except (AttributeError, OSError):
                        pass
                now = time.time()
                if now - last > 0.3:
                    last = now
                    out("PROG", done)
            os.fsync(fd)
            out("PROG", done)
    finally:
        os.close(fd)
    out("STEP", "particiones")
    ptype = "7" if fs == "exfat" else "c"
    r = subprocess.run(["sfdisk", "--wipe", "always", dev], input=f"label: dos\n,,{ptype}\n",
                       capture_output=True, text=True)
    if r.returncode != 0:
        out("ERROR", "sfdisk: " + (r.stderr or r.stdout).strip().replace("\n", " ")[:300])
        return 3
    subprocess.run(["blockdev", "--rereadpt", dev], capture_output=True)
    subprocess.run(["udevadm", "settle"], capture_output=True)
    part = dev + ("p1" if dev[-1].isdigit() else "1")
    for _i in range(50):
        if os.path.exists(part):
            break
        if _i in (10, 25):
            subprocess.run(["partx", "-u", dev], capture_output=True)
            subprocess.run(["udevadm", "settle"], capture_output=True)
        time.sleep(0.2)
    if not os.path.exists(part):
        out("ERROR", "No apareció la partición nueva " + part)
        return 3
    out("STEP", "formato")
    if fs == "exfat":
        cmd = ["mkfs.exfat", "-L", label[:11], part]
    else:
        cmd = ["mkfs.vfat", "-F", "32", "-n", label[:11].upper(), part]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        out("ERROR", cmd[0] + ": " + (r.stderr or r.stdout).strip().replace("\n", " ")[:300])
        return 3
    subprocess.run(["udevadm", "settle"], capture_output=True)
    out("PART", part)
    out("DONE")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["image", "clone", "wipe"])
    ap.add_argument("--src", default="")
    ap.add_argument("--dst", required=True)
    ap.add_argument("--split", type=int, default=0)
    ap.add_argument("--algos", default="md5,sha1,sha256")
    ap.add_argument("--bs", type=int, default=1024 * 1024)
    ap.add_argument("--verify", action="store_true", help="segunda lectura del origen")
    ap.add_argument("--passes", type=int, default=2)
    ap.add_argument("--fs", choices=["exfat", "vfat"], default="exfat")
    ap.add_argument("--label", default="EVIDENCIA")
    a = ap.parse_args()
    threading.Thread(target=watch_stdin, daemon=True).start()
    algos = [x for x in a.algos.split(",") if x]
    if a.mode == "wipe":
        try:
            return wipe(a.dst, max(0, min(3, a.passes)), a.fs, a.label, 4 * 1024 * 1024)
        except Exception as e:  # noqa
            out("ERROR", str(e))
            return 3
    try:
        total = dev_size(a.src)
        out("INFO", f"total={total}", f"bs={a.bs}")
        if a.mode == "image":
            w = SplitWriter(a.dst, a.split)
            res = read_stream(a.src, total, a.bs, algos, sink=w.write)
            w.close()
            if res is None:
                out("CANCELLED")
                return 1
            for k, v in res.items():
                out("HASH", k, v)
            vres = hash_files(w.files, algos, a.bs)
        else:
            if os.path.realpath(a.src) == os.path.realpath(a.dst):
                out("ERROR", "El origen y el destino son el mismo dispositivo")
                return 2
            if dev_size(a.dst) < total:
                out("ERROR", "El dispositivo de destino es más pequeño que el origen")
                return 2
            fo = os.open(a.dst, os.O_WRONLY)
            written = [0]

            def sink(b):
                os.write(fo, b)
                written[0] += len(b)
                if written[0] % (64 * 1024 * 1024) < len(b):
                    os.fdatasync(fo)          # avance real y cancelación inmediata
            try:
                res = read_stream(a.src, total, a.bs, algos, sink=sink)
                os.fsync(fo)
            finally:
                os.close(fo)
            if res is None:
                out("CANCELLED")
                return 1
            for k, v in res.items():
                out("HASH", k, v)
            vres = read_stream(a.dst, total, a.bs, algos, prog_tag="VPROG", report_bad=False)
        if vres is None:
            out("CANCELLED")
            return 1
        for k, v in vres.items():
            out("VHASH", k, v)
        if a.verify:
            r2 = read_stream(a.src, total, a.bs, algos, prog_tag="VPROG", report_bad=False)
            if r2 is None:
                out("CANCELLED")
                return 1
            for k, v in r2.items():
                out("SRC2", k, v)
        out("DONE")
        return 0
    except Exception as e:  # noqa
        out("ERROR", str(e))
        return 3


if __name__ == "__main__":
    sys.exit(main())
