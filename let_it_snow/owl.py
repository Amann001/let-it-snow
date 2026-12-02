"""
The owl in the tall pine (dusk and night).

It perches on a snowy branch of the tallest tree. Its glowing amber eyes follow
your cursor, its head turns a little towards you, it blinks and tilts its head
now and then. Hover over it and it fluffs up, flaps its wings, swivels its
head, and a few feathers and a puff of snow drift down.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF, QRadialGradient

BROWN = (124, 98, 80)
BROWN_DARK = (92, 72, 60)
BELLY = (216, 198, 172)
DISC = (212, 192, 162)
IRIS = (255, 186, 46)
HEAD_COL = QColor(128, 102, 84)


def _canvas(w, h, s, dpr):
    pm = QPixmap(max(1, int(math.ceil(w * s * dpr))), max(1, int(math.ceil(h * s * dpr))))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(s, s)
    p.setPen(Qt.PenStyle.NoPen)
    return pm, p


def _ell(p, col, cx, cy, rx, ry, rot=0.0):
    p.save()
    p.translate(cx, cy)
    p.rotate(rot)
    p.setBrush(QColor(*col))
    p.drawEllipse(QPointF(0, 0), rx, ry)
    p.restore()


def make_body(s, dpr):
    """Body, belly, talons. Canvas 40x56 design units, feet at (20, 54)."""
    pm, p = _canvas(40, 56, s, dpr)
    _ell(p, (20, 30, 60, 70), 20, 54.5, 11, 1.8)                  # shadow on the snow ledge
    p.setBrush(QColor(*BROWN_DARK))
    p.drawPolygon(QPolygonF([QPointF(16, 46), QPointF(24, 46), QPointF(22, 54), QPointF(18, 54)]))  # tail
    g = QLinearGradient(0, 22, 0, 52)
    g.setColorAt(0, QColor(*BROWN))
    g.setColorAt(1, QColor(*BROWN_DARK))
    p.setBrush(g)
    p.drawEllipse(QPointF(20, 39), 12, 15)
    _ell(p, BELLY, 20, 42, 7.5, 10.5)
    p.setPen(QPen(QColor(150, 120, 96), 0.9))
    for row, y in enumerate((36, 40, 44, 48)):                       # little chevron markings
        for x in ((17, 23) if row % 2 == 0 else (20,)):
            p.drawLine(QPointF(x - 1.6, y - 1), QPointF(x, y))
            p.drawLine(QPointF(x, y), QPointF(x + 1.6, y - 1))
    p.setPen(QPen(QColor(222, 160, 52), 1.3))
    for x in (17, 23):                                               # talons gripping the branch
        p.drawLine(QPointF(x, 52), QPointF(x - 1.5, 54.5))
        p.drawLine(QPointF(x, 52), QPointF(x + 0.3, 55))
        p.drawLine(QPointF(x, 52), QPointF(x + 1.8, 54.5))
    p.end()
    return pm


def make_wing(s, dpr):
    """One wing, canvas 12x26, pivot (shoulder) at (6, 2)."""
    pm, p = _canvas(12, 26, s, dpr)
    g = QLinearGradient(0, 0, 0, 26)
    g.setColorAt(0, QColor(*BROWN))
    g.setColorAt(1, QColor(*BROWN_DARK))
    p.setBrush(g)
    p.drawEllipse(QPointF(6, 13), 5, 11.5)
    p.setBrush(QColor(196, 176, 150, 150))
    for y in (10, 15, 20):
        p.drawEllipse(QPointF(6, y), 2.6, 1.0)
    p.end()
    return pm


def make_head(s, dpr):
    """Head with ear tufts, facial disc, eyes (without pupils) and beak.
    Canvas 32x30, head centre at (16, 18)."""
    pm, p = _canvas(32, 30, s, dpr)
    p.setBrush(QColor(*BROWN))
    p.drawPolygon(QPolygonF([QPointF(7, 12), QPointF(9, 2), QPointF(13, 10)]))     # ear tufts
    p.drawPolygon(QPolygonF([QPointF(25, 12), QPointF(23, 2), QPointF(19, 10)]))
    g = QRadialGradient(QPointF(14, 14), 13)
    g.setColorAt(0, QColor(146, 118, 96))
    g.setColorAt(1, QColor(*BROWN))
    p.setBrush(g)
    p.drawEllipse(QPointF(16, 18), 11.5, 10.5)
    _ell(p, DISC, 11.4, 18, 5.6, 5.6)                               # facial disc
    _ell(p, DISC, 20.6, 18, 5.6, 5.6)
    p.setPen(QPen(QColor(*BROWN_DARK), 1.1))                         # brows
    p.drawLine(QPointF(7.5, 13.2), QPointF(15.2, 15.5))
    p.drawLine(QPointF(24.5, 13.2), QPointF(16.8, 15.5))
    p.setPen(Qt.PenStyle.NoPen)
    for ex in (11.4, 20.6):                                          # amber eyes
        _ell(p, (40, 26, 16), ex, 17.6, 3.7, 3.7)
        rg = QRadialGradient(QPointF(ex, 17.6), 3.3)
        rg.setColorAt(0, QColor(255, 226, 120))
        rg.setColorAt(1, QColor(*IRIS))
        p.setBrush(rg)
        p.drawEllipse(QPointF(ex, 17.6), 3.3, 3.3)
    p.setBrush(QColor(70, 56, 44))                                   # beak
    p.drawPolygon(QPolygonF([QPointF(14.6, 20.4), QPointF(17.4, 20.4), QPointF(16, 24.2)]))
    p.end()
    return pm


def make_glow(r, dpr):
    pm = QPixmap(max(1, int(2 * r * dpr)), max(1, int(2 * r * dpr)))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    g = QRadialGradient(QPointF(r, r), r)
    g.setColorAt(0, QColor(255, 200, 80, 170))
    g.setColorAt(1, QColor(255, 170, 40, 0))
    p.setBrush(g)
    p.drawEllipse(QPointF(r, r), r, r)
    p.end()
    return pm, r


class Owl:
    def __init__(self, ov):
        self.ov = ov
        S = ov.scene
        self.s = s = S["sx"] * 1.05
        # perch on a snowy ledge of the tallest pine
        x, base, h = max(S["trees"], key=lambda tr: tr[2])
        top, usable = base - h, h * 0.93
        i = 2
        y_top = top + usable * (i / 6) * 0.88
        y_bot = top + usable * min(1.0, (i + 1.35) / 6)
        w = h * 0.46 * min(1.0, (i + 1.4) / 6)
        self.x = x - w * 0.24
        self.y = y_bot - (y_bot - y_top) * 0.2
        d = ov.dpr
        self.body = make_body(s, d)
        self.wing = make_wing(s, d)
        self.head = make_head(s, d)
        self.glow = make_glow(9 * s, d)
        self.glow_level = 1.0 if S["phase"] == "night" else 0.55
        self.alpha = 0.0
        self.head_angle = 0.0
        self.tilt = 0.0
        self.tilt_target = 0.0
        self.next_tilt = random.uniform(3, 7)
        self.next_blink = random.uniform(2, 5)
        self.blink = 0.0
        self.ruffle = -1.0           # <0 means idle; otherwise progress 0..1
        self.ready = 0.0
        self.feathers = []
        self.look = (0.0, 0.0)

    def update(self, dt, cx, cy):
        ov, t, s = self.ov, self.ov.t, self.s
        self.alpha = min(1.0, self.alpha + dt / 2.0)
        # eyes follow the cursor
        hx, hy = self.x, self.y - 36 * s
        dx, dy = cx - hx, cy - hy
        dist = math.hypot(dx, dy) or 1.0
        k = min(1.0, dist / 120)
        tx, ty = dx / dist * 1.25 * k, dy / dist * 1.1 * k
        self.look = (self.look[0] + (tx - self.look[0]) * min(1, dt * 10),
                     self.look[1] + (ty - self.look[1]) * min(1, dt * 10))
        # head turns a little towards you, plus an occasional curious tilt
        target = max(-1.0, min(1.0, dx / 500)) * 12
        self.next_tilt -= dt
        if self.next_tilt <= 0:
            self.tilt_target = random.choice((-14, -9, 0, 0, 9, 14))
            self.next_tilt = random.uniform(3, 8)
        self.tilt += (self.tilt_target - self.tilt) * min(1, dt * 3)
        self.head_angle += (target + self.tilt - self.head_angle) * min(1, dt * 4)
        # blinking
        self.next_blink -= dt
        if self.next_blink <= 0:
            self.blink = 0.16
            self.next_blink = random.uniform(2.5, 6)
        self.blink = max(0.0, self.blink - dt)
        # hover: fluff up, flap, swivel, drop feathers and snow
        if self.ruffle < 0 and t > self.ready and math.hypot(cx - self.x, cy - (self.y - 26 * s)) < 62:
            self.ruffle = 0.0
            self.ready = t + 3.0
            for _ in range(5):
                self.feathers.append([self.x + random.uniform(-10, 10) * s, self.y - random.uniform(15, 40) * s,
                                      random.uniform(-12, 12), random.uniform(8, 22), 0.0,
                                      random.uniform(2.2, 3.2), random.uniform(0, 6.28)])
            n = 18
            ov.add_crumbs(np.full(n, self.x) + np.random.uniform(-14, 14, n) * s, np.full(n, self.y),
                          np.random.uniform(-40, 40, n), np.random.uniform(-60, 0, n), np.random.uniform(1.0, 2.2, n))
        if self.ruffle >= 0:
            self.ruffle += dt / 1.3
            if self.ruffle >= 1:
                self.ruffle = -1.0
        for f in self.feathers:
            f[0] += (f[2] + 14 * math.sin(t * 3 + f[6])) * dt
            f[1] += f[3] * dt
            f[4] += dt
        self.feathers = [f for f in self.feathers if f[4] < f[5]]

    def draw(self, p, fade):
        s, t = self.s, self.ov.t
        a = fade * self.alpha
        if a <= 0.01:
            return
        q = self.ruffle
        fluff = math.sin(math.pi * q) if q >= 0 else 0.0
        flap = abs(math.sin(q * math.pi * 3)) * fluff if q >= 0 else 0.0
        swivel = 26 * math.sin(q * 4 * math.pi) * fluff if q >= 0 else 0.0
        breathe = 1 + 0.015 * math.sin(t * 2.2)
        p.save()
        p.setOpacity(a)
        p.translate(self.x, self.y)
        # wings (behind the body when folded, swing out when it flaps)
        for side in (-1, 1):
            p.save()
            p.translate(side * 9 * s, -27 * s)
            p.rotate(side * (8 + 70 * flap))
            p.drawPixmap(QPointF(-6 * s, -2 * s), self.wing)
            p.restore()
        p.save()
        p.scale(breathe * (1 + 0.12 * fluff), breathe * (1 - 0.03 * fluff))
        p.drawPixmap(QPointF(-20 * s, -54 * s), self.body)
        p.restore()
        # head
        p.translate(0, -36 * s - 2 * s * fluff)
        p.rotate(self.head_angle + swivel)
        p.drawPixmap(QPointF(-16 * s, -18 * s), self.head)
        gpm, gr = self.glow
        lx, ly = self.look
        for ex in (-4.6, 4.6):
            ey = -0.4
            p.setOpacity(a * 0.55 * self.glow_level)                 # eyes glow in the dark
            p.drawPixmap(QPointF((ex) * s - gr, ey * s - gr), gpm)
            p.setOpacity(a)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(18, 12, 8))
            p.drawEllipse(QPointF((ex + lx) * s, (ey + ly) * s), 1.85 * s, 1.95 * s)
            p.setBrush(QColor(255, 255, 255, 220))
            p.drawEllipse(QPointF((ex + lx - 0.6) * s, (ey + ly - 0.7) * s), 0.55 * s, 0.55 * s)
            if self.blink > 0:                                       # eyelids
                k = math.sin(math.pi * self.blink / 0.16)
                p.setBrush(HEAD_COL)
                p.drawEllipse(QPointF(ex * s, (ey - 3.8 + 3.8 * k) * s), 3.9 * s, 3.8 * k * s + 0.01)
        p.restore()
        # drifting feathers
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, _, _, age, life, ph in self.feathers:
            p.save()
            p.setOpacity(fade * min(1.0, (life - age) / 0.8))
            p.translate(x, y)
            p.rotate(math.degrees(math.sin(t * 4 + ph)) * 0.6)
            p.setBrush(QColor(*BROWN))
            p.drawEllipse(QPointF(0, 0), 1.2 * s, 3.2 * s)
            p.restore()
        p.setOpacity(fade)
