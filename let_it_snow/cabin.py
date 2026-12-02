"""
Life inside the cabin (dusk and night).

  * someone walks past the windows every half-minute or so, sometimes
    pausing at a window
  * a candle on the left windowsill gets lit (with a little match flare)
    shortly after the snow appears, and flickers through the evening
  * bedtime follows your real clock: at 11:30 pm the right window goes dark,
    at 11:45 the left one, and at midnight the candle and the roof lights go
    out and the chimney smoke slows to a trickle; the cabin sleeps until dawn
  * hover over the sleeping cabin and someone wakes up and switches a light
    on for a few seconds
"""
from __future__ import annotations

import math
import random

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPixmap, QRadialGradient

SILHOUETTE = (64, 32, 18)
FRAME = QColor(60, 36, 26)


def _glow(r, inner, dpr):
    pm = QPixmap(max(1, int(2 * r * dpr)), max(1, int(2 * r * dpr)))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    g = QRadialGradient(QPointF(r, r), r)
    g.setColorAt(0, QColor(*inner))
    g.setColorAt(1, QColor(*inner[:3], 0))
    p.setBrush(g)
    p.drawEllipse(QPointF(r, r), r, r)
    p.end()
    return pm, r


class CabinLife:
    def __init__(self, ov):
        self.ov = ov
        S = ov.scene
        self.s = S["sx"]
        self.wins = S["windows"]                # [left, right] window glass rects
        self.level = [1.0, 1.0]                 # how lit each window is (1 = lit)
        self.eaves = 1.0
        self.candle = 0.0
        self.flare = 0.0
        self.candle_at = ov.t + random.uniform(3, 6)
        self.walker = None
        self.next_walk = random.uniform(4, 10)
        self.wake_until = -1.0
        self.smoke_factor = 1.0
        d = ov.dpr
        self.flame_glow = _glow(16 * self.s, (255, 196, 96, 190), d)
        self.match_glow = _glow(26 * self.s, (255, 230, 170, 220), d)

    # ---------------- bedtime ----------------
    def stage(self):
        """0 awake, 1 right light off (11:30), 2 both off (11:45), 3 asleep (midnight to dawn)."""
        app = self.ov.app
        if app.phase != "night":
            return 0
        now = app.now()
        m = now.hour * 60 + now.minute
        if m >= 23 * 60 + 45:
            return 2
        if m >= 23 * 60 + 30:
            return 1
        if m < 12 * 60:
            return 3
        return 0

    def active(self):
        return self.ov.app.phase in ("night", "dusk")

    def update(self, dt, cx, cy, boost):
        ov, t = self.ov, self.ov.t
        st = self.stage() if self.active() else 0
        # hovering the sleeping cabin wakes someone up for a moment
        if st >= 1 and boost > 0.8 and t > self.wake_until + 4:
            self.wake_until = t + 8
        woke = t < self.wake_until
        targets = [0.0 if (st >= 2 and not woke) else 1.0, 0.0 if st >= 1 else 1.0]
        for i in (0, 1):
            if targets[i] < self.level[i]:          # switching off: a quick flicker, then dark
                self.level[i] = max(0.0, self.level[i] - dt / 0.7)
            else:
                self.level[i] = min(1.0, self.level[i] + dt / 0.5)
        eaves_t = 0.0 if st >= 3 else 1.0
        self.eaves += (eaves_t - self.eaves) * min(1, dt * 2)
        # the candle
        want = self.active() and st < 3 and t >= self.candle_at
        if want and self.candle == 0.0:
            self.flare = 1.0                        # strike a match
        if want:
            self.candle = min(1.0, self.candle + dt / 1.2)
        else:
            self.candle = max(0.0, self.candle - dt / 1.5)
        self.flare = max(0.0, self.flare - dt / 0.9)
        self.smoke_factor = 0.4 if st >= 3 else 1.0
        # someone walking past inside
        w = self.walker
        lit = max(self.level)
        if w is None:
            self.next_walk -= dt
            if self.next_walk <= 0 and self.active() and lit > 0.6:
                d = random.choice((-1, 1))
                left = self.wins[0].left() - 30 * self.s
                right = self.wins[1].right() + 30 * self.s
                stops = [r.center().x() for r in self.wins if random.random() < 0.35]
                self.walker = {"x": left if d > 0 else right, "dir": d, "end": right if d > 0 else left,
                               "stops": stops, "pause": 0.0, "bob": 0.0}
                self.next_walk = random.uniform(18, 45)
        else:
            if w["pause"] > 0:
                w["pause"] -= dt
            else:
                nx = w["x"] + w["dir"] * 30 * self.s * dt
                for sx in list(w["stops"]):
                    if (w["x"] - sx) * (nx - sx) <= 0:   # reached a window it wants to look out of
                        w["stops"].remove(sx)
                        w["pause"] = random.uniform(1.5, 3.0)
                        nx = sx
                w["x"] = nx
                w["bob"] += dt
            if (w["dir"] > 0 and w["x"] >= w["end"]) or (w["dir"] < 0 and w["x"] <= w["end"]):
                self.walker = None

    # ---------------- drawing ----------------
    def window_level(self, i):
        return self.level[i] if self.active() else 1.0

    def eaves_level(self):
        return self.eaves if self.active() else 1.0

    def _mullions(self, p, r):
        s = self.s
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(FRAME)
        c = r.center()
        p.drawRect(QRectF(c.x() - 1.5 * s, r.top(), 3 * s, r.height()))
        p.drawRect(QRectF(r.left(), c.y() - 1.5 * s, r.width(), 3 * s))

    def draw(self, p, fade):
        if not self.active():
            return
        s = self.s
        for i, r in enumerate(self.wins):
            lvl = self.level[i]
            # the person inside, seen through lit windows
            w = self.walker
            if w is not None and lvl > 0.05 and r.left() - 20 * s < w["x"] < r.right() + 20 * s:
                p.save()
                p.setClipRect(r)
                p.setOpacity(fade * lvl * 0.85)
                bob = abs(math.sin(w["bob"] * 5)) * 1.2 * s
                hx, hy = w["x"], r.top() + r.height() * 0.40 - bob
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(*SILHOUETTE))
                p.drawEllipse(QPointF(hx, hy), 6.2 * s, 7 * s)
                p.drawRect(QRectF(hx - 2.4 * s, hy + 5 * s, 4.8 * s, 4 * s))
                p.drawRoundedRect(QRectF(hx - 12 * s, hy + 8 * s, 24 * s, 30 * s), 8 * s, 8 * s)
                p.restore()
                p.setOpacity(fade)
                self._mullions(p, r)
            # lights out: dark glass with a faint moonlit sheen
            if lvl < 0.999:
                flick = 1.0 if lvl < 0.02 else (0.55 + 0.45 * (math.sin(self.ov.t * 60) > 0))
                p.setOpacity(fade * min(1.0, (1 - lvl) * flick))
                g = QLinearGradient(r.topLeft(), r.bottomRight())
                g.setColorAt(0, QColor(54, 64, 104))
                g.setColorAt(0.45, QColor(30, 36, 66))
                g.setColorAt(1, QColor(22, 26, 50))
                p.fillRect(r, g)
                p.setBrush(QColor(200, 215, 255, 40))
                p.setPen(Qt.PenStyle.NoPen)
                p.drawRect(QRectF(r.left() + r.width() * 0.15, r.top() + 2 * s, 4 * s, r.height() * 0.45))
                p.setOpacity(fade)
                self._mullions(p, r)
        # a candle on the left windowsill
        if self.candle > 0.01 or self.flare > 0.01:
            r = self.wins[0]
            x = r.left() + r.width() * 0.26
            base = r.bottom() - 0.5 * s
            p.setOpacity(fade)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(242, 232, 212))
            p.drawRoundedRect(QRectF(x - 1.8 * s, base - 8 * s, 3.6 * s, 8 * s), 1 * s, 1 * s)
            if self.flare > 0.01:
                pm, rr = self.match_glow
                p.setOpacity(fade * self.flare)
                p.drawPixmap(QPointF(x + 4 * s - rr, base - 10 * s - rr), pm)
            if self.candle > 0.01:
                t = self.ov.t
                fl = 0.85 + 0.1 * math.sin(t * 13) + 0.06 * math.sin(t * 29 + 1)
                pm, rr = self.flame_glow
                p.setOpacity(fade * self.candle * 0.75 * fl)
                p.drawPixmap(QPointF(x - rr, base - 12 * s - rr), pm)
                p.setOpacity(fade * self.candle)
                p.setBrush(QColor(255, 176, 60))
                p.drawEllipse(QPointF(x + 0.3 * math.sin(t * 7) * s, base - 11 * s), 1.6 * s * fl, 3.2 * s * fl)
                p.setBrush(QColor(255, 244, 200))
                p.drawEllipse(QPointF(x, base - 10.4 * s), 0.8 * s, 1.7 * s)
        p.setOpacity(fade)
