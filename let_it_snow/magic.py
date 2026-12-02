"""
The "magic" layer of Let It Snow:

  trail     tiny ice sparkles flicker and fade behind the (ice crystal) cursor
  aurora    realistic northern lights spread across the sky (see aurora.py)
  wishes    click a shooting star to catch it: it bursts into gold and pastel
            glitter that floats down (your wish count lives in the tray tooltip)
  parallax  moving the mouse shifts the snow and sky layers by depth, so near
            flakes move most and the aurora barely moves

Everything is pre-rendered once and drawn as cheap image blits each frame.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QPainter, QPixmap, QRadialGradient

from aurora import Aurora

AURORA_BY_PHASE = {"night": 1.0, "dusk": 0.3, "dawn": 0.0, "day": 0.0}
GLITTER_COLORS = ((255, 214, 120), (255, 255, 255), (255, 172, 222), (160, 228, 255))


def soft(radius, inner, outer, dpr):
    size = radius * 2
    pm = QPixmap(max(1, int(math.ceil(size * dpr))), max(1, int(math.ceil(size * dpr))))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    g = QRadialGradient(QPointF(radius, radius), radius)
    g.setColorAt(0, QColor(*inner))
    g.setColorAt(1, QColor(*outer))
    p.setBrush(g)
    p.drawEllipse(QPointF(radius, radius), radius, radius)
    p.end()
    return pm, radius


class Magic:
    def __init__(self, ov):
        self.ov = ov
        d = ov.dpr
        self.ice_dot = soft(3.2, (236, 250, 255, 255), (150, 215, 255, 0), d)
        self.trail = []            # [x, y, vx, vy, age, life, kind, size]
        self.last_cursor = None
        self.glitter_pm = [soft(4.5, (*c, 255), (*c, 0), d) for c in GLITTER_COLORS]
        self.flash_pm = soft(160, (255, 240, 200, 150), (255, 210, 160, 0), d)
        self.aurora = Aurora(ov)
        self.par = [0.0, 0.0]
        self.glitter = {k: np.zeros(0, np.float32) for k in ("x", "y", "vx", "vy", "age", "life", "c", "ph")}
        self.flashes = []

    # ---------------- strengths ----------------
    def phase(self):
        return self.ov.app.phase

    def aurora_strength(self):
        if self.ov.scene is None or not self.ov.app.settings.get("aurora", True):
            return 0.0
        return AURORA_BY_PHASE.get(self.phase(), 0.0)

    def parallax_on(self):
        return self.ov.app.settings.get("parallax", True)

    # ---------------- update ----------------
    def update(self, dt, cx, cy):
        ov = self.ov
        if self.aurora_strength() > 0:
            self.aurora.update(dt)
        if self.parallax_on():
            tx = max(-1.0, min(1.0, (cx / max(1, ov.W) - 0.5) * 2))
            ty = max(-1.0, min(1.0, (cy / max(1, ov.H) - 0.5) * 2))
        else:
            tx = ty = 0.0
        k = min(1.0, dt * 3.0)
        self.par[0] += (tx - self.par[0]) * k
        self.par[1] += (ty - self.par[1]) * k

        # ice sparkles shed by the moving cursor
        if self.ov.app.settings.get("trail", True) and self.last_cursor is not None:
            moved = math.hypot(cx - self.last_cursor[0], cy - self.last_cursor[1])
            if moved > 2.0 and len(self.trail) < 140:
                for _ in range(min(3, int(moved / 9) + 1)):
                    f = random.random()
                    self.trail.append([cx + (self.last_cursor[0] - cx) * f + random.uniform(-3, 3),
                                       cy + (self.last_cursor[1] - cy) * f + random.uniform(-3, 3),
                                       random.uniform(-14, 14), random.uniform(-12, 18), 0.0,
                                       random.uniform(0.45, 0.9), 0 if random.random() < 0.3 else 1,
                                       random.uniform(0.6, 1.0)])
        self.last_cursor = (cx, cy)
        for s in self.trail:
            s[3] += 30 * dt
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] += dt
        self.trail = [s for s in self.trail if s[4] < s[5]]

        G = self.glitter
        if len(G["x"]):
            damp = math.exp(-1.5 * dt)
            G["vx"] *= damp
            G["vy"] = G["vy"] * damp + 28 * dt
            G["x"] += (G["vx"] + 12 * np.sin(ov.t * 1.7 + G["ph"])) * dt
            G["y"] += G["vy"] * dt
            G["age"] += dt
            keep = G["age"] < G["life"]
            if not keep.all():
                self.glitter = {k: v[keep] for k, v in G.items()}
        self.flashes = [f for f in self.flashes if ov.t - f[2] < 0.9]

    def flake_offsets(self, z):
        """Parallax: near flakes shift most, far ones least."""
        px, py = self.par
        return -px * (5 + 23 * z), -py * (2 + 6 * z)

    def depth_offset(self, depth):
        return -self.par[0] * depth, -self.par[1] * depth * 0.4

    # ---------------- wishes ----------------
    def catch_star(self, x, y):
        n = 170
        a = np.random.uniform(0, 2 * math.pi, n)
        sp = np.random.uniform(0.15, 1.0, n) ** 0.7 * 230
        G = self.glitter
        new = {
            "x": np.full(n, x), "y": np.full(n, y),
            "vx": np.cos(a) * sp, "vy": np.sin(a) * sp * 0.8 - 40,
            "age": np.zeros(n), "life": np.random.uniform(4.5, 8.0, n),
            "c": np.random.randint(0, len(GLITTER_COLORS), n), "ph": np.random.uniform(0, 6.28, n),
        }
        for k in G:
            G[k] = np.concatenate((G[k], new[k].astype(np.float32)))[-900:]
        self.flashes.append((x, y, self.ov.t))

    # ---------------- drawing ----------------
    def draw_aurora(self, p, fade):
        strength = self.aurora_strength()
        if strength <= 0:
            return
        self.aurora.draw(p, fade, strength, self.depth_offset(10))
        # (the aurora's soft glow on the snow is painted into the night wallpaper itself)

    def draw_trail(self, p, fade):
        if not self.trail:
            return
        tw, to = self.ov.twinkle
        dpm, dr = self.ice_dot
        for x, y, _, _, age, life, kind, size in self.trail:
            q = age / life
            p.setOpacity(fade * (1 - q) * 0.95)
            if kind == 0:                       # a little four-point glint
                s = (0.5 - 0.3 * q) * size
                p.save()
                p.translate(x, y)
                p.scale(s, s)
                p.drawPixmap(QPointF(-to, -to), tw)
                p.restore()
            else:                               # a fleck of ice dust
                s = (1.0 - 0.5 * q) * size
                p.save()
                p.translate(x, y)
                p.scale(s, s)
                p.drawPixmap(QPointF(-dr, -dr), dpm)
                p.restore()
        p.setOpacity(fade)

    def draw_glitter(self, p, fade):
        t = self.ov.t
        for x, y, born in self.flashes:
            q = (t - born) / 0.9
            pm, r = self.flash_pm
            p.setOpacity(fade * (1 - q) * 0.9)
            p.save()
            p.translate(x, y)
            p.scale(0.6 + 0.8 * q, 0.6 + 0.8 * q)
            p.drawPixmap(QPointF(-r, -r), pm)
            p.restore()
        G = self.glitter
        if not len(G["x"]):
            p.setOpacity(fade)
            return
        ox, oy = self.depth_offset(6)
        tw = self.ov.twinkle
        for i, (x, y, age, life, c, ph) in enumerate(zip(G["x"].tolist(), G["y"].tolist(), G["age"].tolist(),
                                                          G["life"].tolist(), G["c"].tolist(), G["ph"].tolist())):
            a = min(1.0, (life - age) / 1.5, age * 8) * (0.55 + 0.45 * math.sin(t * 9 + ph))
            if a <= 0.03:
                continue
            p.setOpacity(fade * a)
            if i % 7 == 0:
                pm, r = tw
                p.save()
                p.translate(x + ox, y + oy)
                p.scale(0.7, 0.7)
                p.drawPixmap(QPointF(-r, -r), pm)
                p.restore()
            else:
                pm, r = self.glitter_pm[int(c)]
                p.drawPixmap(QPointF(x + ox - r, y + oy - r), pm)
        p.setOpacity(fade)
