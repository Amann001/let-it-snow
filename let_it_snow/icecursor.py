"""
The ice-crystal cursor for Let It Snow.

A frosted icy arrow (same shape and tip as the normal arrow, so clicking feels
the same) with crystal facets and a tiny snowflake charm. It's drawn with Qt,
saved as a real Windows .cur file in several sizes, and swapped in only while
the snow is showing. As soon as you leave the desktop, Windows' own cursors
are reloaded, so apps never see it.
"""
from __future__ import annotations

import ctypes
import math
import os
import struct
from ctypes import wintypes

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QImage, QLinearGradient, QPainter, QPen, QPolygonF, QRadialGradient

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.LoadCursorFromFileW.argtypes = [wintypes.LPCWSTR]
_user32.LoadCursorFromFileW.restype = wintypes.HANDLE
_user32.SetSystemCursor.argtypes = [wintypes.HANDLE, wintypes.DWORD]
_user32.SetSystemCursor.restype = wintypes.BOOL
_user32.SystemParametersInfoW.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]

OCR_NORMAL = 32512
SPI_SETCURSORS = 0x57
SIZES = (32, 40, 48, 64)          # Windows picks the one matching your scaling

# classic arrow outline in a 32x32 design grid (tip at 2,2)
ARROW = [(2, 2), (2, 24.5), (7.6, 19.4), (11.6, 28.4), (15.6, 26.6), (11.7, 17.9), (19.2, 17.9)]
NAVY = QColor(16, 40, 86)


def _poly(pts):
    return QPolygonF([QPointF(x, y) for x, y in pts])


def draw(size: int) -> QImage:
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size / 32, size / 32)
    arrow = _poly(ARROW)

    # a faint frosty halo so it reads on dark wallpapers too
    halo = QPen(QColor(175, 225, 255, 85), 3.4)
    halo.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(halo)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPolygon(arrow)

    # icy body: bright at the tip, deepening to glacier blue
    g = QLinearGradient(2, 2, 15, 27)
    g.setColorAt(0.0, QColor(252, 254, 255, 250))
    g.setColorAt(0.45, QColor(198, 234, 255, 245))
    g.setColorAt(1.0, QColor(104, 176, 238, 245))
    outline = QPen(NAVY, 1.15)
    outline.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(outline)
    p.setBrush(g)
    p.drawPolygon(arrow)

    # crystal facets
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 160))
    p.drawPolygon(_poly([(3.3, 5.0), (3.3, 16.8), (9.6, 12.6)]))
    p.setBrush(QColor(70, 140, 215, 80))
    p.drawPolygon(_poly([(8.7, 19.7), (12.0, 27.0), (14.4, 25.9), (11.0, 18.7)]))
    p.setBrush(QColor(140, 205, 250, 90))
    p.drawPolygon(_poly([(3.3, 18.5), (3.3, 22.6), (7.2, 18.9), (10.6, 17.9)]))
    p.setPen(QPen(QColor(255, 255, 255, 190), 0.6))
    p.drawLine(QPointF(3.4, 16.9), QPointF(11.3, 17.7))
    p.drawLine(QPointF(3.4, 4.6), QPointF(3.4, 13))

    # a tiny glint near the tip
    p.setPen(Qt.PenStyle.NoPen)
    rg = QRadialGradient(QPointF(6.2, 8.2), 2.6)
    rg.setColorAt(0, QColor(255, 255, 255, 255))
    rg.setColorAt(1, QColor(255, 255, 255, 0))
    p.setBrush(rg)
    p.drawEllipse(QPointF(6.2, 8.2), 2.6, 2.6)

    # snowflake charm at the tail
    cx, cy, r = 24.6, 24.6, 4.7
    for pen in (QPen(QColor(16, 40, 86, 210), 2.3), QPen(QColor(255, 255, 255), 1.05)):
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        for k in range(6):
            a = math.radians(k * 60 + 90)
            dx, dy = math.cos(a), math.sin(a)
            p.drawLine(QPointF(cx, cy), QPointF(cx + dx * r, cy + dy * r))
            bx, by = cx + dx * r * 0.55, cy + dy * r * 0.55
            for sgn in (-1, 1):
                b = a + sgn * math.radians(50)
                p.drawLine(QPointF(bx, by), QPointF(bx + math.cos(b) * 1.7, by + math.sin(b) * 1.7))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(180, 225, 255))
    p.drawEllipse(QPointF(cx, cy), 1.1, 1.1)
    p.end()
    return img.convertToFormat(QImage.Format.Format_ARGB32)


def _dib(img: QImage) -> bytes:
    """32-bit BGRA DIB entry for a .cur file (rows bottom-up + empty AND mask)."""
    w, h = img.width(), img.height()
    bpl = img.bytesPerLine()
    ptr = img.constBits()
    ptr.setsize(img.sizeInBytes())
    raw = bytes(ptr)
    rows = [raw[y * bpl: y * bpl + w * 4] for y in range(h)]
    pixels = b"".join(reversed(rows))
    mask = b"\x00" * (((w + 31) // 32) * 4 * h)
    header = struct.pack("<IiiHHIIiiII", 40, w, 2 * h, 1, 32, 0, len(pixels) + len(mask), 0, 0, 0, 0)
    return header + pixels + mask


def write_cur(path: str):
    entries, blobs = [], []
    offset = 6 + 16 * len(SIZES)
    for size in SIZES:
        blob = _dib(draw(size))
        hot = round(2 * size / 32)
        entries.append(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, hot, hot, len(blob), offset))
        blobs.append(blob)
        offset += len(blob)
    with open(path, "wb") as f:
        f.write(struct.pack("<HHH", 0, 2, len(SIZES)))
        f.write(b"".join(entries))
        f.write(b"".join(blobs))


def apply(path: str) -> bool:
    """Swap the normal arrow for the ice cursor (system-wide, until restore())."""
    h = _user32.LoadCursorFromFileW(path)
    if not h:
        return False
    return bool(_user32.SetSystemCursor(h, OCR_NORMAL))


def restore():
    """Reload the user's own cursor scheme."""
    _user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 0)
