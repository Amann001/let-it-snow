"""
A realistic, living aurora for Let It Snow.

Instead of drawing shapes, the aurora is computed as a light field over the
whole sky (with numpy, at low resolution) and smoothly upscaled, which gives
the soft glowing look of the real thing:

  * two curtains sweep diagonally across the sky: a bright main arc and a
    fainter high band
  * each curtain has a sharp, bright green lower edge that fades upward into
    teal and then purple-red, with a faint pink fringe along the bottom
  * folds (where a curtain bends) glow brighter, fine vertical rays shimmer
    sideways, and pulses of brightness travel along the curtains
  * every minute or two there's a short outburst: the aurora flares and
    dances faster for a few seconds, then calms down again
  * it stays dimmer over the left of the screen, where desktop icons live

The field is recomputed 12 times a second into a cached image; each frame
just places that image.
"""
from __future__ import annotations

import math
import random

import numpy as np
from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QImage, QPainter, QPixmap

NX, NY = 240, 112                 # resolution of the light field (smoothly upscaled)
MARGIN = 24                       # the image overhangs the screen so parallax never shows an edge
RATE = 10                         # light field updates per second (it drifts slowly)
SKY_BOTTOM = 590                  # in 1920x1080 design units: just below the mountain tops
TWO_PI = 2 * math.pi

GREEN = np.array([96, 255, 168], np.float32)
TEAL = np.array([70, 220, 210], np.float32)
VIOLET = np.array([176, 86, 220], np.float32)
PINK = np.array([255, 96, 176], np.float32)

# v is 0 at the top of the sky and 1 at the mountains
BANDS = [
    # main arc, rising to the right
    dict(v0=0.60, a1=0.10, f1=0.55, w1=0.050, a2=0.040, f2=1.7, w2=0.090, tilt=-0.20,
         h0=0.36, f3=1.1, w3=0.07, f4=1.3, w4=0.22, gain=1.00, rays=0.80, ray_speed=0.010, seed=1),
    # high, fainter band
    dict(v0=0.33, a1=0.08, f1=0.80, w1=0.065, a2=0.030, f2=2.3, w2=0.120, tilt=0.14,
         h0=0.28, f3=1.6, w3=0.05, f4=1.8, w4=0.30, gain=0.62, rays=0.65, ray_speed=-0.008, seed=2),
]


def smooth_noise(n, width, seed):
    rng = np.random.default_rng(seed)
    half = int(math.ceil(3 * width))
    x = rng.standard_normal(n + 2 * half)
    k = np.exp(-0.5 * (np.arange(-half, half + 1) / width) ** 2)
    y = np.convolve(x, k / k.sum(), mode="valid")[:n]
    y = (y - y.min()) / (y.max() - y.min() + 1e-6)
    return y.astype(np.float32)


class Aurora:
    def __init__(self, ov):
        self.ov = ov
        self.key = None
        self.t = random.uniform(0, 500)       # aurora's own clock (runs faster during an outburst)
        self.storm = 0.0
        self.storm_target = 0.0
        self.next_storm = random.uniform(40, 90)
        self.storm_left = 0.0
        self.cache = None
        self.cache_t = -1.0
        u = np.linspace(0, 1, NX, dtype=np.float32)
        self.u = u[None, :]
        self.v = np.linspace(0, 1, NY, dtype=np.float32)[:, None]
        # dimmer over the icons on the left, and fading off the far edges
        s = np.clip((u - 0.10) / 0.30, 0, 1)
        self.env = (0.28 + 0.72 * s * s * (3 - 2 * s))[None, :] * np.clip((1.02 - u) / 0.06, 0, 1)[None, :]
        self.noise = [smooth_noise(4096, 3.0, b["seed"]) for b in BANDS]
        self.fine = smooth_noise(4096, 1.2, 9)
        self.buf = np.zeros((NY, NX, 4), np.uint8)
        # fade out smoothly towards the mountains, so there's no line where the sky area ends
        f = np.clip((1.0 - self.v) / 0.16, 0, 1)
        self.vfade = (f * f * (3 - 2 * f)).astype(np.float32)
        self.idx = np.arange(4096, dtype=np.float32)

    # ---------------- time ----------------
    def update(self, dt):
        # occasional outburst: brighter and livelier for a few seconds
        if self.storm_left > 0:
            self.storm_left -= dt
            if self.storm_left <= 0:
                self.storm_target = 0.0
        else:
            self.next_storm -= dt
            if self.next_storm <= 0:
                self.storm_target = 1.0
                self.storm_left = random.uniform(7, 12)
                self.next_storm = random.uniform(70, 150)
        k = min(1.0, dt * (0.9 if self.storm_target > self.storm else 0.35))
        self.storm += (self.storm_target - self.storm) * k
        self.t += dt * (1.0 + 2.2 * self.storm)

    # ---------------- the light field ----------------
    def _field(self, strength):
        """Light intensities for three colour components (green base, coloured tops, pink fringe)."""
        t, u, v = self.t, self.u, self.v
        mix = 0.5 + 0.5 * math.sin(t * TWO_PI / 95)        # tops drift between violet and teal
        top_col = VIOLET * (0.55 + 0.45 * mix) + TEAL * (0.45 - 0.45 * mix)
        G = np.zeros((NY, NX), np.float32)
        P = np.zeros((NY, NX), np.float32)
        Fr = np.zeros((NY, NX), np.float32)
        idx = self.idx
        boost = 1.0 + 0.8 * self.storm
        for b, noise in zip(BANDS, self.noise):
            # per-column shape of this curtain (all 1 x NX: cheap)
            edge = (b["v0"] + b["a1"] * np.sin(TWO_PI * b["f1"] * u + b["w1"] * t * 6 + b["seed"])
                    + b["a2"] * np.sin(TWO_PI * b["f2"] * u - b["w2"] * t * 6 + 2 * b["seed"])
                    + b["tilt"] * (u - 0.5))
            height = b["h0"] * (0.62 + 0.38 * np.sin(TWO_PI * b["f3"] * u + b["w3"] * t * 6 + b["seed"]))
            slope = np.abs(np.gradient(edge[0])) * NX
            fold = 1.0 + 0.55 * np.clip(slope / 1.2, 0, 1)[None, :]
            pulse = 0.32 + 0.68 * (0.5 + 0.5 * np.sin(TWO_PI * b["f4"] * u - b["w4"] * t * 4 + b["seed"]))
            pos = (u[0] * 1400 + t * b["ray_speed"] * 1400 + b["seed"] * 731) % 4095
            rays = (1 - b["rays"]) + b["rays"] * np.interp(pos, idx, noise)[None, :]
            pos2 = (u[0] * 3000 - t * 40 + b["seed"] * 97) % 4095
            rays = rays * (0.82 + 0.18 * np.interp(pos2, idx, self.fine)[None, :])
            amp = (pulse * fold * rays * self.env * (b["gain"] * boost)).astype(np.float32)
            inv_h = (1.0 / height).astype(np.float32)
            # per-pixel: sharp bright lower edge, soft fade upward
            d = edge.astype(np.float32) - v                  # > 0 above the lower edge
            up = d >= 0
            e = np.exp(np.where(up, -d * inv_h, d * 100.0))
            a = e * amp
            wg = np.where(up, e * e, 1.0)                    # green near the edge, colour higher up
            fringe = np.where(up, 0.0, np.minimum(-d * 83.0, 1.0) * 0.55)
            G += a * wg * (1 - fringe)
            P += a * (1 - wg)
            Fr += a * fringe
        G *= self.vfade
        P *= self.vfade
        Fr *= self.vfade
        total = G + P + Fr
        alpha = np.clip(total * 0.75 * strength, 0, 0.88)
        k = alpha / np.maximum(total, 1e-4)
        G *= k
        P *= k
        Fr *= k
        buf = self.buf
        for ch, c in ((2, 0), (1, 1), (0, 2)):        # premultiplied BGRA
            buf[..., ch] = np.minimum(G * GREEN[c] + P * top_col[c] + Fr * PINK[c], 255.0)
        buf[..., 3] = alpha * 255
        return QImage(buf.data, NX, NY, NX * 4, QImage.Format.Format_ARGB32_Premultiplied)

    # ---------------- drawing ----------------
    def draw(self, p, fade, strength, offset):
        ov = self.ov
        key = (ov.W, ov.H, ov.dpr)
        if key != self.key:
            self.key = key
            self.height = int(SKY_BOTTOM * ov.H / 1080)
            self.cw, self.ch = ov.W + 2 * MARGIN, self.height + MARGIN
            # kept at half resolution: the aurora is soft light, and it's cheaper to place each frame
            hd = ov.dpr / 2
            self.cache = QPixmap(max(1, int(self.cw * hd)), max(1, int(self.ch * hd)))
            self.cache.setDevicePixelRatio(hd)
            self.cache_t = -1.0
        now = ov.t
        if self.cache_t < 0 or now - self.cache_t >= 1 / RATE or now < self.cache_t:
            img = self._field(strength)
            self.cache.fill(Qt.GlobalColor.transparent)
            q = QPainter(self.cache)
            q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            q.drawImage(QRectF(0, 0, self.cw, self.ch), img)   # soft upscale = natural glow
            q.end()
            self.cache_t = now
        ox, oy = offset
        p.save()
        p.setOpacity(fade)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawPixmap(QRectF(round(ox) - MARGIN, round(oy) - MARGIN, self.cw, self.ch), self.cache,
                     QRectF(0, 0, self.cache.width(), self.cache.height()))
        p.restore()
