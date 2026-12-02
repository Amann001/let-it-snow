"""
Build LetItSnow.exe: one file, no console, no Python needed on the target PC.

    python tools/build_exe.py      ->  release/LetItSnow.exe
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP = os.path.join(ROOT, "let_it_snow")
ASSETS = os.path.join(ROOT, "assets")
RELEASE = os.path.join(ROOT, "release")
sys.path.insert(0, APP)


def make_icon(path):
    """Multi-size .ico (PNG-compressed entries) from the app's own snowflake icon."""
    from PyQt6.QtCore import QBuffer, QByteArray, QIODevice
    from PyQt6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])  # noqa: F841
    import snow
    sizes = (16, 24, 32, 48, 64, 128, 256)
    blobs = []
    for s in sizes:
        ba = QByteArray()
        buf = QBuffer(ba)
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        snow.tray_icon_pixmap(s).save(buf, "PNG")
        buf.close()
        blobs.append(bytes(ba))
    offset = 6 + 16 * len(sizes)
    entries = b""
    for s, b in zip(sizes, blobs):
        entries += struct.pack("<BBBBHHII", s % 256, s % 256, 0, 0, 1, 32, len(b), offset)
        offset += len(b)
    with open(path, "wb") as f:
        f.write(struct.pack("<HHH", 0, 1, len(sizes)) + entries + b"".join(blobs))


def main():
    os.makedirs(ASSETS, exist_ok=True)
    ico = os.path.join(ASSETS, "letitsnow.ico")
    make_icon(ico)
    excludes = ["tkinter", "unittest", "pydoc", "PyQt6.QtNetwork", "PyQt6.QtQml", "PyQt6.QtQuick",
                "PyQt6.QtWebEngineCore", "PyQt6.QtMultimedia", "PyQt6.QtPdf", "PyQt6.QtSvg",
                "PyQt6.QtSql", "PyQt6.QtTest", "PyQt6.QtOpenGL", "PyQt6.QtDBus", "PyQt6.QtBluetooth",
                "PyQt6.QtPositioning", "PyQt6.QtSensors", "PyQt6.QtSerialPort", "PyQt6.Qt3DCore",
                "imageio_ffmpeg", "PyInstaller"]
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed",
           "--name", "LetItSnow", "--icon", ico, "--paths", APP,
           "--distpath", os.path.join(ROOT, "build", "dist"), "--workpath", os.path.join(ROOT, "build", "work"),
           "--specpath", os.path.join(ROOT, "build")]
    for m in excludes:
        cmd += ["--exclude-module", m]
    cmd.append(os.path.join(APP, "snow.py"))
    subprocess.run(cmd, check=True)
    os.makedirs(RELEASE, exist_ok=True)
    out = os.path.join(RELEASE, "LetItSnow.exe")
    shutil.copy2(os.path.join(ROOT, "build", "dist", "LetItSnow.exe"), out)
    print(f"built {out}  ({os.path.getsize(out) / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
