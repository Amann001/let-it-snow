"""
Wildlife for Let It Snow: a rabbit, a fox, a deer and robins that live on the
winter wallpaper and react to your cursor.

  rabbit  hops across the near snow, leaves footprints; get close and it sits
          up, then dashes off                                  (any time)
  fox     trots along the hillside, stops to sniff; it looks at your cursor,
          then runs                                     (dawn, dusk, night)
  deer    grazes at the forest edge; come close and it leaps away into the
          trees                                         (dawn, dusk, night)
  robins  perch on the fence posts; hover and they flutter off, coming back
          a little later                                  (dawn, day, dusk)

All sprites are drawn in the wallpaper's 1920x1080 design space and scaled to
the screen, then cached as images, so each frame is only a few image blits.
"""
from __future__ import annotations

import math
import random

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPen, QPixmap, QPolygonF


# ----------------------------------------------------------------------------
# Drawing helpers
# ----------------------------------------------------------------------------
def canvas(w, h, s, dpr):
    pm = QPixmap(max(1, int(math.ceil(w * s * dpr))), max(1, int(math.ceil(h * s * dpr))))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(s, s)
    p.setPen(Qt.PenStyle.NoPen)
    return pm, p


def ell(p, color, cx, cy, rx, ry, rot=0.0):
    p.save()
    p.translate(cx, cy)
    p.rotate(rot)
    p.setBrush(QColor(*color))
    p.drawEllipse(QPointF(0, 0), rx, ry)
    p.restore()


def poly(p, color, *pts):
    p.setBrush(QColor(*color))
    p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in pts]))


def line(p, color, w, *pts):
    pen = QPen(QColor(*color), w)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    for a, b in zip(pts, pts[1:]):
        p.drawLine(QPointF(*a), QPointF(*b))
    p.setPen(Qt.PenStyle.NoPen)


SHADOW = (25, 35, 75, 60)


# ----------------------------------------------------------------------------
# Rabbit  (44 x 34, feet at y=32, facing right)
# ----------------------------------------------------------------------------
FUR, FUR_DARK, BELLY, EAR_IN, TAIL = (176, 158, 142), (132, 114, 102), (230, 220, 210), (236, 170, 170), (250, 250, 252)


def make_rabbit(pose, s, dpr):
    pm, p = canvas(44, 34, s, dpr)
    ell(p, SHADOW, 21, 32.4, 12, 1.8)
    if pose == "sit":                       # sitting up, ears tall
        ell(p, TAIL, 8, 24, 4, 4)
        ell(p, FUR, 17, 24, 10.5, 8.5)
        ell(p, FUR_DARK, 13, 27, 7, 5)
        ell(p, BELLY, 22, 27, 5, 4.2)
        ell(p, FUR, 25, 31, 3.6, 1.6)
        head = (27, 13.5)
        ears = ((24.5, 4.5, -8), (28.5, 5, 10))
    elif pose == "hop":                     # stretched out mid-air
        ell(p, FUR_DARK, 8, 25, 7.5, 2.6, 25)
        ell(p, TAIL, 7, 17, 3.6, 3.6)
        ell(p, FUR, 20, 20, 13, 7, -12)
        ell(p, BELLY, 24, 23, 6, 3, -12)
        ell(p, FUR, 33, 26, 5, 1.9, -20)
        head = (32, 12.5)
        ears = ((25, 7, -58), (27, 6, -48))
    else:                                    # crouched, resting between hops
        ell(p, TAIL, 6.5, 24, 3.8, 3.8)
        ell(p, FUR, 18, 25, 12, 7.5)
        ell(p, FUR_DARK, 13, 28, 7, 4)
        ell(p, FUR, 28, 30.5, 4, 1.6)
        head = (29, 19.5)
        ears = ((23.5, 14, -62), (25, 13, -52))
    hx, hy = head
    for ex, ey, rot in ears:
        ell(p, FUR, ex, ey, 2.3, 7.6, rot)
        ell(p, EAR_IN, ex, ey + 0.5, 1.1, 5.4, rot)
    ell(p, FUR, hx, hy, 6.5, 6)
    ell(p, BELLY, hx + 3, hy + 3.5, 3, 2.2)
    ell(p, (30, 20, 20), hx + 2.5, hy - 0.5, 1.25, 1.35)
    ell(p, (255, 255, 255), hx + 2.9, hy - 1, 0.4, 0.4)
    ell(p, (220, 130, 140), hx + 6.2, hy + 1.8, 1.1, 0.9)
    p.end()
    return pm, 22 * s, 32 * s


# ----------------------------------------------------------------------------
# Fox  (76 x 44, feet at y=42, facing right)
# ----------------------------------------------------------------------------
ORANGE, ORANGE_DARK, WHITE, LEGS = (226, 116, 42), (176, 80, 28), (246, 244, 240), (52, 36, 32)


def make_fox(pose, s, dpr):
    pm, p = canvas(76, 44, s, dpr)
    ell(p, SHADOW, 38, 42.5, 26, 2)
    if pose == "run":
        far = [((24, 28), (9, 36)), ((50, 28), (63, 35))]
        near = [((28, 29), (13, 39)), ((54, 29), (66, 38))]
        tail_rot, body_rx = 4, 19
    elif pose == "a":
        far = [((24, 28), (20, 42)), ((50, 28), (54, 42))]
        near = [((28, 29), (31, 42)), ((54, 29), (50, 42))]
        tail_rot, body_rx = 18, 17
    elif pose == "b":
        far = [((24, 28), (28, 42)), ((50, 28), (46, 42))]
        near = [((28, 29), (24, 42)), ((54, 29), (57, 42))]
        tail_rot, body_rx = 22, 17
    else:   # stand
        far = [((24, 28), (23, 42)), ((50, 28), (50, 42))]
        near = [((28, 29), (28, 42)), ((54, 29), (54, 42))]
        tail_rot, body_rx = 26, 17
    for a, b in far:
        line(p, (34, 24, 22), 3.2, a, b)
    ell(p, ORANGE, 12, 22, 13, 5.6, tail_rot)
    ell(p, WHITE, 1.5, 22 + tail_rot * 0.22, 4, 3.2, tail_rot)
    g = QLinearGradient(0, 15, 0, 31)
    g.setColorAt(0, QColor(*ORANGE_DARK))
    g.setColorAt(0.5, QColor(*ORANGE))
    g.setColorAt(1, QColor(*ORANGE))
    p.setBrush(g)
    p.drawEllipse(QPointF(36, 23), body_rx, 8)
    ell(p, WHITE, 39, 27.5, 11, 3.2)
    ell(p, WHITE, 51, 25, 5, 6)
    for a, b in near:
        line(p, LEGS, 3.4, a, b)
    head_y = 15 if pose != "run" else 18
    # head and pointed ears
    poly(p, ORANGE, (51, head_y - 5), (53, head_y - 14), (57, head_y - 6))
    poly(p, LEGS, (52.3, head_y - 10), (53, head_y - 14), (54.6, head_y - 9.8))
    poly(p, ORANGE, (56, head_y - 6), (59, head_y - 13.5), (61, head_y - 5))
    poly(p, LEGS, (58, head_y - 10), (59, head_y - 13.5), (60, head_y - 10))
    ell(p, ORANGE, 56, head_y + 1, 7, 6)
    poly(p, ORANGE, (58, head_y - 2), (70, head_y + 3), (58, head_y + 7))
    poly(p, WHITE, (57, head_y + 3), (69, head_y + 4), (58, head_y + 7))
    ell(p, (30, 20, 20), 70, head_y + 3, 1.6, 1.4)
    ell(p, (30, 20, 20), 59.5, head_y - 1, 1.2, 1.0)
    p.end()
    return pm, 38 * s, 42 * s


# ----------------------------------------------------------------------------
# Deer  (84 x 86, feet at y=84, facing right)
# ----------------------------------------------------------------------------
COAT, COAT_DARK, DEER_BELLY, ANTLER = (156, 106, 66), (112, 74, 46), (228, 208, 182), (220, 202, 170)


def antlers(p, x, y, tilt=0.0):
    c = math.cos(math.radians(tilt))
    sn = math.sin(math.radians(tilt))

    def r(dx, dy):
        return (x + dx * c - dy * sn, y + dx * sn + dy * c)
    for off in (0, 3.2):
        line(p, ANTLER, 1.7, r(off, 0), r(off - 2, -9), r(off - 1, -14))
        line(p, ANTLER, 1.4, r(off - 1.4, -5), r(off - 6, -8))
        line(p, ANTLER, 1.4, r(off - 1.8, -9.5), r(off + 3, -13))


def make_deer(pose, s, dpr):
    pm, p = canvas(84, 86, s, dpr)
    ell(p, SHADOW, 40, 84.5, 26, 2.2)
    leap = pose == "leap"
    if leap:
        far = [((50, 50), (64, 58), (70, 64)), ((26, 50), (12, 58), (6, 62))]
        near = [((46, 52), (60, 62), (66, 66)), ((30, 52), (14, 62), (8, 66))]
    else:
        far = [((26, 50), (24, 84)), ((52, 50), (54, 84))]
        near = [((30, 52), (31, 84)), ((48, 52), (47, 84))]
    for pts in far:
        line(p, COAT_DARK, 3.2, *pts)
    body_rot = -8 if leap else 0
    ell(p, COAT, 38, 46, 21, 11, body_rot)
    ell(p, DEER_BELLY, 40, 52, 14, 4, body_rot)
    ell(p, DEER_BELLY, 19, 44, 5, 6)
    ell(p, (248, 244, 238), 16, 40, 2.6, 4.2, -20)
    if pose == "graze":
        poly(p, COAT, (49, 40), (57, 44), (68, 70), (61, 74))
        ell(p, COAT, 65, 74, 6, 4.6, 70)
        ell(p, COAT, 67, 80, 3.6, 3, 80)
        ell(p, (40, 26, 20), 67.5, 83, 1.4, 1.1)
        ell(p, (20, 14, 12), 63, 72, 1.1, 1.1)
        ell(p, COAT, 59, 69, 4, 2, 30)
        antlers(p, 61, 68, tilt=-70)
    else:
        poly(p, COAT, (50, 42), (58, 18), (66, 20), (60, 46))
        ell(p, DEER_BELLY, 61, 36, 3, 7, 15)
        ell(p, COAT, 64, 17, 6, 5, 15)
        ell(p, COAT, 71, 21, 4.5, 3.2, 20)
        ell(p, (40, 26, 20), 75, 22.5, 1.5, 1.2)
        ell(p, (20, 14, 12), 64.5, 15, 1.2, 1.2)
        ell(p, COAT, 57, 11, 4.2, 2.1, -35)
        ell(p, DEER_BELLY, 57, 11, 2.4, 1.0, -35)
        antlers(p, 62, 11)
    for pts in near:
        line(p, (126, 88, 58), 3.4, *pts)
    if not leap:
        for x in (31, 47):
            ell(p, (50, 34, 26), x, 84, 2.2, 1.2)
    p.end()
    return pm, 40 * s, 84 * s


# ----------------------------------------------------------------------------
# Robin  (20 x 18, feet at y=17, facing right)
# ----------------------------------------------------------------------------
def make_robin(pose, s, dpr):
    pm, p = canvas(20, 18, s, dpr)
    poly(p, (90, 72, 64), (4, 10), (0, 13), (5, 12))
    ell(p, (108, 88, 78), 9, 10, 6, 4.6)
    ell(p, (238, 112, 58), 12, 11.5, 4, 3.4)
    ell(p, (72, 60, 56), 14, 6, 3.4, 3.2)
    ell(p, (255, 255, 255), 15.2, 5.4, 0.9, 0.9)
    ell(p, (10, 10, 10), 15.3, 5.4, 0.55, 0.55)
    poly(p, (232, 182, 60), (17, 5.8), (19.6, 6.7), (17, 7.6))
    if pose == "perch":
        ell(p, (86, 68, 60), 8, 9.5, 4, 2.6, -10)
        line(p, (60, 40, 30), 0.8, (9, 14), (8.4, 17))
        line(p, (60, 40, 30), 0.8, (11, 14), (11, 17))
    elif pose == "up":
        poly(p, (86, 68, 60), (7, 8), (2, 0.5), (12, 7))
    else:
        poly(p, (86, 68, 60), (7, 10), (4, 17), (12, 11))
    p.end()
    return pm, 10 * s, 17 * s


# ----------------------------------------------------------------------------
# Behaviour
# ----------------------------------------------------------------------------
class Wildlife:
    def __init__(self, ov):
        self.ov = ov
        S = ov.scene
        self.phase = S["phase"]
        self.s = s = S["sx"]
        d = ov.dpr
        self.rab = {k: make_rabbit(k, s, d) for k in ("sit", "hop", "crouch")}
        self.fox_pm = {k: make_fox(k, s, d) for k in ("a", "b", "stand", "run")}
        self.deer_pm = {k: make_deer(k, s, d) for k in ("alert", "graze", "leap")}
        self.bird_pm = {k: make_robin(k, s, d) for k in ("perch", "up", "down")}
        self.prints = []
        self.rabbit = None
        self.next_rabbit = random.uniform(4, 14)
        self.fox = None
        self.next_fox = random.uniform(12, 35)
        self.deer = None
        self.next_deer = random.uniform(8, 25)
        self.birds = []
        if self.phase in ("dawn", "day", "dusk") and S["fence"]:
            for i in (1, 3, 4):
                if i < len(S["fence"]):
                    self.birds.append(self._perched(i))

    # ---- helpers ----
    def _perched(self, post):
        x, y = self.ov.scene["fence"][post]
        return {"post": post, "x": x, "y": y, "state": "perch", "flip": random.random() < 0.5,
                "timer": random.uniform(1, 4), "bob": 0.0, "vx": 0.0, "vy": 0.0, "p": 0.0}

    def _print(self, x, y, kind, flip=False):
        self.prints.append((x, y, self.ov.t, kind, flip))
        if len(self.prints) > 320:
            self.prints = self.prints[-320:]

    def rabbit_y(self, x):
        return self.ov.ground_at("drift_y", x) + 26 * self.s

    def fox_y(self, x):
        return self.ov.ground_at("front_y", x) + 70 * self.s

    # ---- update ----
    def update(self, dt, cx, cy):
        ov, s = self.ov, self.s
        t = ov.t
        night_ish = self.phase in ("dawn", "dusk", "night")

        # --- rabbit ---
        if self.rabbit is None:
            self.next_rabbit -= dt
            if self.next_rabbit <= 0:
                d = random.choice((-1, 1))
                self.rabbit = {"x": -30.0 if d > 0 else ov.W + 30.0, "dir": d, "state": "pause", "timer": 0.2,
                               "q": 0.0, "x0": 0.0, "x1": 0.0, "dur": 0.42, "flee": False}
        else:
            r = self.rabbit
            ry = self.rabbit_y(r["x"])
            if not r["flee"] and r["state"] != "alert" and math.hypot(cx - r["x"], cy - (ry - 14 * s)) < 85:
                r["state"], r["timer"] = "alert", 0.55           # sits up, ears tall...
                r["dir"] = 1 if r["x"] >= cx else -1
            if r["state"] in ("pause", "sit", "alert"):
                r["timer"] -= dt
                if r["timer"] <= 0:
                    if r["state"] == "alert":
                        r["flee"] = True                       # ...then dashes off
                    if r["state"] == "pause" and not r["flee"] and random.random() < 0.18:
                        r["state"], r["timer"] = "sit", random.uniform(1.2, 3.0)
                    else:
                        r["state"], r["q"], r["x0"] = "hop", 0.0, r["x"]
                        r["x1"] = r["x"] + r["dir"] * (64 if r["flee"] else 34) * s
                        r["dur"] = 0.27 if r["flee"] else 0.42
            elif r["state"] == "hop":
                r["q"] = min(1.0, r["q"] + dt / r["dur"])
                r["x"] = r["x0"] + (r["x1"] - r["x0"]) * r["q"]
                if r["q"] >= 1.0:
                    self._print(r["x"], self.rabbit_y(r["x"]), "rabbit")
                    r["state"] = "pause"
                    r["timer"] = 0.04 if r["flee"] else random.uniform(0.12, 0.7)
            if (r["x"] < -50 and r["dir"] < 0) or (r["x"] > ov.W + 50 and r["dir"] > 0):
                self.rabbit = None
                self.next_rabbit = random.uniform(25, 60)

        # --- fox (dawn, dusk, night) ---
        if self.fox is None:
            if night_ish:
                self.next_fox -= dt
                if self.next_fox <= 0:
                    d = random.choice((-1, 1))
                    self.fox = {"x": -60.0 if d > 0 else ov.W + 60.0, "dir": d, "state": "walk",
                                "timer": random.uniform(4, 9), "step": 0.0, "dist": 0.0}
        else:
            f = self.fox
            fy = self.fox_y(f["x"])
            if f["state"] in ("walk", "sniff") and math.hypot(cx - f["x"], cy - (fy - 20 * s)) < 105:
                f["state"], f["timer"] = "look", 0.8
                f["dir"] = 1 if cx > f["x"] else -1               # turns to look at you
            if f["state"] == "walk":
                v = 52 * s
                f["x"] += f["dir"] * v * dt
                f["step"] += dt
                f["dist"] += v * dt
                if f["dist"] > 15 * s:
                    f["dist"] = 0.0
                    self._print(f["x"], fy, "fox")
                f["timer"] -= dt
                if f["timer"] <= 0:
                    f["state"], f["timer"] = "sniff", random.uniform(1.2, 2.6)
            elif f["state"] == "sniff":
                f["timer"] -= dt
                if f["timer"] <= 0:
                    f["state"], f["timer"] = "walk", random.uniform(4, 9)
            elif f["state"] == "look":
                f["timer"] -= dt
                if f["timer"] <= 0:
                    f["state"] = "run"
                    f["dir"] = -1 if cx > f["x"] else 1
            elif f["state"] == "run":
                f["x"] += f["dir"] * 300 * s * dt
                f["step"] += dt
            if (f["x"] < -90 and f["dir"] < 0) or (f["x"] > ov.W + 90 and f["dir"] > 0):
                self.fox = None
                self.next_fox = random.uniform(45, 100)

        # --- deer (dawn, dusk, night) ---
        if self.deer is None:
            if night_ish:
                self.next_deer -= dt
                if self.next_deer <= 0:
                    x = 845 * s
                    self.deer = {"x": x, "y": ov.ground_at("front_y", x) + 12 * s, "alpha": 0.0, "state": "graze",
                                 "timer": random.uniform(3, 6), "life": random.uniform(35, 60), "dir": 1,
                                 "q": 0.0, "x0": x, "leaving": False}
        else:
            dr = self.deer
            dr["life"] -= dt
            near = math.hypot(cx - dr["x"], cy - (dr["y"] - 40 * s)) < 120
            if near and dr["state"] in ("graze", "alert", "walk_off"):
                dr["state"], dr["timer"], dr["dir"] = "startle", 0.55, -1
            if dr["state"] in ("graze", "alert"):
                dr["alpha"] = min(1.0, dr["alpha"] + dt / 2.5)
                dr["timer"] -= dt
                if dr["timer"] <= 0:
                    if dr["life"] <= 0:
                        dr["state"], dr["dir"] = "walk_off", -1
                    elif dr["state"] == "graze":
                        dr["state"], dr["timer"] = "alert", random.uniform(1.0, 2.5)
                    else:
                        dr["state"], dr["timer"] = "graze", random.uniform(3, 6)
            elif dr["state"] == "walk_off":
                dr["x"] -= 22 * s * dt
                dr["alpha"] -= dt / 4.0
            elif dr["state"] == "startle":
                dr["timer"] -= dt
                if dr["timer"] <= 0:
                    dr["state"], dr["q"], dr["x0"] = "leap", 0.0, dr["x"]
            elif dr["state"] == "leap":                         # bounds away into the trees
                dr["q"] += dt / 0.55
                if dr["q"] >= 1.0:
                    dr["q"] -= 1.0
                    dr["x0"] -= 80 * s
                    self._print(dr["x0"], dr["y"], "deer")
                dr["x"] = dr["x0"] - 80 * s * dr["q"]
                dr["alpha"] -= dt / 1.6
            if dr["alpha"] <= 0 and dr["state"] in ("walk_off", "leap"):
                self.deer = None
                self.next_deer = random.uniform(60, 140)

        # --- robins on the fence ---
        scared = any(b["state"] == "perch" and math.hypot(cx - b["x"], cy - (b["y"] - 8 * s)) < 75
                     for b in self.birds)
        for b in self.birds:
            if b["state"] == "perch":
                if scared:
                    b["state"] = "fly"
                    b["flip"] = cx > b["x"]
                    b["vx"] = (-1 if b["flip"] else 1) * random.uniform(110, 180) * s
                    b["vy"] = -random.uniform(110, 170) * s
                    continue
                b["timer"] -= dt
                b["bob"] = max(0.0, b["bob"] - dt)
                if b["timer"] <= 0:                              # a little hop, maybe turn around
                    b["timer"] = random.uniform(1.2, 4.0)
                    b["bob"] = 0.18
                    if random.random() < 0.4:
                        b["flip"] = not b["flip"]
            elif b["state"] == "fly":
                b["x"] += b["vx"] * dt
                b["y"] += b["vy"] * dt
                b["vy"] -= 20 * s * dt
                if b["y"] < -30 or b["x"] < -30 or b["x"] > ov.W + 30:
                    b["state"], b["timer"] = "gone", random.uniform(20, 40)
            elif b["state"] == "gone":
                b["timer"] -= dt
                if b["timer"] <= 0:
                    px, py = ov.scene["fence"][b["post"]]
                    b.update(state="return", p=0.0, x0=ov.W + 30.0, y0=py - 220 * s, flip=True)
            elif b["state"] == "return":                         # swoops back to its post
                px, py = ov.scene["fence"][b["post"]]
                b["p"] = min(1.0, b["p"] + dt / 2.2)
                q = b["p"] * b["p"] * (3 - 2 * b["p"])
                b["x"] = b["x0"] + (px - b["x0"]) * q
                b["y"] = b["y0"] + (py - b["y0"]) * q - 40 * s * math.sin(math.pi * b["p"])
                if b["p"] >= 1.0:
                    b.update(state="perch", x=px, y=py, timer=random.uniform(1, 4), flip=random.random() < 0.5)

        self.prints = [pr for pr in self.prints if t - pr[2] < 40]

    # ---- drawing ----
    def _blit(self, p, rec, x, y, flip, alpha):
        pm, ax, ay = rec
        p.save()
        p.setOpacity(alpha)
        p.translate(x, y)
        if flip:
            p.scale(-1, 1)
        p.drawPixmap(QPointF(-ax, -ay), pm)
        p.restore()

    def draw(self, p, fade):
        ov, s, t = self.ov, self.s, self.ov.t
        # footprints, fading over ~40 s
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, born, kind, _ in self.prints:
            a = max(0.0, 1 - (t - born) / 40.0)
            p.setOpacity(fade * a * 0.8)
            p.setBrush(QColor(96, 108, 150, 120))
            if kind == "rabbit":
                p.drawEllipse(QPointF(x - 3 * s, y), 2.3 * s, 1.2 * s)
                p.drawEllipse(QPointF(x + 3 * s, y), 2.3 * s, 1.2 * s)
                p.drawEllipse(QPointF(x, y + 2.5 * s), 1.4 * s, 0.9 * s)
            elif kind == "fox":
                p.drawEllipse(QPointF(x, y), 1.8 * s, 1.1 * s)
            else:
                p.drawEllipse(QPointF(x - 2.5 * s, y), 1.6 * s, 1.0 * s)
                p.drawEllipse(QPointF(x + 2.5 * s, y), 1.6 * s, 1.0 * s)
        p.setOpacity(fade)

        dr = self.deer
        if dr is not None and dr["alpha"] > 0:
            if dr["state"] == "leap":
                q = dr["q"]
                pose = "leap" if 0.12 < q < 0.88 else "alert"
                y = dr["y"] - 26 * s * 4 * q * (1 - q)
            else:
                pose = "graze" if dr["state"] == "graze" else "alert"
                y = dr["y"] + (math.sin(t * 6) * 0.6 * s if dr["state"] == "walk_off" else 0)
            self._blit(p, self.deer_pm[pose], dr["x"], y, dr["dir"] < 0, fade * max(0.0, min(1.0, dr["alpha"])))

        f = self.fox
        if f is not None:
            if f["state"] == "run":
                pose = "run" if int(f["step"] / 0.09) % 2 == 0 else "b"
            elif f["state"] == "walk":
                pose = "a" if int(f["step"] / 0.17) % 2 == 0 else "b"
            else:
                pose = "stand"
            bob = -abs(math.sin(f["step"] * 18)) * 1.5 * s if f["state"] in ("walk", "run") else 0.0
            sniff = 2.0 * s if f["state"] == "sniff" and int(t * 3) % 2 == 0 else 0.0
            fy = self.fox_y(f["x"]) + bob + sniff
            self._blit(p, self.fox_pm[pose], f["x"], fy, f["dir"] < 0, fade)

        r = self.rabbit
        if r is not None:
            y = self.rabbit_y(r["x"])
            if r["state"] == "hop":
                q = r["q"]
                pose = "crouch" if q < 0.12 or q > 0.88 else "hop"
                y -= (19 if r["flee"] else 13) * s * 4 * q * (1 - q)
            else:
                pose = "sit" if r["state"] in ("sit", "alert") else "crouch"
            self._blit(p, self.rab[pose], r["x"], y, r["dir"] < 0, fade)

        for b in self.birds:
            if b["state"] == "gone":
                continue
            if b["state"] == "perch":
                pose = "perch"
                y = b["y"] - (2.5 * s if b["bob"] > 0 else 0)
            else:
                pose = "up" if int(t / 0.07) % 2 == 0 else "down"
                y = b["y"]
            self._blit(p, self.bird_pm[pose], b["x"], y, b["flip"], fade)
        p.setOpacity(fade)
