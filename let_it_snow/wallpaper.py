"""
The winter wallpaper that goes with Let It Snow, in four times of day
(dawn, day, dusk, night).

It's painted from code (no downloaded images). The shapes are identical in
every version and only the light changes, so the snow app knows exactly where
the sun or moon, the cabin's windows and chimney, the trees, the fence and the
ground are, and can bring them (and the wildlife) to life on top.

Also handles backing up your current wallpaper and restoring it.
"""
from __future__ import annotations

import ctypes
import datetime
import json
import math
import os
import random
import shutil
import time
import winreg

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QColor, QImage, QLinearGradient, QPainter, QPainterPath,
                         QPen, QPolygonF, QRadialGradient)

BASE_W, BASE_H = 1920, 1080
PHASE_NAMES = ("dawn", "day", "dusk", "night")

# Colours for each time of day. Everything else in the scene stays the same.
PHASES = {
    "night": dict(
        sky=[(0, (6, 10, 30)), (0.45, (16, 26, 66)), (0.8, (42, 54, 112)), (1, (78, 80, 140))],
        stars=1.0, aurora=0.0, body="moon", body_pos=(1610, 170, 56),
        far=[(0, (196, 208, 240)), (0.18, (130, 146, 196)), (0.5, (66, 80, 132)), (1, (34, 46, 90))],
        near=[(0, (176, 190, 230)), (0.2, (104, 120, 176)), (0.55, (52, 66, 116)), (1, (28, 40, 80))],
        mist=(150, 165, 215, 55), back=[(0, (168, 184, 222)), (1, (104, 122, 170))], back_pine=(24, 38, 72),
        front=[(0, (176, 192, 230)), (0.45, (128, 146, 196)), (1, (84, 100, 156))], sheen=(245, 250, 255, 120),
        drift=[(0, (168, 184, 226)), (1, (110, 126, 180))], pine=(14, 26, 48), mid_pine=(20, 34, 62),
        snow=(232, 240, 255), lit=1.0, vignette=120, left=120, prints=(140, 158, 205, 110)),
    "dawn": dict(
        sky=[(0, (34, 44, 104)), (0.45, (110, 96, 160)), (0.78, (236, 150, 150)), (1, (255, 196, 150))],
        stars=0.25, aurora=0.0, body="sun", body_pos=(1480, 610, 46),
        far=[(0, (255, 214, 214)), (0.2, (196, 160, 196)), (0.55, (110, 100, 156)), (1, (66, 66, 120))],
        near=[(0, (240, 200, 212)), (0.22, (160, 140, 184)), (0.6, (88, 86, 144)), (1, (56, 60, 112))],
        mist=(255, 196, 196, 60), back=[(0, (230, 210, 228)), (1, (166, 154, 200))], back_pine=(56, 58, 100),
        front=[(0, (242, 228, 238)), (0.45, (204, 192, 222)), (1, (146, 144, 194))], sheen=(255, 242, 240, 150),
        drift=[(0, (238, 224, 238)), (1, (176, 168, 210))], pine=(26, 40, 66), mid_pine=(36, 50, 80),
        snow=(255, 242, 248), lit=0.55, vignette=70, left=110, prints=(170, 150, 196, 110)),
    "day": dict(
        sky=[(0, (52, 114, 204)), (0.5, (118, 176, 236)), (0.85, (188, 218, 246)), (1, (222, 236, 250))],
        stars=0.0, aurora=0.0, body="sun", body_pos=(1610, 170, 48),
        far=[(0, (255, 255, 255)), (0.2, (214, 226, 244)), (0.55, (152, 172, 208)), (1, (106, 126, 172))],
        near=[(0, (248, 251, 255)), (0.22, (198, 212, 236)), (0.6, (128, 148, 190)), (1, (88, 108, 152))],
        mist=(232, 242, 255, 70), back=[(0, (238, 244, 253)), (1, (192, 206, 234))], back_pine=(44, 74, 84),
        front=[(0, (248, 251, 255)), (0.45, (218, 228, 246)), (1, (172, 190, 224))], sheen=(255, 255, 255, 170),
        drift=[(0, (242, 247, 255)), (1, (198, 212, 238))], pine=(24, 56, 60), mid_pine=(32, 66, 70),
        snow=(255, 255, 255), lit=0.0, vignette=40, left=130, prints=(150, 170, 210, 120)),
    "dusk": dict(
        sky=[(0, (22, 26, 74)), (0.45, (86, 64, 130)), (0.78, (222, 118, 96)), (1, (255, 170, 96))],
        stars=0.4, aurora=0.0, body="sun", body_pos=(1480, 614, 52),
        far=[(0, (255, 192, 162)), (0.2, (176, 132, 170)), (0.55, (88, 80, 132)), (1, (48, 50, 98))],
        near=[(0, (232, 172, 170)), (0.22, (144, 112, 160)), (0.6, (72, 70, 126)), (1, (44, 48, 96))],
        mist=(255, 164, 140, 55), back=[(0, (212, 182, 208)), (1, (142, 130, 182))], back_pine=(42, 42, 82),
        front=[(0, (228, 202, 222)), (0.45, (174, 162, 206)), (1, (112, 112, 170))], sheen=(255, 222, 200, 140),
        drift=[(0, (222, 198, 224)), (1, (146, 136, 192))], pine=(20, 28, 56), mid_pine=(28, 36, 66),
        snow=(252, 234, 242), lit=1.0, vignette=100, left=120, prints=(150, 130, 180, 110)),
}


# ----------------------------------------------------------------------------
# Painting helpers (all in a 1920x1080 design space, scaled to the screen)
# ----------------------------------------------------------------------------
def ridge(rng, y, amp, levels=9, rough=0.55):
    """Mountain silhouette by midpoint displacement."""
    pts = [y + rng.uniform(-amp, amp) * 0.4, y + rng.uniform(-amp, amp) * 0.4]
    d = amp
    for _ in range(levels):
        new = []
        for a, b in zip(pts, pts[1:]):
            new += [a, (a + b) / 2 + rng.uniform(-d, d)]
        new.append(pts[-1])
        pts = new
        d *= rough
    step = BASE_W / (len(pts) - 1)
    return [QPointF(i * step, v) for i, v in enumerate(pts)]


def hill_y(x, base, waves):
    return base + sum(a * math.sin(x * f + ph) for a, f, ph in waves)


FRONT = [(20, 0.0036, 2.1), (9, 0.012, 0.7)]
DRIFT = [(16, 0.004, 0.3), (8, 0.013, 1.9)]


def front_y(x):
    return hill_y(x, 846, FRONT)


def drift_y(x):
    return hill_y(x, 968, DRIFT)


def fill_down(p, pts, brush):
    poly = QPolygonF(pts + [QPointF(BASE_W, BASE_H), QPointF(0, BASE_H)])
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(brush)
    p.drawPolygon(poly)


def vgrad(y0, y1, *stops):
    g = QLinearGradient(0, y0, 0, y1)
    for pos, col in stops:
        g.setColorAt(pos, QColor(*col))
    return g


def radial(cx, cy, r, *stops):
    g = QRadialGradient(QPointF(cx, cy), r)
    for pos, col in stops:
        g.setColorAt(pos, QColor(*col))
    return g


def pine(p, x, base, h, body, snow_alpha=230, trunk=(48, 34, 30), snow=(232, 240, 255)):
    tiers = 6
    trunk_h = h * 0.07
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(*trunk))
    p.drawRect(QRectF(x - h * 0.025, base - trunk_h - 2, h * 0.05, trunk_h + 2))
    top = base - h
    usable = h - trunk_h
    for i in range(tiers):
        y_top = top + usable * (i / tiers) * 0.88
        y_bot = top + usable * min(1.0, (i + 1.35) / tiers)
        w = h * 0.46 * min(1.0, (i + 1.4) / tiers)
        p.setBrush(QColor(*body))
        p.drawPolygon(QPolygonF([QPointF(x, y_top), QPointF(x + w / 2, y_bot), QPointF(x - w / 2, y_bot)]))
        th = y_bot - y_top
        s = QPainterPath()
        s.moveTo(x - w / 2 * 0.98, y_bot - 0.5)
        s.quadTo(x - w * 0.18, y_bot - th * 0.42, x, y_bot - th * 0.30)
        s.quadTo(x + w * 0.18, y_bot - th * 0.42, x + w / 2 * 0.98, y_bot - 0.5)
        s.quadTo(x, y_bot - th * 0.12, x - w / 2 * 0.98, y_bot - 0.5)
        p.setBrush(QColor(*snow, snow_alpha))
        p.drawPath(s)
    p.setBrush(QColor(*snow, snow_alpha))
    p.drawPolygon(QPolygonF([QPointF(x, top - 1), QPointF(x + h * 0.035, top + h * 0.07),
                             QPointF(x - h * 0.035, top + h * 0.07)]))


def crest_line(p, pts, col, width):
    path = QPainterPath(pts[0])
    for pt in pts[1:]:
        path.lineTo(pt)
    p.setPen(QPen(QColor(*col), width))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(path)
    p.setPen(Qt.PenStyle.NoPen)


# ----------------------------------------------------------------------------
# The scene
# ----------------------------------------------------------------------------
def paint_scene(p: QPainter, phase="night"):
    P = PHASES[phase]
    rng = random.Random(1225)   # same random calls in every phase -> same shapes
    layout = {"trees": [], "stars": [], "phase": phase}

    # sky
    p.fillRect(QRectF(0, 0, BASE_W, BASE_H), vgrad(0, 760, *P["sky"]))
    # stars
    p.setPen(Qt.PenStyle.NoPen)
    for _ in range(420):
        x, y = rng.uniform(0, BASE_W), rng.uniform(0, 620)
        a = int(rng.uniform(60, 230) * (1 - y / 760) * P["stars"])
        r = rng.choice((0.6, 0.8, 1.0, 1.2, 1.5))
        if a > 0:
            p.setBrush(QColor(235, 240, 255, a))
            p.drawEllipse(QPointF(x, y), r, r)
    for _ in range(40):                       # bright stars the app makes twinkle
        x, y = rng.uniform(520, BASE_W - 30), rng.uniform(20, 480)
        layout["stars"].append([round(x, 1), round(y, 1)])
        if P["stars"] > 0:
            p.setBrush(radial(x, y, 6, (0, (255, 255, 255, int(230 * P["stars"]))), (1, (200, 220, 255, 0))))
            p.drawEllipse(QPointF(x, y), 6, 6)

    # northern lights: soft vertical curtains along wavy ribbons
    for ribbon, (base, amp, col, alpha) in enumerate(((300, 70, (90, 255, 190), 70),
                                                      (250, 55, (120, 230, 255), 46),
                                                      (340, 45, (170, 120, 255), 38))):
        ph = rng.uniform(0, 6.28)
        if P["aurora"] <= 0:
            continue
        for xi in range(380, BASE_W + 20, 3):
            x = float(xi)
            yb = base + amp * math.sin(x * 0.0042 + ph) + amp * 0.4 * math.sin(x * 0.011 + ph * 2)
            env = max(0.0, min(1.0, (x - 380) / 420)) * (0.55 + 0.45 * math.sin(x * 0.003 + ribbon))
            hgt = 120 + 90 * (0.5 + 0.5 * math.sin(x * 0.007 + ph))
            g = QLinearGradient(0, yb - hgt, 0, yb + 12)
            g.setColorAt(0, QColor(*col, 0))
            g.setColorAt(0.75, QColor(*col, int(alpha * env * P["aurora"])))
            g.setColorAt(1, QColor(*col, 0))
            p.setPen(QPen(g, 3.2))
            p.drawLine(QPointF(x, yb - hgt), QPointF(x, yb + 12))
    p.setPen(Qt.PenStyle.NoPen)

    # sun or moon (drawn before the mountains, so a low sun sits behind them)
    mx, my, mr = P["body_pos"]
    layout["moon"] = [mx, my, mr]
    layout["body"] = P["body"]
    if P["body"] == "moon":
        p.setBrush(radial(mx, my, 330, (0, (210, 220, 255, 60)), (0.35, (160, 180, 255, 22)), (1, (120, 140, 220, 0))))
        p.drawEllipse(QPointF(mx, my), 330, 330)
        p.setBrush(radial(mx - 18, my - 20, mr * 1.3, (0, (255, 253, 240)), (0.7, (240, 238, 225)),
                          (1, (205, 208, 210))))
        p.drawEllipse(QPointF(mx, my), mr, mr)
        for cx, cy, cr in ((-14, 8, 11), (16, -14, 7), (20, 18, 9), (-22, -22, 5), (2, 30, 5)):
            p.setBrush(QColor(190, 192, 200, 70))
            p.drawEllipse(QPointF(mx + cx, my + cy), cr, cr)
    else:
        low = my > 400
        glow = (255, 170, 110) if low else (255, 248, 220)
        core = ((255, 236, 190), (255, 170, 100)) if low else ((255, 255, 250), (255, 240, 190))
        p.setBrush(radial(mx, my, 420, (0, (*glow, 120)), (0.3, (*glow, 45)), (1, (*glow, 0))))
        p.drawEllipse(QPointF(mx, my), 420, 420)
        p.setBrush(radial(mx, my, mr, (0, (*core[0], 255)), (0.85, (*core[1], 255)), (1, (*core[1], 0))))
        p.drawEllipse(QPointF(mx, my), mr, mr)

    # mountains: far, then near
    far = ridge(rng, 560, 170)
    top = min(pt.y() for pt in far)
    fill_down(p, far, vgrad(top, top + 240, *P["far"]))
    near = ridge(rng, 650, 120)
    top = min(pt.y() for pt in near)
    fill_down(p, near, vgrad(top, top + 180, *P["near"]))
    mc = P["mist"]
    p.fillRect(QRectF(0, 620, BASE_W, 160), vgrad(620, 780, (0, (*mc[:3], 0)), (0.6, mc), (1, (*mc[:3], 0))))

    # distant forest on the back hill
    back = [(26, 0.0031, 1.2), (14, 0.009, 0.4)]
    back_pts = [QPointF(x, hill_y(x, 742, back)) for x in range(0, BASE_W + 8, 8)]
    fill_down(p, back_pts, vgrad(700, 860, *P["back"]))
    for _ in range(230):
        x = rng.uniform(0, BASE_W)
        h = rng.uniform(22, 50)
        pine(p, x, hill_y(x, 742, back) + 6, h, P["back_pine"], snow_alpha=110, trunk=P["back_pine"],
             snow=P["snow"])

    # main snowy hill where the cabin sits
    front_pts = [QPointF(x, front_y(x)) for x in range(0, BASE_W + 6, 6)]
    fill_down(p, front_pts, vgrad(800, 1080, *P["front"]))
    crest_line(p, front_pts, P["sheen"], 2.0)
    # the northern lights' soft green-violet glow on the snow (the lights themselves move, in the app)
    glow = {"night": 1.0, "dusk": 0.3}.get(phase, 0.0)
    if glow > 0:
        for (cx_, col, a) in ((1180, (90, 255, 190), 40), (1500, (190, 120, 255), 30)):
            p.save()
            p.translate(cx_, front_y(cx_) + 70)
            p.scale(4.0, 1.0)
            p.setBrush(radial(0, 0, 110, (0, (*col, int(a * glow))), (1, (*col, 0))))
            p.drawEllipse(QPointF(0, 0), 110, 110)
            p.restore()

    # mid-size pines behind the cabin
    for x, h in ((980, 150), (1035, 120), (1405, 170), (1460, 130), (905, 110), (700, 140), (760, 105)):
        pine(p, x, front_y(x) + 8, h, P["mid_pine"], snow_alpha=200, snow=P["snow"])
        layout["trees"].append([x, round(front_y(x) + 8, 1), h])

    # --- the cabin ---
    lit = P["lit"]
    cx = 1215.0
    ground = front_y(cx) + 4
    W2, wall_h = 125.0, 108.0
    roof_base, roof_top = ground - wall_h + 6, ground - wall_h - 96
    layout["cabin"] = [cx - W2 - 28, roof_top, cx + W2 + 28, ground]
    if lit > 0:
        for wx in (cx - 70, cx + 70):       # window light spilling onto the snow
            p.setBrush(radial(wx, ground + 26, 120, (0, (255, 190, 110, int(95 * lit))), (1, (255, 170, 90, 0))))
            p.drawEllipse(QPointF(wx, ground + 26), 150, 46)
    p.setBrush(QColor(30, 40, 80, 70))
    p.drawEllipse(QPointF(cx + 10, ground + 4), W2 + 40, 12)
    day_boost = 1.25 if phase == "day" else 1.0
    p.setBrush(vgrad(ground - wall_h, ground, (0, tuple(min(255, int(c * day_boost)) for c in (104, 66, 44))),
                     (1, (64, 40, 30))))
    p.drawRect(QRectF(cx - W2, ground - wall_h, 2 * W2, wall_h))
    p.setPen(QPen(QColor(44, 28, 22, 160), 1.6))
    y = ground - wall_h + 12
    while y < ground:
        p.drawLine(QPointF(cx - W2, y), QPointF(cx + W2, y))
        y += 13
    p.setPen(Qt.PenStyle.NoPen)
    for sx in (cx - W2 - 4, cx + W2 - 4):
        y = ground - wall_h + 6
        while y < ground - 4:
            p.setBrush(QColor(140, 96, 64))
            p.drawEllipse(QPointF(sx + 4, y), 5, 5)
            y += 13
    ch_x, ch_w = cx + 62, 30.0
    p.setBrush(vgrad(roof_top + 10, roof_base, (0, (110, 104, 112)), (1, (70, 66, 74))))
    p.drawRect(QRectF(ch_x, roof_top + 18, ch_w, 70))
    p.setBrush(QColor(*P["snow"]))
    p.drawRoundedRect(QRectF(ch_x - 4, roof_top + 12, ch_w + 8, 9), 4, 4)
    layout["chimney"] = [ch_x + ch_w / 2, roof_top + 12]
    p.setBrush(QColor(58, 40, 36))
    p.drawPolygon(QPolygonF([QPointF(cx, roof_top), QPointF(cx + W2 + 28, roof_base), QPointF(cx - W2 - 28, roof_base)]))
    snow = QPainterPath(QPointF(cx, roof_top - 9))
    snow.lineTo(cx + W2 + 34, roof_base - 4)
    x = cx + W2 + 34
    while x > cx - W2 - 34:
        nx = max(cx - W2 - 34, x - 22)
        snow.quadTo(QPointF((x + nx) / 2, roof_base + 10 + rng.uniform(-2, 4)), QPointF(nx, roof_base + 2))
        x = nx
    snow.closeSubpath()
    p.setBrush(vgrad(roof_top, roof_base + 10, (0, (255, 255, 255)), (1, P["front"][1][1])))
    p.drawPath(snow)
    p.setBrush(QColor(220, 235, 255, 200))
    for k in range(14):
        ix = cx - W2 - 20 + k * 19 + rng.uniform(-3, 3)
        il = rng.uniform(5, 16)
        p.drawPolygon(QPolygonF([QPointF(ix - 2.2, roof_base + 6), QPointF(ix + 2.2, roof_base + 6),
                                 QPointF(ix, roof_base + 6 + il)]))
    layout["eaves"] = [[round(cx - W2 - 18 + k * (2 * W2 + 36) / 12, 1), roof_base + 9] for k in range(13)]
    layout["windows"] = []
    for wx in (cx - 70, cx + 70):
        r = QRectF(wx - 22, ground - 84, 44, 40)
        if lit > 0:
            p.setBrush(radial(wx, ground - 64, 70, (0, (255, 190, 100, int(110 * lit))), (1, (255, 160, 80, 0))))
            p.drawEllipse(QPointF(wx, ground - 64), 70, 60)
        p.setBrush(QColor(40, 26, 20))
        p.drawRect(r.adjusted(-4, -4, 4, 4))
        if lit > 0:
            p.setBrush(vgrad(r.top(), r.bottom(), (0, (255, 214, 140)), (1, (255, 150, 60))))
        else:   # daytime: glass reflecting the sky
            p.setBrush(vgrad(r.top(), r.bottom(), (0, (190, 214, 240)), (1, (92, 118, 160))))
        p.drawRect(r)
        p.setBrush(QColor(60, 36, 26))
        p.drawRect(QRectF(wx - 1.5, r.top(), 3, r.height()))
        p.drawRect(QRectF(r.left(), r.center().y() - 1.5, r.width(), 3))
        p.setBrush(QColor(*P["snow"]))
        p.drawRoundedRect(QRectF(r.left() - 6, r.bottom() + 3, r.width() + 12, 6), 3, 3)
        layout["windows"].append([r.left(), r.top(), r.width(), r.height()])
    p.setBrush(vgrad(ground - 76, ground, (0, (84, 52, 36)), (1, (58, 36, 26))))
    p.drawRoundedRect(QRectF(cx - 20, ground - 76, 40, 76), 4, 4)
    p.setBrush(QColor(230, 190, 90))
    p.drawEllipse(QPointF(cx + 12, ground - 38), 2.4, 2.4)
    p.setPen(QPen(QColor(40, 120, 60), 4))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(cx, ground - 56), 9, 9)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(210, 30, 40))
    p.drawEllipse(QPointF(cx, ground - 46), 3, 3)
    p.setBrush(QColor(*P["prints"]))
    for k in range(14):
        fx = cx - 6 - k * 26 + (7 if k % 2 else -7)
        fy = ground + 12 + k * 12
        p.drawEllipse(QPointF(fx, fy), 5.5 + k * 0.25, 3 + k * 0.12)
    # fence (the robins perch on the posts)
    layout["fence"] = []
    for k in range(6):
        fx = cx + W2 + 70 + k * 34
        fy = front_y(fx) + 6
        p.setBrush(QColor(78, 54, 40))
        p.drawRect(QRectF(fx - 3, fy - 40, 6, 40))
        p.setBrush(QColor(*P["snow"]))
        p.drawRoundedRect(QRectF(fx - 5, fy - 44, 10, 6), 3, 3)
        layout["fence"].append([fx, round(fy - 44, 1)])
    for yy in (24, 12):
        pts = [QPointF(cx + W2 + 70 + k * 34, front_y(cx + W2 + 70 + k * 34) + 6 - yy) for k in range(6)]
        for a, b in zip(pts, pts[1:]):
            p.setPen(QPen(QColor(78, 54, 40), 3))
            p.drawLine(a, b)
    p.setPen(Qt.PenStyle.NoPen)

    # big foreground pines (right side; the left stays calm for your icons)
    for x, h in ((1620, 360), (1745, 450), (1880, 330), (620, 270), (545, 190)):
        base = front_y(x) + 60 + (h - 270) * 0.25
        pine(p, x, base, h, P["pine"], snow_alpha=245, snow=P["snow"])
        layout["trees"].append([x, round(base, 1), h])

    # front snowdrift, vignette, and a little shade behind your icons
    drift = [QPointF(x, drift_y(x)) for x in range(0, BASE_W + 6, 6)]
    fill_down(p, drift, vgrad(940, 1080, *P["drift"]))
    crest_line(p, drift, (*P["snow"], 110), 1.6)
    p.fillRect(QRectF(0, 0, BASE_W, BASE_H), radial(BASE_W * 0.6, BASE_H * 0.45, 1250,
                                                    (0.55, (0, 0, 0, 0)), (1, (0, 0, 20, P["vignette"]))))
    g = QLinearGradient(0, 0, 600, 0)
    g.setColorAt(0, QColor(4, 8, 30, P["left"]))
    g.setColorAt(1, QColor(4, 8, 30, 0))
    p.fillRect(QRectF(0, 0, 600, BASE_H), g)

    # ground lines the wildlife walks on
    layout["front_y"] = [round(front_y(x), 1) for x in range(0, BASE_W + 16, 16)]
    layout["drift_y"] = [round(drift_y(x), 1) for x in range(0, BASE_W + 16, 16)]
    return layout


def generate(path: str, width: int, height: int, phase: str = "night") -> dict:
    img = QImage(width, height, QImage.Format.Format_RGB32)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(width / BASE_W, height / BASE_H)
    layout = paint_scene(p, phase)
    p.end()
    img.save(path, "PNG")
    layout["size"] = [BASE_W, BASE_H]
    with open(os.path.splitext(path)[0] + ".json", "w", encoding="utf-8") as f:
        json.dump(layout, f)
    return layout


def load_layout(path: str):
    try:
        with open(os.path.splitext(path)[0] + ".json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


# ----------------------------------------------------------------------------
# Sunrise / sunset (NOAA approximation, no internet needed)
# ----------------------------------------------------------------------------
def default_location():
    """A rough location from the computer's time zone (lat, lon)."""
    tz = -time.timezone / 3600 if not time.localtime().tm_isdst else -time.altzone / 3600
    if abs(tz - 5.5) < 0.01:
        return 28.61, 77.21          # India Standard Time -> New Delhi
    return 40.0, tz * 15.0


def sun_times(date: datetime.date, lat: float, lon: float):
    """Local sunrise and sunset as minutes after midnight."""
    tz_min = (-time.altzone if time.localtime().tm_isdst else -time.timezone) / 60
    g = 2 * math.pi / 365 * (date.timetuple().tm_yday - 1)
    eq = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                   - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    decl = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g) - 0.006758 * math.cos(2 * g)
            + 0.000907 * math.sin(2 * g) - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))
    la = math.radians(lat)
    cos_ha = math.cos(math.radians(90.833)) / (math.cos(la) * math.cos(decl)) - math.tan(la) * math.tan(decl)
    ha = math.degrees(math.acos(max(-1.0, min(1.0, cos_ha))))
    sunrise = 720 - 4 * (lon + ha) - eq + tz_min
    sunset = 720 - 4 * (lon - ha) - eq + tz_min
    return sunrise, sunset


def phase_at(now: datetime.datetime, lat: float, lon: float) -> str:
    sr, ss = sun_times(now.date(), lat, lon)
    m = now.hour * 60 + now.minute
    if sr - 45 <= m < sr + 45:
        return "dawn"
    if sr + 45 <= m < ss - 45:
        return "day"
    if ss - 45 <= m < ss + 45:
        return "dusk"
    return "night"


# ----------------------------------------------------------------------------
# Setting / restoring the Windows wallpaper
# ----------------------------------------------------------------------------
SPI_SETDESKWALLPAPER = 20
SPI_GETDESKWALLPAPER = 0x73
SPIF_UPDATE = 0x01 | 0x02
DESKTOP_KEY = r"Control Panel\Desktop"
_user32 = ctypes.WinDLL("user32", use_last_error=True)
_user32.SystemParametersInfoW.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]


def current_wallpaper() -> str:
    buf = ctypes.create_unicode_buffer(1024)
    _user32.SystemParametersInfoW(SPI_GETDESKWALLPAPER, 1024, buf, 0)
    return buf.value


def _read_desktop(name, default=""):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, DESKTOP_KEY) as k:
            return str(winreg.QueryValueEx(k, name)[0])
    except OSError:
        return default


def _apply(path, style="10", tile="0"):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, DESKTOP_KEY, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, "WallpaperStyle", 0, winreg.REG_SZ, style)
        winreg.SetValueEx(k, "TileWallpaper", 0, winreg.REG_SZ, tile)
    buf = ctypes.create_unicode_buffer(path)
    return bool(_user32.SystemParametersInfoW(SPI_SETDESKWALLPAPER, 0, buf, SPIF_UPDATE))


def is_ours(path: str, config_dir: str) -> bool:
    if not path:
        return False
    return os.path.normcase(os.path.dirname(os.path.abspath(path))) == os.path.normcase(os.path.abspath(config_dir)) \
        and os.path.basename(path).lower().startswith("winter_")


def backup_current(config_dir: str):
    """Save a copy of the current wallpaper (once), unless it's one of ours."""
    info_path = os.path.join(config_dir, "original_wallpaper.json")
    if os.path.exists(info_path):
        return
    cur = current_wallpaper()
    if is_ours(cur, config_dir):
        return
    copy = ""
    if cur and os.path.isfile(cur):
        ext = os.path.splitext(cur)[1] or ".jpg"
        copy = os.path.join(config_dir, "original_wallpaper" + ext)
        shutil.copy2(cur, copy)
    info = {"path": cur, "copy": copy,
            "style": _read_desktop("WallpaperStyle", "10"), "tile": _read_desktop("TileWallpaper", "0")}
    with open(info_path, "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2)


def set_winter(config_dir: str, path: str) -> bool:
    os.makedirs(config_dir, exist_ok=True)
    backup_current(config_dir)
    return _apply(path, "10", "0")


def restore_original(config_dir: str) -> bool:
    info_path = os.path.join(config_dir, "original_wallpaper.json")
    try:
        with open(info_path, "r", encoding="utf-8") as f:
            info = json.load(f)
    except Exception:
        return False
    src = info["path"] if info.get("path") and os.path.isfile(info["path"]) else info.get("copy", "")
    if not src or not os.path.isfile(src):
        return False
    ok = _apply(src, info.get("style", "10"), info.get("tile", "0"))
    if ok:
        os.remove(info_path)
    return ok
