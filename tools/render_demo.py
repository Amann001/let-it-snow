"""
Render the 30-second Let It Snow demo video (1920x1080, 60 fps, real time).

The real app code runs with a virtual clock (exactly 1/60 s per frame), a
scripted cursor and scripted keys; every frame is composited over the
wallpaper and streamed straight into ffmpeg. Nothing on the real desktop is
touched (wallpaper and cursor changes are blocked).

    python tools/render_demo.py demo            -> demo/LetItSnow_demo.mp4
    python tools/render_demo.py demo --stills 4.7,9.0,14.9   (also saves PNG stills)
"""
from __future__ import annotations

import argparse
import datetime
import math
import os
import random
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(os.path.dirname(HERE), "let_it_snow")
sys.path.insert(0, APP)

import numpy as np  # noqa: E402
from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt  # noqa: E402
from PyQt6.QtGui import QColor, QFont, QFontMetricsF, QImage, QLinearGradient, QPainter, QPen, QPixmap  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402

import imageio_ffmpeg  # noqa: E402

FPS = 60

ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--stills", default="")
ap.add_argument("--no-video", action="store_true")
ap.add_argument("--clean", action="store_true", help="raw footage: no title, captions or end card")
ap.add_argument("--phase", default="night", choices=("dawn", "day", "dusk", "night"))
ap.add_argument("--scale", type=float, default=1.0, help="1.6 renders 3072x1728 for sharp zoom-ins")
ap.add_argument("--duration", type=float, default=30.0)
ap.add_argument("--script", default="main", choices=("main", "ambient"))
ap.add_argument("--name", default="LetItSnow_demo.mp4")
args = ap.parse_args()
OUT = os.path.abspath(args.out)
os.makedirs(OUT, exist_ok=True)
STILLS = sorted(float(s) for s in args.stills.split(",") if s.strip())
DURATION = args.duration
PHASE = args.phase
SCALE = args.scale
W_OUT, H_OUT = round(1920 * SCALE), round(1080 * SCALE)

random.seed(11)
np.random.seed(11)

import snow  # noqa: E402
import aurora  # noqa: E402
import wallpaper  # noqa: E402
import icecursor  # noqa: E402


# ---------------- never touch the real desktop ----------------
def _blocked(*a, **k):
    raise RuntimeError("the demo renderer must not change the wallpaper or cursor")


snow.wallpaper._apply = _blocked
snow.wallpaper.set_winter = _blocked
snow.wallpaper.restore_original = _blocked
snow.icecursor.apply = _blocked
snow.save_settings = lambda s: None
snow.load_settings = lambda: {**snow.DEFAULTS, "village": [], "wallpaper": True, "builds": None,
                              "lights": None, "amount": "cozy", "wildlife": True}
snow.wall_path = lambda ph: os.path.join(OUT, f"wp_{ph}.png")
snow.SnowApp.wallpaper_is_ours = lambda self: True


def _fake_apply(self, regenerate=False):
    self.applied_phase = self.phase
    return True


snow.SnowApp.apply_phase_wallpaper = _fake_apply
snow.SnowOverlay.appear = lambda self: setattr(self, "fade_target", 1.0)   # render offscreen only
snow.SnowOverlay.disappear = lambda self: None
aurora.RATE = 60                                       # aurora updates every video frame

# ---------------- scripted input ----------------
cur = [0.0, 0.0]
held: set[int] = set()


class FakeCursor:
    @staticmethod
    def pos():
        return QPoint(int(round(cur[0])), int(round(cur[1])))


snow.QCursor = FakeCursor
snow.key_down = lambda vk: vk in held
ALT, SHIFT, LMB, ESC = snow.VK_MENU, snow.VK_SHIFT, snow.VK_LBUTTON, 0x1B


class VClock:
    def __init__(self):
        self.t = 0.0

    def elapsed(self):
        return self.t * 1000.0


# ---------------- build the scene ----------------
app = QApplication(sys.argv[:1])
app.setQuitOnLastWindowClosed(False)
if SCALE != 1.0:
    # same layout, more pixels: the app draws its sprites at a higher pixel density
    from PyQt6.QtGui import QScreen
    _real_dpr = app.primaryScreen().devicePixelRatio()
    _scr_geo = app.primaryScreen().geometry()
    QScreen.devicePixelRatio = lambda self: _real_dpr * (W_OUT / (_scr_geo.width() * _real_dpr))
wallpaper.generate(os.path.join(OUT, f"wp_{PHASE}.png"), W_OUT, H_OUT, PHASE)
CLOCKS = {"dawn": datetime.time(6, 50), "day": datetime.time(12, 0), "dusk": datetime.time(17, 20),
          "night": datetime.time(21, 0)}
s = snow.SnowApp(app, datetime.date(2026, 12, 20), demo=True, phase=PHASE, clock=CLOCKS[PHASE])
s.applied_phase = PHASE
for tmr in (s.hk, s.watch, s.house):
    tmr.stop()
o = s.overlay
o.timer.stop()
clock = VClock()
o.clock = clock
o.last = 0.0
o.fade = o.fade_target = 1.0
o.next_shoot = 1e9                      # shooting stars only when the script says so
o.magic.aurora.next_storm = 1e9
o.ground.h[:] = o.ground.cap * 0.62     # it's been snowing a while
o.ground.dirty = True
W, H = o.W, o.H
DPR = o.dpr
GROUND = o.ground_y
SX = o.scene["sx"]


def step(dt):
    clock.t += dt
    o.tick()


# pre-roll: let the snow, smoke and aurora settle in, and bring the animals out
cur[:] = [W + 60, 150]
for i in range(int(6 * FPS)):
    if i == 10:
        w = o.wild
        w.next_deer = w.next_rabbit = w.next_fox = 0.0
    if i == 12:
        w = o.wild
        if w.deer:
            w.deer.update(life=999, alpha=1.0)
        if w.rabbit:
            w.rabbit.update(x=470.0, dir=1, state="sit", timer=999)
        if w.fox:
            w.fox.update(x=-40.0, dir=1, timer=999)
    step(1 / FPS)
if o.wild.rabbit:                               # keep it sitting until the cursor comes by
    o.wild.rabbit.update(x=470.0, state="sit", timer=999)

# ---------------- positions in the scene ----------------
mx, my, _ = o.scene["moon"]
B = o.builder
D = o.decor
red_box = D.boxes[0]
lights_tree = min(o.scene["trees"], key=lambda t: abs(t[0] - 1405 * SX))
X_SNOWMAN = 860.0
ROLL_Y = GROUND - 38


def owl_pt(t):
    return (o.owl.x + 4, o.owl.y - 28 * o.owl.s) if o.owl else (1400, 500)


def deer_pt(t):
    d = o.wild.deer
    return (d["x"] + 10, d["y"] - 46 * SX) if d else (700, 640)


def rabbit_pt(t):
    r = o.wild.rabbit
    return (r["x"] + 6, o.wild.rabbit_y(r["x"]) - 12) if r else (480, 780)


def star_pt(t):
    sh = o.shooting
    if sh and "hx" in sh:
        return (sh["hx"] - 6, sh["hy"] + 4)
    return tuple(cur)


def head_pt(t):
    if B.stacks:
        st = B.stacks[-1]
        return (st["x"] + 2, B.stack_centers(st)[-1])
    return (X_SNOWMAN, GROUND - 120)


def body_pt(t):
    if B.stacks:
        st = B.stacks[-1]
        return (st["x"] - 4, B.stack_centers(st)[0] - 4)
    return (X_SNOWMAN, GROUND - 40)


def zigzag(tree, turns=5):
    x, base, h = tree
    top = base - h
    pts = []
    for k in range(turns + 1):
        f = 0.14 + 0.78 * k / turns
        y = top + h * f
        w = h * 0.46 * min(1.0, (f * 6 + 0.4) / 6) * 0.40
        pts.append((x + (-w if k % 2 == 0 else w), y))
    return pts


LIGHT_PTS = zigzag(lights_tree, 5)
BOX_PT = (red_box["px"] - 2, red_box["py"] - 16)


def peek_pt(t):
    r = o.peek_rect()
    return (r.center().x() - 6, r.center().y() + 4)


# ---------------- the script ----------------
# cursor keyframes: (time, target) - target may follow something that moves
KEYS = [
    (0.0, (W + 60, 150)),
    (2.5, (820, 205)),
    (3.25, (mx - 26, my + 6)),
    (3.9, (1000, 150)),
    (4.55, star_pt),
    (4.75, star_pt),
    (6.3, owl_pt),
    (7.3, owl_pt),
    (8.0, deer_pt),
    (8.85, rabbit_pt),
    (9.55, (300, ROLL_Y)),
    (11.5, (X_SNOWMAN, ROLL_Y)),
    (11.9, (1060, ROLL_Y)),
    (12.0, (1060, ROLL_Y)),
    (12.9, (X_SNOWMAN, ROLL_Y)),
    (13.35, (975, ROLL_Y)),
    (13.45, (975, ROLL_Y)),
    (14.1, (X_SNOWMAN, ROLL_Y)),
    (14.85, head_pt),
    (15.3, head_pt),
    (15.95, BOX_PT),
    (16.25, BOX_PT),
]
t0 = 16.6
for i, pt in enumerate(LIGHT_PTS):
    KEYS.append((t0 + i * 0.36, pt))
T_FINISH = t0 + (len(LIGHT_PTS) - 1) * 0.36 + 0.45      # back on the gift box to finish the string
KEYS += [
    (T_FINISH, BOX_PT),
    (T_FINISH + 0.3, BOX_PT),
    (19.75, body_pt),
    (20.4, body_pt),
    (21.35, peek_pt),
    (21.7, peek_pt),
    (23.2, (1060, 330)),
    (26.0, (700, 260)),
    (30.0, (930, 300)),
]

EVENTS = [  # (time, action, arg)
    (3.45, "star", None),
    (4.78, "click", None),
    (9.6, "down", ALT), (11.55, "up", ALT),
    (12.02, "down", ALT), (12.93, "up", ALT),
    (13.47, "down", ALT), (14.14, "up", ALT),
    (15.0, "down", ALT), (15.12, "click", None), (15.3, "up", ALT),
    (16.3, "click", None),
]
for i in range(len(LIGHT_PTS)):
    EVENTS.append((t0 + i * 0.36 + 0.02, "click", None))
EVENTS += [
    (T_FINISH + 0.12, "click", None),
    (19.8, "shift_click", None),
    (20.45, "shift_click", None),
    (21.75, "click", None),
    (22.4, "storm", None),
]
EVENTS.sort(key=lambda e: e[0])

if args.script == "ambient":     # dawn/day/dusk takes: drift across the sky, hover the sun, startle the robins
    fx, fy = o.scene["fence"][3]
    KEYS = [
        (0.0, (W * 0.82, H * 0.16)),
        (1.6, (mx - 18, my + 4)),
        (3.0, (W * 0.66, H * 0.48)),
        (4.3, (fx + 4, fy - 10)),
        (6.5, (W * 0.5, H * 0.32)),
        (DURATION, (W * 0.42, H * 0.3)),
    ]
    EVENTS = []

CAPTIONS = [  # (start, end, [segments])  segments: ("key", "Alt") or ("text", "...")
    (3.55, 6.1, [("text", "Click a shooting star to make a wish")]),
    (6.2, 9.35, [("text", "Hover the trees, the owl and the wildlife")]),
    (9.5, 15.5, [("key", "Alt"), ("text", "+ move to roll snowballs and stack a snowman")]),
    (15.65, 19.2, [("text", "Click a gift box to hang your own lights")]),
    (19.3, 21.25, [("key", "Shift"), ("text", "+ click to throw snowballs")]),
    (21.35, 24.3, [("text", "Too much snow? Call the plow")]),
    (24.4, 26.9, [("text", "It only shows on your desktop, never over your apps")]),
]


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


seg_start = {}


def resolve(target, t):
    return target(t) if callable(target) else target


def cursor_at(t):
    for k in range(len(KEYS) - 1):
        ta, tb = KEYS[k][0], KEYS[k + 1][0]
        if ta <= t < tb:
            if k not in seg_start:
                seg_start[k] = tuple(cur)
            p0 = seg_start[k]
            p1 = resolve(KEYS[k + 1][1], t)
            e = ease((t - ta) / (tb - ta))
            return (p0[0] + (p1[0] - p0[0]) * e, p0[1] + (p1[1] - p0[1]) * e)
    return resolve(KEYS[-1][1], t)


ripples = []
pending_release = []


def fire(action, arg, t):
    if action == "down":
        held.add(arg)
    elif action == "up":
        held.discard(arg)
    elif action == "click":
        held.add(LMB)
        pending_release.append(LMB)
        ripples.append((cur[0], cur[1], t))
    elif action == "shift_click":
        held.update((SHIFT, LMB))
        pending_release.extend((LMB, SHIFT))
        ripples.append((cur[0], cur[1], t))
    elif action == "star":
        o.shooting = {"x": W * 0.48, "y": H * 0.07, "dx": 0.86, "dy": 0.5, "p": 0.0}
    elif action == "storm":
        o.magic.aurora.next_storm = 0.0


# ---------------- drawing the video layers ----------------
def make_background():
    bg = QImage(os.path.join(OUT, f"wp_{PHASE}.png")).convertToFormat(QImage.Format.Format_RGB32)
    p = QPainter(bg)
    y0 = int(GROUND * DPR)
    g = QLinearGradient(0, y0, 0, H_OUT)
    g.setColorAt(0, QColor(22, 26, 46, 238))
    g.setColorAt(1, QColor(12, 14, 28, 248))
    p.fillRect(QRectF(0, y0, W_OUT, H_OUT - y0), g)              # a plain, generic taskbar
    p.fillRect(QRectF(0, y0, W_OUT, 1), QColor(255, 255, 255, 28))
    p.end()
    return bg


FONT_T = QFont("Segoe UI Semibold", 27)
FONT_K = QFont("Segoe UI Semibold", 22)
CUR_PX = round(40 * SCALE)
CUR_IMG = icecursor.draw(CUR_PX)


def draw_pill(p, segments, cx, y, alpha):
    fm_t, fm_k = QFontMetricsF(FONT_T), QFontMetricsF(FONT_K)
    gap, pad_x, h = 14.0, 30.0, 68.0
    widths = []
    for kind, txt in segments:
        widths.append(fm_k.horizontalAdvance(txt) + 34 if kind == "key" else fm_t.horizontalAdvance(txt))
    total = sum(widths) + gap * (len(widths) - 1) + 2 * pad_x
    x = cx - total / 2
    p.setOpacity(alpha)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(8, 14, 34, 175))
    p.drawRoundedRect(QRectF(x, y, total, h), h / 2, h / 2)
    p.setPen(QPen(QColor(190, 220, 255, 60), 1.2))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(x, y, total, h), h / 2, h / 2)
    x += pad_x
    for (kind, txt), wdt in zip(segments, widths):
        if kind == "key":
            r = QRectF(x, y + 13, wdt, h - 26)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(232, 240, 255))
            p.drawRoundedRect(r, 9, 9)
            p.setBrush(QColor(180, 196, 226))
            p.drawRoundedRect(QRectF(r.left(), r.bottom() - 4, r.width(), 4), 2, 2)
            p.setFont(FONT_K)
            p.setPen(QColor(20, 30, 60))
            p.drawText(r.adjusted(0, -2, 0, 0), Qt.AlignmentFlag.AlignCenter, txt)
        else:
            p.setFont(FONT_T)
            p.setPen(QColor(255, 255, 255))
            p.drawText(QRectF(x, y, wdt + 4, h), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, txt)
        x += wdt + gap
    p.setOpacity(1.0)


def fade_in_out(t, a, b, f=0.35):
    return max(0.0, min(1.0, (t - a) / f, (b - t) / f))


def draw_title(p, t):
    a = fade_in_out(t, 0.25, 3.15, 0.5)
    if a <= 0:
        return
    p.setOpacity(a)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(8, 14, 34, 150))
    p.drawRoundedRect(QRectF(70, 64, 760, 150), 28, 28)
    p.setFont(QFont("Segoe UI", 54, QFont.Weight.Bold))
    p.setPen(QColor(255, 255, 255))
    p.drawText(QRectF(112, 70, 720, 92), Qt.AlignmentFlag.AlignVCenter, "Let It Snow  ❄")
    p.setFont(QFont("Segoe UI", 23))
    p.setPen(QColor(205, 225, 255))
    p.drawText(QRectF(116, 150, 720, 50), Qt.AlignmentFlag.AlignVCenter, "A living winter desktop for Windows")
    p.setOpacity(1.0)


def draw_end(p, t):
    a = fade_in_out(t, 27.0, 31.0, 0.6)
    if a <= 0:
        return
    p.setOpacity(a * 0.55)
    p.fillRect(QRectF(0, 0, W_OUT, H_OUT), QColor(4, 8, 24))
    p.setOpacity(a)
    p.setFont(QFont("Segoe UI", 78, QFont.Weight.Bold))
    p.setPen(QColor(255, 255, 255))
    p.drawText(QRectF(0, 330, W_OUT, 130), Qt.AlignmentFlag.AlignCenter, "Let It Snow  ❄")
    p.setFont(QFont("Segoe UI", 30))
    p.setPen(QColor(210, 228, 255))
    p.drawText(QRectF(0, 470, W_OUT, 60), Qt.AlignmentFlag.AlignCenter,
               "Snow  ·  Northern lights  ·  Wildlife  ·  Build-your-own snowman")
    p.setFont(QFont("Segoe UI", 24))
    p.setPen(QColor(170, 196, 236))
    p.drawText(QRectF(0, 548, W_OUT, 50), Qt.AlignmentFlag.AlignCenter,
               "Free Windows app  ·  Built with Python, PyQt6 and NumPy")
    p.setOpacity(1.0)


def compose(bg, t):
    img = bg.copy()
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    pm = QPixmap(W_OUT, H_OUT)              # render the overlay straight at output resolution
    pm.setDevicePixelRatio(DPR)
    pm.fill(Qt.GlobalColor.transparent)
    o.render(pm)
    pm.setDevicePixelRatio(1.0)
    p.drawPixmap(0, 0, pm)
    for (rx, ry, rt) in ripples:                        # a soft ring where you click
        q = (t - rt) / 0.45
        if 0 <= q <= 1:
            p.setPen(QPen(QColor(230, 245, 255, int(210 * (1 - q))), 2.6))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(rx * DPR, ry * DPR), (8 + 34 * q) * SCALE, (8 + 34 * q) * SCALE)
    hot = 2 * CUR_PX / 32
    p.drawImage(QPointF(cur[0] * DPR - hot, cur[1] * DPR - hot), CUR_IMG)
    if args.clean:                      # raw footage for the promo edit
        p.end()
        return img
    draw_title(p, t)
    for a, b, segs in CAPTIONS:
        al = fade_in_out(t, a, b, 0.3)
        if al > 0:
            draw_pill(p, segs, W_OUT / 2, 56, al)
    draw_end(p, t)
    p.end()
    return img


# ---------------- render ----------------
bg = make_background()
ff = None
video_path = os.path.join(OUT, args.name)
if not args.no_video:
    ff = subprocess.Popen([imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                           "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W_OUT}x{H_OUT}", "-r", str(FPS),
                           "-i", "-", "-c:v", "libx264", "-preset", "faster" if args.clean else "slow",
                           "-crf", "14" if args.clean else "17",
                           "-pix_fmt", "yuv420p", "-profile:v", "high", "-movflags", "+faststart", video_path],
                          stdin=subprocess.PIPE)
frames = int(DURATION * FPS)
ev = 0
still_i = 0
for f in range(frames):
    t = f / FPS
    while pending_release:
        held.discard(pending_release.pop())
    while ev < len(EVENTS) and EVENTS[ev][0] <= t:
        fire(EVENTS[ev][1], EVENTS[ev][2], t)
        ev += 1
    cur[:] = list(cursor_at(t))
    step(1 / FPS)
    img = compose(bg, t)
    if ff:
        ptr = img.constBits()
        ptr.setsize(img.sizeInBytes())
        ff.stdin.write(bytes(ptr))
    while still_i < len(STILLS) and STILLS[still_i] <= t:
        img.save(os.path.join(OUT, f"still_{STILLS[still_i]:05.2f}.png"))
        still_i += 1
    if f % 300 == 0 or any(abs(t - x) < 0.5 / FPS for x in (11.6, 12.4, 13.0, 13.6, 14.2, 14.8, 15.4)):
        print(f"  {t:5.2f}s  cursor=({cur[0]:.0f},{cur[1]:.0f}) alt={ALT in held} "
              f"snowmen={[[round(r) for r in st['balls']] for st in B.stacks]} "
              f"loose={[(round(b['x']), round(b['r'])) for b in B.loose]} placing={len(B.placing)} "
              f"rolling={B.rolling is not None} strands={len(D.strands)} carry={D.carry is not None} "
              f"truck={'yes' if o.truck else 'no'}", flush=True)
if ff:
    ff.stdin.close()
    ff.wait()
    print("video:", video_path)
