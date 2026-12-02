"""
Gift boxes and tree lights you hang yourself.

Two gift boxes sit in the snow in front of the cabin: a red one with
multicolour lights and a green one with warm-white fairy lights. Hover over a
box and its lid pops open with a glow.

  Click a gift box            pick up the end of a light string
  Click, click, click ...     hang it point by point (zig-zag across a tree to
                              wrap it); the wire sags naturally and bulbs
                              appear along it, with a live preview
  Click the box again / Esc   finish the string
  Click a hook point          pick it up to move it; click again to drop it
  ... then click a gift box   instead of dropping it: removes that point

Everything is saved. "Remove tree lights" in the tray menu clears them all.
"""
from __future__ import annotations

import math
import random

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient

KINDS = ("multi", "warm")
BOXES = [  # design units (1920x1080): where the boxes sit, and their colours
    {"kind": "multi", "x": 1292, "main": (198, 36, 48), "side": (150, 24, 34), "top": (226, 70, 80),
     "ribbon": (246, 200, 70)},
    {"kind": "warm", "x": 1340, "main": (36, 132, 74), "side": (24, 96, 52), "top": (64, 160, 100),
     "ribbon": (214, 40, 52)},
]
MULTI = [(255, 70, 70), (70, 230, 120), (255, 205, 70), (90, 160, 255), (255, 120, 220)]
WARM = (255, 224, 160)
MAX_STRANDS = 14
MAX_POINTS = 40
VK_ESCAPE = 0x1B


def _soft(r, col, dpr):
    pm = QPixmap(max(1, int(2 * r * dpr)), max(1, int(2 * r * dpr)))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    g = QRadialGradient(QPointF(r, r), r)
    g.setColorAt(0.0, QColor(255, 255, 255, 255))
    g.setColorAt(0.22, QColor(*col, 255))
    g.setColorAt(0.5, QColor(*col, 110))
    g.setColorAt(1.0, QColor(*col, 0))
    p.setBrush(g)
    p.drawEllipse(QPointF(r, r), r, r)
    p.end()
    return pm, r


class Decor:
    def __init__(self, ov, key_down):
        self.ov = ov
        self.key_down = key_down
        S = ov.scene
        self.s = s = S["sx"]
        d = ov.dpr
        self.bulb_pm = {"multi": [_soft(8.5 * s / 0.8, c, d) for c in MULTI], "warm": [_soft(6.5 * s / 0.8, WARM, d)]}
        self.spacing = {"multi": 11 * s / 0.8, "warm": 12 * s / 0.8}
        self.box_glow = _soft(46 * s, (255, 220, 150), d)
        self.boxes = []
        for b in BOXES:
            x = b["x"] * s
            y = ov.ground_at("front_y", x) + 34 * S["sy"]
            self.boxes.append({**b, "px": x, "py": y, "open": 0.0})
        self.strands = []            # {"kind", "pts": [(x, y)...], "path", "bulbs"}
        self.carry = None            # a strand being hung: {"kind", "pts", "box"}
        self.moving = None           # (strand, index) of a hook point being moved
        self.hover_pt = None
        self.esc_was = False
        self.load()

    # ---------------- persistence ----------------
    def load(self):
        W, H = max(1, self.ov.W), max(1, self.ov.H)
        for st in (self.ov.app.settings.get("lights") or [])[-MAX_STRANDS:]:
            pts = [(float(x) * W, float(y) * H) for x, y in st.get("pts", [])]
            if len(pts) >= 2 and st.get("kind") in KINDS:
                self.strands.append(self._strand(st["kind"], pts))

    def save(self):
        W, H = max(1, self.ov.W), max(1, self.ov.H)
        self.ov.app.settings["lights"] = [
            {"kind": st["kind"], "pts": [[round(x / W, 4), round(y / H, 4)] for x, y in st["pts"]]}
            for st in self.strands]
        self.ov.app.save()

    def clear(self):
        for st in self.strands:
            for x, y in st["bulbs"][::3]:
                self.ov.burst(x, y, 2, speed=60, up=20)
        self.strands, self.carry, self.moving = [], None, None
        self.save()

    # ---------------- geometry ----------------
    def _strand(self, kind, pts):
        st = {"kind": kind, "pts": list(pts)}
        self._rebuild(st)
        return st

    @staticmethod
    def _sag_ctrl(a, b):
        dist = math.hypot(b[0] - a[0], b[1] - a[1])
        return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + max(4.0, dist * 0.16))

    def _curve(self, pts, spacing):
        """Wire path and evenly spaced bulb positions along sagging segments."""
        path = QPainterPath(QPointF(*pts[0]))
        bulbs = []
        carry = spacing * 0.5
        for a, b in zip(pts, pts[1:]):
            c = self._sag_ctrl(a, b)
            path.quadTo(QPointF(*c), QPointF(*b))
            prev = a
            n = 24
            for i in range(1, n + 1):
                t = i / n
                x = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * c[0] + t * t * b[0]
                y = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * c[1] + t * t * b[1]
                seg = math.hypot(x - prev[0], y - prev[1])
                while seg > 0 and carry <= seg:
                    f = carry / seg
                    bulbs.append((prev[0] + (x - prev[0]) * f, prev[1] + (y - prev[1]) * f))
                    prev = bulbs[-1]
                    seg = math.hypot(x - prev[0], y - prev[1])
                    carry = spacing
                carry -= seg
                prev = (x, y)
        return path, bulbs

    def _rebuild(self, st):
        st["path"], st["bulbs"] = self._curve(st["pts"], self.spacing[st["kind"]])

    def _box_at(self, x, y):
        s = self.s
        for b in self.boxes:
            if QRectF(b["px"] - 22 * s, b["py"] - 44 * s, 48 * s, 48 * s).contains(QPointF(x, y)):
                return b
        return None

    def _point_at(self, x, y):
        for st in reversed(self.strands):
            for i, (px, py) in enumerate(st["pts"]):
                if math.hypot(px - x, py - y) < 10:
                    return st, i
        return None

    # ---------------- input ----------------
    def busy(self):
        return self.carry is not None or self.moving is not None

    def click(self, x, y):
        """A plain click on the desktop. Returns True if the lights used it."""
        box = self._box_at(x, y)
        if self.moving is not None:
            st, i = self.moving
            self.moving = None
            if box is not None:                      # back in the box: remove that point
                del st["pts"][i]
                if len(st["pts"]) < 2:
                    self.strands.remove(st)
                else:
                    self._rebuild(st)
            self.save()
            return True
        if self.carry is not None:
            if box is not None:                      # finish the string
                self._finish()
                return True
            if len(self.carry["pts"]) < MAX_POINTS:
                self.carry["pts"].append((x, y))
            return True
        if box is not None:                          # take a new string out of the box
            self.carry = {"kind": box["kind"], "pts": [], "box": box}
            self.ov.burst(box["px"], box["py"] - 30 * self.s, 10, speed=80, up=60)
            return True
        hit = self._point_at(x, y)
        if hit is not None:                          # pick up a hook point to move it
            self.moving = hit
            return True
        return False

    def _finish(self):
        c = self.carry
        self.carry = None
        if c and len(c["pts"]) >= 2:
            self.strands.append(self._strand(c["kind"], c["pts"]))
            if len(self.strands) > MAX_STRANDS:
                self.strands.pop(0)
            self.save()

    def update(self, dt, cx, cy):
        esc = self.key_down(VK_ESCAPE)
        if esc and not self.esc_was:
            if self.moving is not None:
                self.moving = None
                self.save()
            elif self.carry is not None:
                self._finish()
        self.esc_was = esc
        if self.moving is not None:
            st, i = self.moving
            if st in self.strands and i < len(st["pts"]):
                st["pts"][i] = (cx, cy)
                self._rebuild(st)
            else:
                self.moving = None
        hb = self._box_at(cx, cy)
        for b in self.boxes:
            target = 1.0 if (b is hb or (self.carry is not None and self.carry["box"] is b)) else 0.0
            b["open"] += (target - b["open"]) * min(1.0, dt * 8)
        self.hover_pt = None if self.busy() else self._point_at(cx, cy)

    # ---------------- drawing ----------------
    def brightness(self):
        return {"night": 1.0, "dusk": 0.9, "dawn": 0.7, "day": 0.45}.get(self.ov.app.phase, 1.0)

    def _draw_bulbs(self, p, fade, kind, bulbs, alpha=1.0):
        t = self.ov.t
        light = self.brightness()
        sprites = self.bulb_pm[kind]
        for i, (x, y) in enumerate(bulbs):
            if kind == "multi":
                pm, r = sprites[i % len(sprites)]
                b = 0.5 + 0.5 * (0.5 + 0.5 * math.sin(t * 2.4 - i * 0.9))         # gentle chase
            else:
                pm, r = sprites[0]
                b = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(t * (1.3 + (i * 37 % 7) * 0.15) + i * 2.3))  # shimmer
            p.setOpacity(fade * alpha * b * light)
            p.drawPixmap(QPointF(x - r, y - r), pm)

    def draw(self, p, fade):
        s = self.s
        wire = QPen(QColor(28, 46, 34, 210), max(1.0, 1.2 * s / 0.8))
        wire.setCapStyle(Qt.PenCapStyle.RoundCap)
        for st in self.strands:
            p.setOpacity(fade)
            p.setPen(wire)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(st["path"])
            self._draw_bulbs(p, fade, st["kind"], st["bulbs"])
        # the string you're hanging, with a live preview up to the cursor
        if self.carry is not None:
            cx, cy = self.ov.cursor
            pts = self.carry["pts"] + [(cx, cy)]
            if len(pts) >= 2:
                path, bulbs = self._curve(pts, self.spacing[self.carry["kind"]])
                p.setOpacity(fade * 0.8)
                p.setPen(wire)
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPath(path)
                self._draw_bulbs(p, fade, self.carry["kind"], bulbs, 0.85)
            pm, r = self.bulb_pm[self.carry["kind"]][0]
            p.setOpacity(fade)
            p.drawPixmap(QPointF(cx - r, cy - r), pm)            # the end you're holding
        # hook points you can grab
        if self.hover_pt is not None or self.moving is not None:
            st, i = self.moving if self.moving is not None else self.hover_pt
            if st in self.strands and i < len(st["pts"]):
                x, y = st["pts"][i]
                p.setOpacity(fade)
                p.setPen(QPen(QColor(255, 255, 255, 220), 1.4))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(QPointF(x, y), 6, 6)
        p.setOpacity(fade)
        for b in self.boxes:
            self._draw_box(p, fade, b)
        p.setOpacity(fade)

    def _draw_box(self, p, fade, b):
        s, t = self.s, self.ov.t
        op = b["open"]
        # warm light spilling out when the lid is up (behind the box)
        if op > 0.02:
            gpm, gr = self.box_glow
            p.setOpacity(fade * op * 0.85)
            p.drawPixmap(QPointF(b["px"] - gr, b["py"] - 28 * s - gr), gpm)
        p.save()
        p.translate(b["px"], b["py"])
        p.scale(s, s)                                         # draw in design units
        p.setPen(Qt.PenStyle.NoPen)
        p.setOpacity(fade)
        p.setBrush(QColor(20, 30, 70, 70))
        p.drawEllipse(QPointF(3, 1), 22, 3.5)
        main, side, top, rib = (QColor(*b[k_]) for k_ in ("main", "side", "top", "ribbon"))
        # box body: front face and a side face for depth
        p.setBrush(side)
        p.drawPolygon(QPolygonF([QPointF(16, -26), QPointF(22, -30), QPointF(22, -4), QPointF(16, 0)]))
        p.setBrush(main)
        p.drawRect(QRectF(-16, -26, 32, 26))
        p.setBrush(rib)
        p.drawRect(QRectF(-3, -26, 6, 26))
        p.drawPolygon(QPolygonF([QPointF(18, -28.5), QPointF(20, -29.8), QPointF(20, -5.3), QPointF(18, -2.7)]))
        p.setBrush(QColor(255, 255, 255, 40))
        p.drawRect(QRectF(-16, -26, 32, 3))
        # the lid: lifts and tilts open when you hover
        p.save()
        p.translate(-18, -26)
        p.translate(0, -9 * op)
        p.rotate(-16 * op)
        p.setBrush(side)
        p.drawPolygon(QPolygonF([QPointF(35, 0), QPointF(41, -4), QPointF(41, -9), QPointF(35, -6)]))
        p.setBrush(top)
        p.drawRect(QRectF(0, -6, 36, 6))
        p.drawPolygon(QPolygonF([QPointF(0, -6), QPointF(36, -6), QPointF(41, -9), QPointF(5, -9)]))
        p.setBrush(rib)
        p.drawRect(QRectF(15, -6, 6, 6))
        p.drawPolygon(QPolygonF([QPointF(15, -6), QPointF(21, -6), QPointF(24, -9), QPointF(18, -9)]))
        p.setBrush(QColor(248, 251, 255))                     # a little snow on the lid
        path = QPainterPath(QPointF(2, -8.5))
        path.quadTo(QPointF(10, -13), QPointF(17, -9.5))
        path.quadTo(QPointF(28, -12.5), QPointF(39, -8.8))
        path.lineTo(36, -6.5)
        path.lineTo(3, -6.5)
        path.closeSubpath()
        p.drawPath(path)
        # bow
        p.setBrush(rib)
        bob = math.sin(t * 2) * 0.5
        p.drawEllipse(QPointF(14.5, -12.5 + bob), 5, 3.2)
        p.drawEllipse(QPointF(24.5, -12.5 + bob), 5, 3.2)
        p.setBrush(QColor(rib).darker(120))
        p.drawEllipse(QPointF(19.5, -11 + bob), 2.2, 2.2)
        p.restore()
        p.restore()
