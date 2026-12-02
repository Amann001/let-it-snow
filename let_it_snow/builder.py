"""
Build-your-own snowman for Let It Snow.

  Hold Alt + move the mouse   roll a snowball along the snow at the bottom of
                              the screen; it grows the farther it rolls and
                              really picks up snow (it leaves a groove)
  Let go of Alt               leave the ball there; hold Alt over it again to
                              keep rolling it bigger
  Let go over another ball    it's lifted on top - stack as many as you like.
                              With two or more balls it gets a face, arms,
                              buttons and a scarf. A bigger ball on a smaller
                              one rolls off, like in real life
  Alt + click a snowman       change its hat: top hat, beanie, earmuffs, none
  Shift + click (snowball)    hit the top ball and it gets knocked off

Everything you build is saved and comes back next time.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap, QPolygonF, QRadialGradient

R0 = 7.0          # a freshly started snowball
R_MAX = 62.0
GROW = 1.45       # r = sqrt(R0^2 + GROW * snow-weighted distance rolled)
OVERLAP = 0.72    # how much a ball sits into the one below
MAX_STACKS = 6
MAX_LOOSE = 8
HATS = ("top hat", "beanie", "earmuffs", "none")
SCARVES = [(208, 38, 52), (40, 110, 220), (30, 150, 80), (150, 60, 200), (240, 140, 20), (230, 80, 160)]
COAL = QColor(36, 36, 44)


class Builder:
    def __init__(self, ov):
        self.ov = ov
        self.loose = []          # balls lying in the snow: {x, y, vx, vy, r, rot, air, dist}
        self.stacks = []         # snowmen: {x, balls:[r...], hat, scarf, tilt, tilt_v, blink}
        self.rolling = None      # the ball under your cursor while Alt is held
        self.alt_start = None    # where Alt was first held (rolling starts after a little movement)
        self.placing = []        # balls being lifted onto a stack
        self.sprites = {}
        self.load()

    # ---------------- persistence ----------------
    def load(self):
        data = self.ov.app.settings.get("builds") or {}
        W = self.ov.W
        for b in data.get("balls", [])[-MAX_LOOSE:]:
            self.loose.append(self._ball(float(b["x"]) * W, float(b["r"])))
        for s in data.get("stacks", [])[-MAX_STACKS:]:
            self.stacks.append(self._stack(float(s["x"]) * W, [float(r) for r in s.get("balls", [])],
                                           int(s.get("hat", 0)), int(s.get("scarf", 0))))
        self._tidy()

    def _tidy(self):
        """A snowman needs at least two balls: an empty one goes, a single ball becomes a loose snowball."""
        changed = False
        for s in list(self.stacks):
            if len(s["balls"]) == 1 and any(pl["stack"] is s for pl in self.placing):
                continue                          # a ball is on its way up to complete it
            if len(s["balls"]) < 2:
                self.stacks.remove(s)
                if s["balls"]:
                    self.loose.append(self._ball(s["x"], s["balls"][0]))
                for pl in self.placing:
                    if pl["stack"] is s:          # a ball on its way up lands in the snow instead
                        pl["stack"] = None
                changed = True
        while len(self.loose) > MAX_LOOSE:
            self.loose.pop(0)
            changed = True
        return changed

    def save(self):
        self._tidy()
        W = max(1, self.ov.W)
        # a ball still being lifted is saved as part of its snowman, so nothing is lost if the app closes
        pending = {id(pl["stack"]): pl["r"] for pl in self.placing if pl["stack"] is not None}
        self.ov.app.settings["builds"] = {
            "balls": [{"x": round(b["x"] / W, 4), "r": round(b["r"], 1)} for b in self.loose if not b["air"]],
            "stacks": [{"x": round(s["x"] / W, 4),
                        "balls": [round(r, 1) for r in s["balls"] + ([pending[id(s)]] if id(s) in pending else [])],
                        "hat": s["hat"], "scarf": s["scarf"]} for s in self.stacks],
        }
        self.ov.app.save()

    def clear(self):
        for s in self.stacks:
            self.ov.burst(s["x"], self.surface(s["x"]) - 30, 50, speed=180)
        for b in self.loose:
            self.ov.burst(b["x"], b["y"], 20, speed=140)
        self.loose, self.stacks, self.placing, self.rolling = [], [], [], None
        self.save()

    # ---------------- helpers ----------------
    def _ball(self, x, r):
        return {"x": x, "y": self.surface(x) - r, "vx": 0.0, "vy": 0.0, "r": r, "rot": 0.0,
                "air": False, "dist": max(0.0, (r * r - R0 * R0) / GROW)}

    def _stack(self, x, balls, hat=None, scarf=None):
        return {"x": x, "balls": balls, "hat": random.randrange(3) if hat is None else hat,
                "scarf": random.randrange(len(SCARVES)) if scarf is None else scarf,
                "tilt": 0.0, "tilt_v": 0.0, "blink": random.uniform(0, 4)}

    def surface(self, x):
        return self.ov.ground.surface(x)

    def stack_centers(self, s):
        """Centre y of each ball (bottom to top), before tilting."""
        y = self.surface(s["x"])
        out = []
        for r in s["balls"]:
            cy = y - r
            out.append(cy)
            y = cy - r * OVERLAP
        return out

    def stack_at(self, x, y=None, margin=0.0):
        for s in reversed(self.stacks):
            if not s["balls"]:
                continue
            rmax = max(s["balls"])
            if abs(x - s["x"]) < rmax + margin:
                if y is None:
                    return s
                cs = self.stack_centers(s)
                if cs[-1] - s["balls"][-1] - 60 < y < self.surface(s["x"]) + 10:
                    return s
        return None

    def loose_at(self, x, margin=10.0, exclude=None):
        best, bd = None, 1e9
        for b in self.loose:
            if b is exclude or b["air"]:
                continue
            d = abs(b["x"] - x)
            if d < b["r"] + margin and d < bd:
                best, bd = b, d
        return best

    def wobble(self, s, amount):
        s["tilt_v"] += amount

    # ---------------- input ----------------
    def handle_input(self, cx, cy, dt, alt, alt_click):
        ov = self.ov
        if alt_click:
            s = self.stack_at(cx, cy)
            if s is not None:                      # change the hat
                s["hat"] = (s["hat"] + 1) % len(HATS)
                top = self.stack_centers(s)[-1] - s["balls"][-1]
                ov.burst(s["x"], top, 14, speed=90, up=60)
                self.wobble(s, 40)
                self.save()
                self.alt_start = None
                return
        if alt:
            if self.rolling is None:
                if self.alt_start is None:
                    self.alt_start = (cx, cy)
                elif abs(cx - self.alt_start[0]) > 18:       # a real roll, not just a tap of Alt
                    b = self.loose_at(self.alt_start[0], margin=14)
                    if b is None:
                        b = self._ball(min(max(self.alt_start[0], R0), ov.W - R0), R0)
                        self.loose.append(b)
                        if len(self.loose) > MAX_LOOSE:
                            old = self.loose.pop(0)
                            ov.burst(old["x"], old["y"], 16, speed=120)
                    self.rolling = b
            if self.rolling is not None:
                self._roll(self.rolling, cx, dt)
        else:
            self.alt_start = None
            if self.rolling is not None:
                self._release(self.rolling)
                self.rolling = None

    def _roll(self, b, cx, dt):
        ov = self.ov
        g = ov.ground
        target = min(max(cx, b["r"]), ov.W - b["r"])
        dx = target - b["x"]
        step = max(-900 * dt, min(900 * dt, dx))
        if abs(step) < 0.05:
            return
        b["x"] += step
        b["rot"] += step / max(b["r"], 1)
        # pick up snow from the ground under the ball (leaves a groove)
        a, e = g.col_at(b["x"] - b["r"] * 0.55), g.col_at(b["x"] + b["r"] * 0.55)
        seg = g.h[a:e + 1]
        depth = float(seg.mean()) if len(seg) else 0.0
        take = min(0.8, abs(step) * 0.05)
        if len(seg):
            np.maximum(seg - take, 0, out=seg)
            g.dirty = True
        b["dist"] += abs(step) * (0.35 + 0.65 * min(1.0, depth / 6.0))
        b["r"] = min(R_MAX, math.sqrt(R0 * R0 + GROW * b["dist"]))
        b["y"] = self.surface(b["x"]) - b["r"]
        if random.random() < min(0.6, abs(step) * 0.08):    # little clumps flick off
            ov.add_crumbs(np.array([b["x"] - math.copysign(b["r"] * 0.7, step)]), np.array([b["y"] + b["r"] * 0.6]),
                          np.array([-math.copysign(random.uniform(30, 90), step)]),
                          np.array([-random.uniform(40, 120)]), np.array([random.uniform(1.0, 2.0)]))

    def _release(self, b):
        ov = self.ov
        if b["r"] < 9:                               # too small to keep: it crumbles
            self.loose.remove(b)
            ov.burst(b["x"], b["y"], 8, speed=60, up=30)
            self.save()
            return
        s = self.stack_at(b["x"], margin=-max(4.0, b["r"] * 0.3))
        if s is None:
            other = self.loose_at(b["x"], margin=-b["r"] * 0.2, exclude=b)
            if other is not None:                    # two loose balls: start a snowman
                self.loose.remove(other)
                s = self._stack(other["x"], [other["r"]])
                self.stacks.append(s)
                if len(self.stacks) > MAX_STACKS:
                    old = self.stacks.pop(0)
                    ov.burst(old["x"], self.surface(old["x"]) - 30, 50, speed=180)
        if s is not None:
            self.loose.remove(b)
            self.placing.append({"r": b["r"], "x0": b["x"], "y0": b["y"], "stack": s, "p": 0.0, "rot": b["rot"]})
        self.save()

    # ---------------- events from the rest of the app ----------------
    def hit(self, x, y):
        """A thrown snowball landed at (x, y). Knock off a snowman's top ball if it hits it."""
        for s in reversed(self.stacks):
            if len(s["balls"]) < 2:
                continue
            cs = self.stack_centers(s)
            r = s["balls"][-1]
            if math.hypot(x - s["x"], y - cs[-1]) < r * 1.15 + 6:
                s["balls"].pop()
                ball = self._ball(s["x"], r)
                ball.update(y=cs[-1], air=True, vx=math.copysign(random.uniform(140, 220), s["x"] - x or 1),
                            vy=-random.uniform(160, 260))
                self.loose.append(ball)
                if len(s["balls"]) == 1:             # just a ball left
                    self.stacks.remove(s)
                    self.loose.append(self._ball(s["x"], s["balls"][0]))
                else:
                    self.wobble(s, 120)
                self.save()
                return True
            if abs(x - s["x"]) < max(s["balls"]) and cs[-1] - r < y < self.surface(s["x"]):
                self.wobble(s, 70)
                return True
        # a ball lying in the snow cracks into a smaller one, and a small one crumbles away
        for b in reversed(self.loose):
            if b is self.rolling:
                continue
            if math.hypot(x - b["x"], y - b["y"]) < b["r"] + 10:
                self.ov.burst(b["x"], b["y"], int(12 + b["r"] * 1.2), speed=170, up=90)
                if b["r"] < 18:
                    self.loose.remove(b)
                else:
                    b["r"] *= 0.6
                    b["dist"] = max(0.0, (b["r"] ** 2 - R0 * R0) / GROW)
                    b["vx"] = math.copysign(random.uniform(60, 110), b["x"] - x or 1)
                self.save()
                return True
        return False

    def gust(self, direction):
        for s in self.stacks:
            self.wobble(s, direction * random.uniform(60, 110) * (0.6 + 0.15 * len(s["balls"])))

    # ---------------- simulation ----------------
    def update(self, dt):
        ov = self.ov
        if self._tidy():
            self.save()
        for b in list(self.loose):
            if b is self.rolling:
                continue
            ground = self.surface(b["x"]) - b["r"]
            if b["air"]:
                b["vy"] += 1500 * dt
                b["x"] += b["vx"] * dt
                b["y"] += b["vy"] * dt
                b["rot"] += b["vx"] * dt / b["r"]
                if b["y"] >= ground:
                    b["y"] = ground
                    b["air"] = False
                    b["vx"] *= 0.55
                    ov.burst(b["x"], ground + b["r"], 12, speed=110, up=50)
                    self.save()
            else:
                if abs(b["vx"]) > 1:                  # rolling to a stop
                    b["x"] += b["vx"] * dt
                    b["rot"] += b["vx"] * dt / b["r"]
                    b["vx"] *= math.exp(-2.2 * dt)
                b["y"] = ground
            if b["x"] < -b["r"] or b["x"] > ov.W + b["r"]:
                self.loose.remove(b)
                continue
            b["x"] = min(max(b["x"], b["r"]), ov.W - b["r"])
        # balls being lifted onto a snowman
        for pl in list(self.placing):
            pl["p"] = min(1.0, pl["p"] + dt / 0.45)
            s = pl["stack"]
            if s is None or s not in self.stacks:      # the snowman vanished: the ball drops into the snow
                self.placing.remove(pl)
                ball = self._ball(pl["x0"], pl["r"])
                ball.update(y=pl["y0"], air=True, vy=-40)
                self.loose.append(ball)
                continue
            if pl["p"] >= 1.0:
                self.placing.remove(pl)
                cs = self.stack_centers(s)
                top_y = cs[-1] - s["balls"][-1] * OVERLAP
                too_big = pl["r"] > s["balls"][-1] * 1.12
                too_tall = top_y - 2 * pl["r"] < ov.H * 0.12
                if too_big or too_tall:                   # it rolls off, like real life
                    side = random.choice((-1, 1))
                    ball = self._ball(s["x"] + side * 4, pl["r"])
                    ball.update(y=top_y - pl["r"], air=True, vx=side * random.uniform(120, 200), vy=-60)
                    self.loose.append(ball)
                    self.wobble(s, side * 90)
                else:
                    s["balls"].append(pl["r"])
                    self.wobble(s, random.choice((-1, 1)) * 25)
                    ov.burst(s["x"], top_y, 10, speed=70, up=40)
                self.save()
        # springy wobble
        for s in self.stacks:
            s["tilt_v"] += (-60 * s["tilt"] - 4.5 * s["tilt_v"]) * dt
            s["tilt"] += s["tilt_v"] * dt
            s["tilt"] = max(-14.0, min(14.0, s["tilt"]))

    # ---------------- drawing ----------------
    def _sprite(self, r):
        key = round(r * 2) / 2
        pm = self.sprites.get(key)
        if pm is None:
            d = self.ov.dpr
            size = key * 2 + 4
            pm = QPixmap(max(1, int(size * d)), max(1, int(size * d)))
            pm.setDevicePixelRatio(d)
            pm.fill(Qt.GlobalColor.transparent)
            p = QPainter(pm)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            c = size / 2
            g = QRadialGradient(QPointF(c - key * 0.35, c - key * 0.4), key * 1.3)
            g.setColorAt(0, QColor(255, 255, 255))
            g.setColorAt(0.65, QColor(236, 243, 252))
            g.setColorAt(1, QColor(188, 205, 233))
            p.setPen(QPen(QColor(140, 162, 200, 170), 1.0))
            p.setBrush(g)
            p.drawEllipse(QPointF(c, c), key, key)
            p.end()
            pm = (pm, c)
            self.sprites[key] = pm
            if len(self.sprites) > 200:
                self.sprites.pop(next(iter(self.sprites)))
        return pm

    def _draw_ball(self, p, x, y, r, rot):
        pm, c = self._sprite(r)
        p.drawPixmap(QPointF(x - c, y - c), pm)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(176, 194, 226, 150))
        for k in range(3):                           # specks of texture that turn as it rolls
            a = rot + k * 2.1
            p.drawEllipse(QPointF(x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55),
                          max(0.8, r * 0.07), max(0.8, r * 0.06))

    def draw(self, p, fade):
        t = self.ov.t
        p.setOpacity(fade)
        for s in self.stacks:
            self._draw_stack(p, s, t)
        for b in self.loose:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(20, 40, 80, 50))
            p.drawEllipse(QPointF(b["x"], self.surface(b["x"]) + 1), b["r"] * 0.9, max(1.5, b["r"] * 0.12))
            self._draw_ball(p, b["x"], b["y"], b["r"], b["rot"])
        for pl in self.placing:                      # lifted in an arc onto the snowman
            s = pl["stack"]
            if s not in self.stacks:
                continue
            cs = self.stack_centers(s)
            tx, ty = s["x"], cs[-1] - s["balls"][-1] * OVERLAP - pl["r"]
            q = pl["p"]
            e = q * q * (3 - 2 * q)
            x = pl["x0"] + (tx - pl["x0"]) * e
            y = pl["y0"] + (ty - pl["y0"]) * e - 70 * math.sin(math.pi * q)
            self._draw_ball(p, x, y, pl["r"], pl["rot"] + q * 3)

    def _draw_stack(self, p, s, t):
        if not s["balls"]:
            return
        x0, base = s["x"], self.surface(s["x"])
        cs = self.stack_centers(s)
        rs = s["balls"]
        p.save()
        p.translate(x0, base)
        p.rotate(s["tilt"])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(20, 40, 80, 55))
        p.drawEllipse(QPointF(0, 1), rs[0] * 1.05, max(2.0, rs[0] * 0.14))
        n = len(rs)
        # stick arms on the ball just below the head (drawn first so they sit behind it)
        if n >= 2:
            ai = n - 2
            ar, ay = rs[ai], cs[ai] - base
            pen = QPen(QColor(104, 68, 38), max(1.6, ar * 0.11))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            for side in (-1, 1):
                sx, sy = side * ar * 0.8, ay - ar * 0.15
                ex, ey = side * ar * 1.85, ay - ar * 0.95
                p.drawLine(QPointF(sx, sy), QPointF(ex, ey))
                mx, my = sx + (ex - sx) * 0.7, sy + (ey - sy) * 0.7
                p.drawLine(QPointF(mx, my), QPointF(mx + side * ar * 0.28, my + ar * 0.08))
                p.drawLine(QPointF(ex, ey), QPointF(ex + side * ar * 0.12, ey - ar * 0.3))
            p.setPen(Qt.PenStyle.NoPen)
        for i, r in enumerate(rs):
            self._draw_ball(p, 0, cs[i] - base, r, i * 1.7)
            if n >= 2 and i < n - 1:                 # coal buttons on the body
                p.setBrush(COAL)
                for f in ((-0.3, 0.0, 0.3) if i == n - 2 else (-0.15, 0.25)):
                    p.drawEllipse(QPointF(0, cs[i] - base + f * r), max(1.0, r * 0.075), max(1.0, r * 0.075))
        if n >= 2:
            self._draw_face(p, s, cs[-1] - base, rs[-1], t)
        p.restore()

    def _draw_face(self, p, s, cy, r, t):
        sc = QColor(*SCARVES[s["scarf"] % len(SCARVES)])
        # scarf where the head meets the body
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(sc)
        nk = cy + r * 0.82
        p.drawRoundedRect(QRectF(-r * 0.95, nk - r * 0.16, r * 1.9, r * 0.32), r * 0.15, r * 0.15)
        p.drawPolygon(QPolygonF([QPointF(r * 0.3, nk), QPointF(r * 0.62, nk), QPointF(r * 0.7, nk + r * 0.75),
                                 QPointF(r * 0.38, nk + r * 0.7)]))
        p.setBrush(QColor(255, 255, 255, 110))
        p.drawRect(QRectF(r * 0.38, nk + r * 0.3, r * 0.3, r * 0.07))
        # eyes (they blink), carrot nose, coal smile
        blink = ((t + s["blink"]) % 4.6) < 0.14
        if blink:
            pen = QPen(COAL, max(1.0, r * 0.06))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            for ex in (-0.32, 0.32):
                p.drawLine(QPointF((ex - 0.1) * r, cy - 0.18 * r), QPointF((ex + 0.1) * r, cy - 0.18 * r))
            p.setPen(Qt.PenStyle.NoPen)
        else:
            p.setBrush(COAL)
            for ex in (-0.32, 0.32):
                p.drawEllipse(QPointF(ex * r, cy - 0.2 * r), r * 0.1, r * 0.11)
            p.setBrush(QColor(255, 255, 255))
            for ex in (-0.29, 0.35):
                p.drawEllipse(QPointF(ex * r, cy - 0.24 * r), r * 0.03, r * 0.03)
        p.setBrush(QColor(242, 132, 32))
        p.drawPolygon(QPolygonF([QPointF(0, cy - 0.04 * r), QPointF(r * 0.85, cy + 0.06 * r), QPointF(0, cy + 0.14 * r)]))
        p.setBrush(QColor(255, 140, 165, 80))
        p.drawEllipse(QPointF(-0.5 * r, cy + 0.12 * r), r * 0.14, r * 0.1)
        p.drawEllipse(QPointF(0.5 * r, cy + 0.12 * r), r * 0.14, r * 0.1)
        p.setBrush(COAL)
        for k in range(5):
            a = math.radians(205 + k * 32.5)
            p.drawEllipse(QPointF(math.cos(a) * r * 0.42 * -1, cy + 0.2 * r - math.sin(a) * r * 0.22),
                          r * 0.045, r * 0.045)
        # the hat
        hat = HATS[s["hat"] % len(HATS)]
        top = cy - r
        if hat == "top hat":
            p.setBrush(QColor(34, 34, 46))
            p.drawRoundedRect(QRectF(-r * 0.78, top + r * 0.08, r * 1.56, r * 0.17), r * 0.06, r * 0.06)
            p.drawRoundedRect(QRectF(-r * 0.5, top - r * 0.75, r * 1.0, r * 0.88), r * 0.05, r * 0.05)
            p.setBrush(sc.darker(115))
            p.drawRect(QRectF(-r * 0.5, top - r * 0.12, r * 1.0, r * 0.15))
        elif hat == "beanie":
            p.setBrush(sc)
            path = QPainterPath(QPointF(-r * 0.86, top + r * 0.32))
            path.cubicTo(QPointF(-r * 0.86, top - r * 0.55), QPointF(r * 0.86, top - r * 0.55),
                         QPointF(r * 0.86, top + r * 0.32))
            path.closeSubpath()
            p.drawPath(path)
            p.setBrush(sc.lighter(135))
            p.drawRoundedRect(QRectF(-r * 0.9, top + r * 0.16, r * 1.8, r * 0.24), r * 0.1, r * 0.1)
            p.setBrush(QColor(250, 250, 255))
            p.drawEllipse(QPointF(0, top - r * 0.38), r * 0.2, r * 0.2)
        elif hat == "earmuffs":
            pen = QPen(sc.darker(120), max(1.5, r * 0.1))
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawArc(QRectF(-r * 0.9, top - r * 0.08, r * 1.8, r * 1.4), 15 * 16, 150 * 16)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(sc)
            for side in (-1, 1):
                p.drawEllipse(QPointF(side * r * 0.9, cy - r * 0.12), r * 0.24, r * 0.28)
            p.setBrush(QColor(255, 255, 255, 120))
            for side in (-1, 1):
                p.drawEllipse(QPointF(side * r * 0.86, cy - r * 0.2), r * 0.08, r * 0.1)
