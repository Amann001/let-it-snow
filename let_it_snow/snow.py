"""
Let It Snow  -  cozy desktop snow for Windows.

It only snows on a clear desktop. The moment you open or switch to an app,
the snow fades away so it never gets in the way of your work, and it comes
back when you return to the desktop.

Things you can do while it snows:
  Ctrl + move mouse      draw glowing frost (falling snow sticks to it)
  Shift + click          the snowman throws a snowball there
  Ctrl + Shift + click   drop a new snowman (build a village, up to 7)
  Shake the mouse        a gust blows the snow and your drawings away
  Ctrl + Alt + S         pause / resume from anywhere

The snow gets heavier every day of December until Christmas, and on
Christmas Day fairy lights appear along the taskbar.

Run:  pythonw snow.py                 (no console window)
      python snow.py --christmas      (preview Christmas Day)
      python snow.py --date 2026-12-10
      python snow.py --demo           (snow even over apps, for recording a clip)
"""
from __future__ import annotations

import argparse
import atexit
import ctypes
import datetime
import json
import math
import os
import random
import sys
import traceback
import winreg
from ctypes import wintypes

import numpy as np
from PyQt6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (QAction, QActionGroup, QColor, QCursor, QIcon,
                         QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
                         QPolygonF, QRadialGradient)
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wallpaper  # noqa: E402
import wildlife  # noqa: E402
import magic  # noqa: E402
import icecursor  # noqa: E402
import owl  # noqa: E402
import builder  # noqa: E402
import decor  # noqa: E402
import cabin  # noqa: E402

APP_NAME = "Let It Snow"
# Kept in your user folder rather than AppData: packaged apps (like terminals
# from the Microsoft Store) get AppData silently redirected into a private
# folder that Explorer can't see, which would leave the wallpaper black.
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".letitsnow")
CONFIG_FILE = os.path.join(CONFIG_DIR, "settings.json")
LOG_FILE = os.path.join(CONFIG_DIR, "log.txt")
DEFAULTS = {"amount": "cozy", "snowman": True, "mouse": True, "autostart": False, "village": [],
            "wallpaper": False, "wildlife": True, "location": None,
            "icecursor": True, "trail": True, "aurora": True, "parallax": True, "wishes": 0,
            "builds": None, "lights": None}
CURSOR_PATH = os.path.join(CONFIG_DIR, "ice_cursor.cur")
CURSOR_MARKER = os.path.join(CONFIG_DIR, "cursor_active")   # exists while our cursor is swapped in


def wall_path(phase: str) -> str:
    return os.path.join(CONFIG_DIR, f"winter_{phase}.png")
AMOUNTS = {"light": 150, "cozy": 320, "blizzard": 650}
MAX_VILLAGE = 7

# ----------------------------------------------------------------------------
# Win32 plumbing (ctypes only, no extra packages)
# ----------------------------------------------------------------------------
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
dwmapi = ctypes.WinDLL("dwmapi")
HWND = wintypes.HWND


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]


WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, HWND, wintypes.LPARAM)
user32.EnumWindows.argtypes = [WNDENUMPROC, wintypes.LPARAM]
user32.IsWindowVisible.argtypes = [HWND]
user32.IsIconic.argtypes = [HWND]
user32.GetWindowTextLengthW.argtypes = [HWND]
user32.GetClassNameW.argtypes = [HWND, wintypes.LPWSTR, ctypes.c_int]
user32.GetWindowLongPtrW.argtypes = [HWND, ctypes.c_int]
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.SetWindowLongPtrW.argtypes = [HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.SetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowRect.argtypes = [HWND, ctypes.POINTER(RECT)]
user32.GetForegroundWindow.restype = HWND
user32.GetWindowThreadProcessId.argtypes = [HWND, ctypes.POINTER(wintypes.DWORD)]
user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetLastInputInfo.argtypes = [ctypes.POINTER(LASTINPUTINFO)]
user32.SetWindowPos.argtypes = [HWND, HWND, ctypes.c_int, ctypes.c_int,
                                ctypes.c_int, ctypes.c_int, wintypes.UINT]
kernel32.GetTickCount.restype = wintypes.DWORD
kernel32.GetSystemPowerStatus.argtypes = [ctypes.POINTER(SYSTEM_POWER_STATUS)]
kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
kernel32.CreateMutexW.restype = wintypes.HANDLE
dwmapi.DwmGetWindowAttribute.argtypes = [HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x20
WS_EX_TOOLWINDOW = 0x80
WS_EX_LAYERED = 0x80000
WS_EX_NOACTIVATE = 0x08000000
DWMWA_EXTENDED_FRAME_BOUNDS = 9
DWMWA_CLOAKED = 14
HWND_TOPMOST = HWND(-1)
SWP_FLAGS = 0x0001 | 0x0002 | 0x0010  # NOSIZE | NOMOVE | NOACTIVATE
VK_LBUTTON, VK_SHIFT, VK_CONTROL, VK_MENU = 0x01, 0x10, 0x11, 0x12

DESKTOP_CLASSES = {"Progman", "WorkerW"}
DESKTOP_FOREGROUND = DESKTOP_CLASSES | {"Shell_TrayWnd", "Shell_SecondaryTrayWnd"}
SKIP_CLASSES = DESKTOP_FOREGROUND | {"Windows.UI.Core.CoreWindow", "NotifyIconOverflowWindow",
                                     "XamlExplorerHostIslandWindow", "TopLevelWindowForOverflowXamlIsland"}


def class_name(hwnd) -> str:
    buf = ctypes.create_unicode_buffer(128)
    user32.GetClassNameW(hwnd, buf, 128)
    return buf.value


def window_pid(hwnd) -> int:
    pid = wintypes.DWORD(0)
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    return pid.value


def frame_rect(hwnd) -> RECT:
    """The window's visible edges (without the invisible resize border)."""
    r = RECT()
    if dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_EXTENDED_FRAME_BOUNDS,
                                    ctypes.byref(r), ctypes.sizeof(r)) != 0:
        user32.GetWindowRect(hwnd, ctypes.byref(r))
    return r


def is_cloaked(hwnd) -> bool:
    v = ctypes.c_int(0)
    dwmapi.DwmGetWindowAttribute(hwnd, DWMWA_CLOAKED, ctypes.byref(v), 4)
    return v.value != 0


def desktop_is_clear(own_pid: int, screen: tuple) -> bool:
    """True only when you're looking at an empty desktop.

    The active window must be the desktop or taskbar, and no real app window
    may be showing above the desktop on the main screen.
    """
    fg = user32.GetForegroundWindow()
    if fg and window_pid(fg) != own_pid and class_name(fg) not in DESKTOP_FOREGROUND:
        return False
    sl, st, sr, sb = screen
    blocked = False

    def cb(hwnd, _):
        nonlocal blocked
        try:
            if not user32.IsWindowVisible(hwnd):
                return True
            cls = class_name(hwnd)
            if cls in DESKTOP_CLASSES:
                return False          # reached the desktop: everything below is hidden
            if cls in SKIP_CLASSES or user32.IsIconic(hwnd) or window_pid(hwnd) == own_pid:
                return True
            ex = user32.GetWindowLongPtrW(hwnd, GWL_EXSTYLE)
            if ex & (WS_EX_TOOLWINDOW | WS_EX_TRANSPARENT | WS_EX_NOACTIVATE):
                return True
            if user32.GetWindowTextLengthW(hwnd) == 0 or is_cloaked(hwnd):
                return True
            r = frame_rect(hwnd)
            w = min(r.right, sr) - max(r.left, sl)
            h = min(r.bottom, sb) - max(r.top, st)
            if w >= 120 and h >= 80:
                blocked = True
                return False
        except Exception:
            pass
        return True

    user32.EnumWindows(WNDENUMPROC(cb), 0)
    return not blocked


def power_state() -> str:
    s = SYSTEM_POWER_STATUS()
    if not kernel32.GetSystemPowerStatus(ctypes.byref(s)):
        return "ac"
    if s.SystemStatusFlag == 1:
        return "saver"
    return "battery" if s.ACLineStatus == 0 else "ac"


def idle_seconds() -> float:
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not user32.GetLastInputInfo(ctypes.byref(li)):
        return 0.0
    return ((kernel32.GetTickCount() - li.dwTime) & 0xFFFFFFFF) / 1000.0


def key_down(vk) -> bool:
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


# ----------------------------------------------------------------------------
# Settings, autostart, season
# ----------------------------------------------------------------------------
def load_settings():
    s = {k: (list(v) if isinstance(v, list) else v) for k, v in DEFAULTS.items()}
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            s.update({k: v for k, v in json.load(f).items() if k in DEFAULTS})
    except Exception:
        pass
    if s["amount"] not in AMOUNTS:
        s["amount"] = "cozy"
    if not isinstance(s["village"], list):
        s["village"] = []
    return s


def save_settings(s):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(s, f, indent=2)
    except Exception:
        pass


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


TASK_NAME = "Let It Snow"
NO_WINDOW = 0x08000000


def launch_parts():
    """(program, arguments, working folder) that start this app without a console."""
    if getattr(sys, "frozen", False):
        return sys.executable, "", os.path.dirname(sys.executable)
    exe = sys.executable
    w = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.exists(w):
        exe = w
    here = os.path.abspath(__file__)
    return exe, f'"{here}"', os.path.dirname(here)


def set_autostart(on: bool):
    """Start with Windows via a Task Scheduler 'at logon' task.

    (A scheduled task rather than the Run registry key: it also works when the
    app was launched from a sandboxed/packaged terminal, whose registry writes
    Windows would otherwise keep private.)"""
    import subprocess
    try:   # tidy up the older registry-based startup entry, if any
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, "LetItSnow")
    except OSError:
        pass
    try:
        if on:
            exe, args, cwd = launch_parts()
            q = lambda s: s.replace("'", "''")   # noqa: E731
            ps = (
                f"$a = New-ScheduledTaskAction -Execute '{q(exe)}' -Argument '{q(args)}' -WorkingDirectory '{q(cwd)}';"
                "$u = \"$env:USERDOMAIN\\$env:USERNAME\";"
                "$t = New-ScheduledTaskTrigger -AtLogOn -User $u; $t.Delay = 'PT20S';"
                "$s = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries "
                "-ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew;"
                "$p = New-ScheduledTaskPrincipal -UserId $u -LogonType Interactive -RunLevel Limited;"
                f"Register-ScheduledTask -TaskName '{TASK_NAME}' -Action $a -Trigger $t -Settings $s -Principal $p "
                "-Description 'Cozy desktop snow (only shows on the desktop).' -Force | Out-Null"
            )
            subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                           creationflags=NO_WINDOW, capture_output=True, timeout=60)
        else:
            subprocess.run(["schtasks", "/Delete", "/TN", TASK_NAME, "/F"],
                           creationflags=NO_WINDOW, capture_output=True, timeout=30)
    except Exception:
        log_exception()


def season(today: datetime.date):
    """(kind, days_left, snow_factor). Snow builds through December."""
    if today.month == 12 and today.day < 25:
        return "countdown", 25 - today.day, 0.5 + 0.5 * (today.day - 1) / 23.0
    if today.month == 12 and today.day == 25:
        return "christmas", 0, 1.1
    if today.month == 12 or (today.month == 1 and today.day <= 6):
        return "holidays", 0, 0.85
    return "normal", 0, 0.8


# ----------------------------------------------------------------------------
# Pre-rendered artwork
# ----------------------------------------------------------------------------
NB = 14  # depth buckets for flake sprites
SCARVES = [(208, 38, 52), (40, 110, 220), (30, 150, 80), (150, 60, 200), (240, 140, 20), (230, 80, 160)]


def new_pixmap(w, h, dpr):
    pm = QPixmap(max(1, int(math.ceil(w * dpr))), max(1, int(math.ceil(h * dpr))))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    return pm


def aa_painter(pm):
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    return p


def make_flake(radius, alpha, dpr):
    size = radius * 2 + 7
    pm = new_pixmap(size, size, dpr)
    p = aa_painter(pm)
    p.setPen(Qt.PenStyle.NoPen)
    c = size / 2
    # faint cool shadow so flakes stay visible over bright wallpapers
    g = QRadialGradient(QPointF(c, c + 0.7), radius + 3)
    g.setColorAt(0, QColor(30, 50, 90, int(75 * alpha)))
    g.setColorAt(1, QColor(30, 50, 90, 0))
    p.setBrush(g)
    p.drawEllipse(QPointF(c, c + 0.7), radius + 3, radius + 3)
    g2 = QRadialGradient(QPointF(c - radius * 0.2, c - radius * 0.25), radius * 1.15)
    g2.setColorAt(0.0, QColor(255, 255, 255, int(255 * alpha)))
    g2.setColorAt(0.55, QColor(248, 252, 255, int(235 * alpha)))
    g2.setColorAt(1.0, QColor(220, 234, 255, 0))
    p.setBrush(g2)
    p.drawEllipse(QPointF(c, c), radius * 1.15, radius * 1.15)
    p.end()
    return pm, c


def make_crystal(size, dpr):
    pm = new_pixmap(size + 4, size + 4, dpr)
    p = aa_painter(pm)
    c = (size + 4) / 2
    r = size / 2
    for pen in (QPen(QColor(40, 60, 100, 70), 2.4), QPen(QColor(255, 255, 255, 240), 1.2)):
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        for k in range(6):
            a = math.radians(k * 60)
            dx, dy = math.cos(a), math.sin(a)
            p.drawLine(QPointF(c, c), QPointF(c + dx * r, c + dy * r))
            for f, L in ((0.55, 0.32), (0.8, 0.2)):
                bx, by = c + dx * r * f, c + dy * r * f
                for s in (-1, 1):
                    b = a + s * math.radians(45)
                    p.drawLine(QPointF(bx, by), QPointF(bx + math.cos(b) * r * L, by + math.sin(b) * r * L))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(255, 255, 255, 255))
    p.drawEllipse(QPointF(c, c), 1.4, 1.4)
    p.end()
    return pm, c


def make_snowball(dpr, r=6.0):
    size = r * 2 + 6
    pm = new_pixmap(size, size, dpr)
    p = aa_painter(pm)
    c = size / 2
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(20, 40, 80, 60))
    p.drawEllipse(QPointF(c + 0.8, c + 1.2), r, r)
    g = QRadialGradient(QPointF(c - r * 0.35, c - r * 0.4), r * 1.3)
    g.setColorAt(0, QColor(255, 255, 255))
    g.setColorAt(0.7, QColor(236, 243, 252))
    g.setColorAt(1, QColor(185, 203, 232))
    p.setBrush(g)
    p.setPen(QPen(QColor(150, 172, 210, 180), 0.8))
    p.drawEllipse(QPointF(c, c), r, r)
    p.end()
    return pm, c


def make_splat(dpr):
    size = 34
    pm = new_pixmap(size, size, dpr)
    p = aa_painter(pm)
    p.setPen(Qt.PenStyle.NoPen)
    rnd = random.Random(7)
    blobs = [(17, 17, 7.5)] + [(17 + math.cos(a) * d, 17 + math.sin(a) * d, rnd.uniform(1.6, 3.6))
                               for a, d in ((rnd.uniform(0, 6.28), rnd.uniform(6, 13)) for _ in range(11))]
    for dx, col in ((0.9, QColor(20, 40, 80, 50)), (0.0, QColor(250, 252, 255, 240))):
        p.setBrush(col)
        for x, y, r in blobs:
            p.drawEllipse(QPointF(x + dx, y + dx), r, r)
    p.end()
    return pm, size / 2


def make_glow(color: QColor, dpr):
    pm = new_pixmap(16, 16, dpr)
    p = aa_painter(pm)
    p.setPen(Qt.PenStyle.NoPen)
    g = QRadialGradient(QPointF(8, 8), 8)
    g.setColorAt(0.0, QColor(255, 255, 255, 255))
    g.setColorAt(0.22, QColor(color))
    c1 = QColor(color); c1.setAlpha(110)
    c2 = QColor(color); c2.setAlpha(0)
    g.setColorAt(0.5, c1)
    g.setColorAt(1.0, c2)
    p.setBrush(g)
    p.drawEllipse(QPointF(8, 8), 8, 8)
    p.end()
    return pm


def make_soft(radius, inner, outer, dpr):
    """A soft round sprite (smoke puff, warm window glow, moon halo)."""
    size = radius * 2
    pm = new_pixmap(size, size, dpr)
    p = aa_painter(pm)
    p.setPen(Qt.PenStyle.NoPen)
    g = QRadialGradient(QPointF(radius, radius), radius)
    g.setColorAt(0, QColor(*inner))
    g.setColorAt(1, QColor(*outer))
    p.setBrush(g)
    p.drawEllipse(QPointF(radius, radius), radius, radius)
    p.end()
    return pm, radius


def make_twinkle(dpr):
    pm = new_pixmap(22, 22, dpr)
    p = aa_painter(pm)
    p.setPen(Qt.PenStyle.NoPen)
    g = QRadialGradient(QPointF(11, 11), 6)
    g.setColorAt(0, QColor(255, 255, 255, 255))
    g.setColorAt(1, QColor(200, 220, 255, 0))
    p.setBrush(g)
    p.drawEllipse(QPointF(11, 11), 6, 6)
    for w, a in ((1.4, 120), (0.7, 255)):
        lg = QLinearGradient(0, 11, 22, 11)
        lg.setColorAt(0, QColor(220, 235, 255, 0))
        lg.setColorAt(0.5, QColor(255, 255, 255, a))
        lg.setColorAt(1, QColor(220, 235, 255, 0))
        p.setBrush(lg)
        p.drawRect(QRectF(0, 11 - w, 22, 2 * w))
        lg2 = QLinearGradient(11, 0, 11, 22)
        lg2.setColorAt(0, QColor(220, 235, 255, 0))
        lg2.setColorAt(0.5, QColor(255, 255, 255, a))
        lg2.setColorAt(1, QColor(220, 235, 255, 0))
        p.setBrush(lg2)
        p.drawRect(QRectF(11 - w, 0, 2 * w, 22))
    p.end()
    return pm, 11


TRUCK_W, TRUCK_H = 156, 76     # snow plow canvas (it faces left; the blade is at x=0)
WHEELS = ((48, 63), (126, 63))
WHEEL_R = 11.0


def make_truck(dpr):
    pm = new_pixmap(TRUCK_W, TRUCK_H, dpr)
    p = aa_painter(pm)
    p.setPen(Qt.PenStyle.NoPen)
    body = (QColor(250, 176, 32), QColor(214, 130, 18))
    # shadow
    p.setBrush(QColor(20, 30, 60, 70))
    p.drawEllipse(QPointF(84, 73), 70, 4)
    # chassis and blade arm
    p.setBrush(QColor(52, 54, 62))
    p.drawRect(QRectF(22, 52, 128, 9))
    p.drawRect(QRectF(14, 50, 16, 6))
    # dump body with a snowy top
    g = QLinearGradient(0, 22, 0, 56)
    g.setColorAt(0, body[0])
    g.setColorAt(1, body[1])
    p.setBrush(g)
    p.drawRoundedRect(QRectF(70, 24, 82, 30), 3, 3)
    p.setBrush(QColor(150, 92, 12, 140))
    for x in (84, 100, 116, 132):
        p.drawRect(QRectF(x, 27, 3, 24))
    p.setBrush(QColor(248, 251, 255))
    snow = QPainterPath(QPointF(70, 26))
    snow.quadTo(QPointF(90, 15), QPointF(110, 21))
    snow.quadTo(QPointF(132, 13), QPointF(152, 25))
    snow.lineTo(152, 28)
    snow.lineTo(70, 28)
    snow.closeSubpath()
    p.drawPath(snow)
    # exhaust stack
    p.setBrush(QColor(70, 70, 78))
    p.drawRect(QRectF(64, 6, 5, 20))
    # cab
    p.setBrush(g)
    p.drawRoundedRect(QRectF(28, 14, 42, 42), 6, 6)
    wg = QLinearGradient(0, 18, 0, 36)
    wg.setColorAt(0, QColor(176, 214, 246))
    wg.setColorAt(1, QColor(88, 128, 190))
    p.setBrush(wg)
    p.drawRoundedRect(QRectF(32, 18, 30, 17), 3, 3)
    p.setBrush(QColor(255, 255, 255, 90))
    p.drawPolygon(QPolygonF([QPointF(36, 18), QPointF(44, 18), QPointF(36, 30)]))
    p.setBrush(QColor(248, 251, 255))
    p.drawRoundedRect(QRectF(27, 10, 44, 7), 3.5, 3.5)
    # stripe, door handle, headlight
    p.setBrush(QColor(40, 40, 48))
    p.drawRect(QRectF(28, 41, 42, 3))
    p.drawRect(QRectF(52, 45, 7, 2))
    p.setBrush(QColor(255, 244, 190))
    p.drawEllipse(QPointF(30, 48), 3.2, 2.6)
    # plow blade, curved steel with orange hazard stripes
    blade = QPainterPath(QPointF(2, 30))
    blade.quadTo(QPointF(15, 26), QPointF(22, 28))
    blade.lineTo(22, 68)
    blade.quadTo(QPointF(10, 66), QPointF(0, 72))
    blade.quadTo(QPointF(8, 50), QPointF(2, 30))
    sg = QLinearGradient(0, 0, 22, 0)
    sg.setColorAt(0, QColor(214, 222, 232))
    sg.setColorAt(1, QColor(120, 130, 146))
    p.setBrush(sg)
    p.drawPath(blade)
    p.save()
    p.setClipPath(blade)
    p.setBrush(QColor(240, 120, 20, 220))
    for y in (30, 44, 58):
        p.drawPolygon(QPolygonF([QPointF(0, y), QPointF(24, y - 6), QPointF(24, y + 1), QPointF(0, y + 7)]))
    p.restore()
    p.setPen(QPen(QColor(60, 66, 80), 1.2))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(blade)
    # beacon base
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(60, 60, 70))
    p.drawRect(QRectF(44, 6, 10, 4))
    p.end()
    return pm


def make_wheel(dpr, r=WHEEL_R):
    pm = new_pixmap(2 * r + 2, 2 * r + 2, dpr)
    p = aa_painter(pm)
    c = r + 1
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(28, 28, 34))
    p.drawEllipse(QPointF(c, c), r, r)
    p.setBrush(QColor(150, 156, 168))
    p.drawEllipse(QPointF(c, c), r * 0.5, r * 0.5)
    p.setPen(QPen(QColor(60, 62, 72), 1.6))
    for k in range(4):   # hub spokes (they turn as it drives)
        a = math.radians(k * 45)
        p.drawLine(QPointF(c - math.cos(a) * r * 0.45, c - math.sin(a) * r * 0.45),
                   QPointF(c + math.cos(a) * r * 0.45, c + math.sin(a) * r * 0.45))
    p.setPen(QPen(QColor(240, 245, 255, 200), 1.4))   # snow on the tyre
    p.drawArc(QRectF(c - r + 1, c - r + 1, 2 * r - 2, 2 * r - 2), 40 * 16, 100 * 16)
    p.end()
    return pm, c


SM_W, SM_H, SM_FOOT = 60, 90, 87  # snowman canvas, y of the snowman's base


def make_snowman(dpr, blink=False, scarf=SCARVES[0]):
    pm = new_pixmap(SM_W, SM_H, dpr)
    p = aa_painter(pm)

    def ball(cx, cy, r):
        g = QRadialGradient(QPointF(cx - r * 0.35, cy - r * 0.45), r * 1.3)
        g.setColorAt(0, QColor(255, 255, 255))
        g.setColorAt(0.65, QColor(238, 244, 253))
        g.setColorAt(1, QColor(190, 207, 234))
        p.setPen(QPen(QColor(140, 162, 200, 170), 1.0))
        p.setBrush(g)
        p.drawEllipse(QPointF(cx, cy), r, r)

    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(25, 45, 85, 55))
    p.drawEllipse(QPointF(30, SM_FOOT), 18, 3)
    arm = QPen(QColor(105, 68, 38), 2.2)
    arm.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(arm)
    p.drawLine(QPointF(20, 48), QPointF(5, 37))
    p.drawLine(QPointF(9, 40), QPointF(4, 42))
    p.drawLine(QPointF(40, 48), QPointF(55, 36))
    p.drawLine(QPointF(51, 39), QPointF(55, 41))
    p.drawLine(QPointF(55, 36), QPointF(57, 32))
    ball(30, 71, 16)
    ball(30, 48, 12)
    ball(30, 30, 9.5)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(42, 42, 52))
    for y in (45, 52, 65, 73):
        p.drawEllipse(QPointF(30, y), 1.5, 1.5)
    p.setBrush(QColor(*scarf))
    p.drawRoundedRect(QRectF(20, 36.5, 20, 5.5), 2.6, 2.6)
    p.drawPolygon(QPolygonF([QPointF(33, 39), QPointF(38.5, 39), QPointF(40, 52), QPointF(34.5, 51)]))
    p.setBrush(QColor(255, 255, 255, 120))
    p.drawRect(QRectF(34.2, 44, 4.6, 1.4))
    p.drawRect(QRectF(34.8, 48, 4.6, 1.4))
    p.setBrush(QColor(255, 140, 165, 85))
    p.drawEllipse(QPointF(24.5, 32.5), 2.2, 1.8)
    p.drawEllipse(QPointF(35.5, 32.5), 2.2, 1.8)
    if blink:
        pen = QPen(QColor(30, 30, 40), 1.3)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.drawLine(QPointF(25.2, 28.3), QPointF(28, 28.3))
        p.drawLine(QPointF(32, 28.3), QPointF(34.8, 28.3))
        p.setPen(Qt.PenStyle.NoPen)
    else:
        p.setBrush(QColor(25, 25, 35))
        p.drawEllipse(QPointF(26.6, 28), 1.5, 1.6)
        p.drawEllipse(QPointF(33.4, 28), 1.5, 1.6)
        p.setBrush(QColor(255, 255, 255))
        p.drawEllipse(QPointF(27.1, 27.4), 0.5, 0.5)
        p.drawEllipse(QPointF(33.9, 27.4), 0.5, 0.5)
    p.setBrush(QColor(242, 132, 32))
    p.drawPolygon(QPolygonF([QPointF(30, 30), QPointF(41.5, 32), QPointF(30, 33.2)]))
    p.setBrush(QColor(42, 42, 52))
    for x, y in ((26.4, 34.4), (28.2, 35.4), (30.2, 35.8), (32.2, 35.4), (34.0, 34.4)):
        p.drawEllipse(QPointF(x, y), 0.7, 0.7)
    p.setBrush(QColor(34, 34, 46))
    p.drawRoundedRect(QRectF(19.5, 19.2, 21, 3.2), 1.4, 1.4)
    p.drawRoundedRect(QRectF(23, 6, 14, 14), 1.5, 1.5)
    p.setBrush(QColor(*scarf).darker(115))
    p.drawRect(QRectF(23, 15.2, 14, 3))
    p.setBrush(QColor(40, 140, 70))
    p.drawEllipse(QPointF(33.5, 15.5), 2.6, 1.4)
    p.drawEllipse(QPointF(36.4, 16.4), 2.6, 1.4)
    p.setBrush(QColor(230, 30, 40))
    p.drawEllipse(QPointF(34.9, 14.8), 1.2, 1.2)
    p.end()
    return pm


def make_tray_icon():
    return QIcon(tray_icon_pixmap(64))


def tray_icon_pixmap(size=64):
    """The blue snowflake app icon at any size (also used for the .exe icon)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = aa_painter(pm)
    p.scale(size / 64, size / 64)
    g = QLinearGradient(0, 0, 0, 64)
    g.setColorAt(0, QColor(58, 102, 190))
    g.setColorAt(1, QColor(22, 40, 92))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(g)
    p.drawRoundedRect(QRectF(2, 2, 60, 60), 14, 14)
    pen = QPen(QColor(255, 255, 255), 4.2)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    c, r = 32, 22
    for k in range(6):
        a = math.radians(k * 60 + 90)
        dx, dy = math.cos(a), math.sin(a)
        p.drawLine(QPointF(c, c), QPointF(c + dx * r, c + dy * r))
        bx, by = c + dx * r * 0.6, c + dy * r * 0.6
        for s in (-1, 1):
            b = a + s * math.radians(45)
            p.drawLine(QPointF(bx, by), QPointF(bx + math.cos(b) * 8, by + math.sin(b) * 8))
    p.end()
    return pm


# ----------------------------------------------------------------------------
# Snow pile along the taskbar
# ----------------------------------------------------------------------------
COL = 4.0
GROUND_MAX = 24.0
DEEP_SNOW = 0.42   # fraction of GROUND_MAX at which the snow plow peeks in


class Pile:
    def __init__(self, l, t, r, max_h, melt):
        self.l, self.t, self.r = l, t, r
        self.n = max(3, int((r - l) / COL))
        self.h = np.zeros(self.n, np.float32)
        self.max_h = max_h
        self.melt = melt
        i = np.arange(self.n)
        edge = np.minimum(i + 1, self.n - i).astype(np.float32)
        self.cap = (max_h * np.clip(edge / 7.0, 0.15, 1.0) ** 0.6).astype(np.float32)
        self.dirty = True
        self.built_at = -1.0
        self.fill = QPainterPath()
        self.ridge = QPainterPath()

    def col_at(self, x):
        return int(min(self.n - 1, max(0, (x - self.l) / COL)))

    def surface(self, x):
        return self.t - float(self.h[self.col_at(x)]) * 0.75 + 2

    def add(self, col, amt):
        h, n = self.h, self.n
        for k, w in ((-2, 0.12), (-1, 0.45), (0, 1.0), (1, 0.45), (2, 0.12)):
            j = col + k
            if 0 <= j < n:
                h[j] += amt * w / 2.14
        self.dirty = True

    def settle(self, dt):
        h = self.h
        for _ in range(2):  # little avalanches keep the pile soft and rounded
            d = h[1:] - h[:-1]
            flow = np.sign(d) * np.clip(np.abs(d) - 1.1, 0, None) * 0.25
            h[:-1] += flow
            h[1:] -= flow
        np.minimum(h, self.cap, out=h)
        h -= self.melt * dt
        np.clip(h, 0, None, out=h)
        self.dirty = True

    def build(self):
        fill, ridge = QPainterPath(), QPainterPath()
        h, t, l = self.h, self.t, self.l
        vis = h > 0.35
        m = np.concatenate(([0], vis.astype(np.int8), [0]))
        d = np.diff(m)
        hl = h.tolist()
        for a, b in zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()):
            if b - a < 2:
                continue
            idx = list(range(a, b, 2))
            if idx[-1] != b - 1:
                idx.append(b - 1)
            pts = [QPointF(l + (i + 0.5) * COL, t - hl[i]) for i in idx]
            x0, x1 = l + a * COL, l + b * COL
            e0, e1 = QPointF(x0, t - hl[a] * 0.5), QPointF(x1, t - hl[b - 1] * 0.5)
            fill.moveTo(x0, t + 1)
            fill.lineTo(e0)
            ridge.moveTo(e0)
            for k in range(len(pts) - 1):
                mid = (pts[k] + pts[k + 1]) / 2
                fill.quadTo(pts[k], mid)
                ridge.quadTo(pts[k], mid)
            fill.quadTo(pts[-1], e1)
            ridge.quadTo(pts[-1], e1)
            fill.lineTo(x1, t + 1)
            fill.closeSubpath()
        self.fill, self.ridge = fill, ridge
        self.dirty = False

    def render(self, dpr):
        """Bake the pile into an image (redrawn only when the snow changes)."""
        self.build()
        top = self.t - self.max_h - 4
        pm = new_pixmap(self.r - self.l, self.max_h + 9, dpr)
        if not self.fill.isEmpty():
            p = aa_painter(pm)
            p.translate(-self.l, -top)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(20, 40, 80, 45))
            p.drawPath(self.fill.translated(0, 1.6))
            g = QLinearGradient(0, self.t - self.max_h, 0, self.t)
            g.setColorAt(0, QColor(255, 255, 255, 252))
            g.setColorAt(1, QColor(226, 236, 251, 245))
            p.setBrush(g)
            p.drawPath(self.fill)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(140, 168, 212, 150), 1.0))
            p.drawPath(self.ridge)
            p.end()
        self.image = (pm, QPointF(self.l, top))


class Snowman:
    def __init__(self, x, y, scarf, main=False, falling=False):
        self.x, self.y = x, y
        self.vy = 0.0
        self.scarf = scarf
        self.main = main
        self.falling = falling
        self.hop = None
        self.squash = 0.0
        self.spin = 0.0
        self.blink_phase = random.uniform(0, 4.3)


# ----------------------------------------------------------------------------
# The overlay
# ----------------------------------------------------------------------------
STROKE_LIFE = 30.0
GRID = 4  # px per cell of the "snow sticks to drawings" grid


class SnowOverlay(QWidget):
    def __init__(self, app: "SnowApp"):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.Tool | Qt.WindowType.WindowTransparentForInput
                         | Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.NoDropShadowWindowHint)
        self.app = app
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        self.hwnd = None
        self.t = 0.0
        self.clock = QElapsedTimer()
        self.clock.start()
        self.last = 0.0
        self.last_settle = 0.0
        self.fade = 0.0
        self.fade_target = 0.0
        self.wind_gust = 0.0
        self.next_gust = random.uniform(15, 30)
        self.crumbs = {k: np.zeros(0, np.float32) for k in ("x", "y", "vx", "vy", "s", "age")}
        self.F = None
        # mouse
        self.mx = self.my = None
        self.mvx = self.mvy = 0.0
        self.reversals = []
        self.last_sgn = 0
        self.last_gust_t = -10.0
        self.lmb_was_down = False
        # creative toys
        self.strokes = []          # frost drawings
        self.drawing = None
        self.balls = []            # snowballs in flight
        self.splats = []
        self.snowmen: list[Snowman] = []
        self.setup_screen()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick)

    # ---------------- setup ----------------
    def setup_screen(self):
        scr = QApplication.primaryScreen()
        self.dpr = scr.devicePixelRatio()
        g = scr.geometry()
        self.setGeometry(g)
        self.W, self.H = g.width(), g.height()
        self.ground_y = scr.availableGeometry().bottom() + 1 - g.top()
        self.ground = Pile(0, self.ground_y, self.W, GROUND_MAX, melt=0.008)
        self.truck = None
        self.exhaust = []
        self.truck_pm = make_truck(self.dpr)
        self.wheel_pm = make_wheel(self.dpr)
        d = self.dpr
        self.sprites, self.offs = [], []
        for b in range(NB):
            zc = (b + 0.5) / NB
            pm, o = make_flake(0.9 + zc ** 1.6 * 3.4, 0.32 + 0.68 * zc, d)
            self.sprites.append(pm)
            self.offs.append(o)
        self.crumb_sprites = [make_flake(r, 1.0, d) for r in (1.2, 1.8, 2.5)]
        self.crystal = [make_crystal(s, d) for s in (13, 19)]
        self.glows = [make_glow(QColor(*c), d) for c in
                      ((255, 60, 60), (60, 220, 110), (255, 200, 60), (80, 160, 255))]
        self.snowball = make_snowball(d)
        self.splat_pm = make_splat(d)
        self.sm_cache = {}
        self.wire = None
        self.puff = make_soft(26, (215, 222, 240, 120), (190, 200, 230, 0), d)
        self.warm = make_soft(60, (255, 196, 110, 190), (255, 150, 60, 0), d)
        self.halo = make_soft(150, (215, 228, 255, 110), (160, 185, 255, 0), d)
        self.sun_halo = make_soft(170, (255, 236, 190, 120), (255, 196, 140, 0), d)
        self.twinkle = make_twinkle(d)
        self.wild = None
        self.magic = magic.Magic(self)
        self.cursor = (-1000.0, -1000.0)
        self.load_scene()
        self.grid = np.zeros((self.H // GRID + 2, self.W // GRID + 2), np.float32)
        self.stuck = {k: np.zeros(0, np.float32) for k in ("x", "y", "b", "exp")}
        self.F = None
        self.rebuild_snowmen()
        self.builder = builder.Builder(self)      # snowballs and snowmen you roll yourself

    # ---------------- the living wallpaper ----------------
    def load_scene(self):
        """Read where the sun/moon, cabin, trees and ground are, if our wallpaper is on."""
        self.scene = None
        self.wild = None
        self.owl = None
        self.cabin = None
        self.decor = None
        if not self.app.settings.get("wallpaper") or not self.app.wallpaper_is_ours():
            return
        L = wallpaper.load_layout(wall_path(self.app.phase))
        if not L or "front_y" not in L:
            return
        sx, sy = self.W / L["size"][0], self.H / L["size"][1]
        rng = random.Random(3)
        self.scene = {
            "phase": self.app.phase,
            "body": L.get("body", "moon"),
            "sx": sx, "sy": sy,
            "fence": [(x * sx, y * sy) for x, y in L["fence"]],
            "front_y": [y * sy for y in L["front_y"]],
            "drift_y": [y * sy for y in L["drift_y"]],
            "stars": [(x * sx, y * sy, rng.uniform(0.6, 2.2), rng.uniform(0, 6.28)) for x, y in L["stars"]],
            "moon": (L["moon"][0] * sx, L["moon"][1] * sy, L["moon"][2] * sx),
            "cabin": QRectF(L["cabin"][0] * sx, L["cabin"][1] * sy,
                            (L["cabin"][2] - L["cabin"][0]) * sx, (L["cabin"][3] - L["cabin"][1]) * sy),
            "chimney": (L["chimney"][0] * sx, L["chimney"][1] * sy),
            "windows": [QRectF(x * sx, y * sy, w * sx, h * sy) for x, y, w, h in L["windows"]],
            "eaves": [(x * sx, y * sy) for x, y in L["eaves"]],
            "trees": [(x * sx, b * sy, h * sy) for x, b, h in L["trees"]],
        }
        self.smoke = []
        self.next_puff = 0.0
        self.tree_snow = []
        self.tree_hover = [False] * len(self.scene["trees"])
        self.tree_ready = [0.0] * len(self.scene["trees"])
        self.cabin_boost = 0.0
        self.moon_glow = 0.0
        self.shooting = None
        self.next_shoot = random.uniform(6, 14)
        self.cabin = cabin.CabinLife(self)
        self.decor = decor.Decor(self, lambda vk: key_down(vk))   # gift boxes + tree lights you hang
        if self.app.settings.get("wildlife", True):
            self.wild = wildlife.Wildlife(self)
            if self.app.phase in ("dusk", "night"):
                self.owl = owl.Owl(self)

    def ground_at(self, key, x):
        """Height of a scene ground line ('front_y' or 'drift_y') at screen x."""
        ys = self.scene[key]
        step = 16 * self.scene["sx"]
        f = max(0.0, min(len(ys) - 1.001, x / step))
        i = int(f)
        return ys[i] + (ys[i + 1] - ys[i]) * (f - i)

    def update_scene(self, dt, cx, cy, wind):
        S, t = self.scene, self.t
        # hovering the cabin stokes the fire: brighter windows, more smoke
        target = 1.0 if S["cabin"].contains(QPointF(cx, cy)) else 0.0
        self.cabin_boost += (target - self.cabin_boost) * min(1.0, dt * 4)
        mx, my, mr = S["moon"]
        target = 1.0 if math.hypot(cx - mx, cy - my) < mr * 1.6 else 0.0
        self.moon_glow += (target - self.moon_glow) * min(1.0, dt * 3)
        # chimney smoke
        self.next_puff -= dt
        if self.next_puff <= 0:
            chx, chy = S["chimney"]
            self.smoke.append([chx + random.uniform(-3, 3), chy, random.uniform(-5, 5),
                               -random.uniform(20, 30) * (1 + self.cabin_boost * 0.6), 0.0,
                               random.uniform(5.0, 7.0)])
            # after midnight the fire is banked and the smoke slows to a trickle
            self.next_puff = (0.42 - 0.24 * self.cabin_boost) / self.cabin.smoke_factor
        for s in self.smoke:
            s[0] += (s[2] + wind * 0.3 + 6 * math.sin(t * 0.8 + s[5])) * dt
            s[1] += s[3] * dt
            s[3] *= math.exp(-0.12 * dt)
            s[4] += dt
        self.smoke = [s for s in self.smoke if s[4] < s[5]]
        # pine trees drop their snow when you brush past them
        for i, (x, base, h) in enumerate(S["trees"]):
            top = base - h
            inside = top < cy < base and abs(cx - x) < 0.23 * h * (cy - top) / h + 6
            if inside and not self.tree_hover[i] and t > self.tree_ready[i]:
                self.tree_ready[i] = t + 2.5
                for _ in range(int(25 + h * 0.15)):
                    f = random.uniform(0.1, 0.95)
                    yy = top + f * h * 0.9
                    self.tree_snow.append([x + random.uniform(-0.22, 0.22) * h * f, yy,
                                           random.uniform(-35, 35) + (self.mvx * 0.05),
                                           random.uniform(-50, 10), 0.0, base - random.uniform(0, 6),
                                           random.choice((0, 1, 1, 2))])
            self.tree_hover[i] = inside
        alive = []
        for s in self.tree_snow:
            s[4] += dt
            if s[1] < s[5]:
                s[3] += 520 * dt
                s[0] += s[2] * dt
                s[1] = min(s[5], s[1] + s[3] * dt)
            if s[4] < 3.0:
                alive.append(s)
        self.tree_snow = alive[-600:]
        self.cabin.update(dt, cx, cy, self.cabin_boost)
        self.decor.update(dt, cx, cy)
        if self.owl is not None:
            self.owl.update(dt, cx, cy)
        if self.wild is not None:
            self.wild.update(dt, cx, cy)
        # shooting stars (only at night)
        if self.shooting is None:
            self.next_shoot -= dt
            if self.next_shoot <= 0 and S["phase"] == "night":
                ang = math.radians(random.uniform(15, 35))
                side = random.choice((-1, 1))
                self.shooting = {"x": random.uniform(700, self.W - 300), "y": random.uniform(30, self.H * 0.22),
                                 "dx": side * math.cos(ang), "dy": math.sin(ang), "p": 0.0}
                self.next_shoot = random.uniform(10, 22)
        else:
            sh = self.shooting
            sh["p"] += dt / 1.4          # slow enough to catch
            q = sh["p"]
            sh["hx"] = sh["x"] + sh["dx"] * 820 * q
            sh["hy"] = sh["y"] + sh["dy"] * 820 * q
            sh["tail"] = 170 * min(1.0, q * 3)
            if q >= 1:
                self.shooting = None

    def star_hit(self, cx, cy):
        """Is the cursor on the shooting star (its head or its tail)?"""
        sh = self.shooting
        if not sh or "hx" not in sh:
            return False
        hx, hy, tl = sh["hx"], sh["hy"], sh["tail"]
        ex, ey = hx - sh["dx"] * tl, hy - sh["dy"] * tl
        vx, vy = ex - hx, ey - hy
        L2 = vx * vx + vy * vy or 1.0
        u = max(0.0, min(1.0, ((cx - hx) * vx + (cy - hy) * vy) / L2))
        return math.hypot(cx - (hx + vx * u), cy - (hy + vy * u)) < 42

    def catch_star(self):
        sh = self.shooting
        self.magic.catch_star(sh["hx"], sh["hy"])
        self.shooting = None
        self.app.add_wish()

    # how strong each effect is at each time of day: stars, window firelight, roof lights
    PHASE_LIGHT = {"night": (1.0, 1.0, 1.0), "dusk": (0.45, 0.9, 0.9),
                   "dawn": (0.25, 0.55, 0.7), "day": (0.0, 0.12, 0.35)}

    def draw_scene(self, p, fade):
        S, t = self.scene, self.t
        stars, firelight, roof = self.PHASE_LIGHT[S["phase"]]
        tw, to = self.twinkle
        if stars > 0:
            for x, y, w, ph in S["stars"]:
                a = (0.5 + 0.5 * math.sin(t * w + ph)) ** 3 * stars
                if a > 0.12:
                    p.setOpacity(a * fade)
                    p.drawPixmap(QPointF(x - to, y - to), tw)
        if self.shooting and "hx" in self.shooting:
            sh = self.shooting
            q = sh["p"]
            hx, hy, tail = sh["hx"], sh["hy"], sh["tail"]
            g = QLinearGradient(QPointF(hx, hy), QPointF(hx - sh["dx"] * tail, hy - sh["dy"] * tail))
            g.setColorAt(0, QColor(255, 255, 255, 230))
            g.setColorAt(1, QColor(180, 210, 255, 0))
            p.setOpacity(fade * min(1.0, (1 - q) * 4))
            pen = QPen(g, 2.2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            p.setPen(pen)
            p.drawLine(QPointF(hx, hy), QPointF(hx - sh["dx"] * tail, hy - sh["dy"] * tail))
            p.drawPixmap(QPointF(hx - to, hy - to), tw)
        if self.moon_glow > 0.02:      # hover the moon (or the sun) and it glows
            mx, my, _ = S["moon"]
            pm, o = self.halo if S["body"] == "moon" else self.sun_halo
            p.setOpacity(fade * self.moon_glow)
            p.drawPixmap(QPointF(mx - o, my - o), pm)
        # fire flicker in the windows
        flick = 0.5 + 0.22 * math.sin(t * 7.3) + 0.14 * math.sin(t * 13.7 + 1.3) + 0.1 * math.sin(t * 23.1)
        pm, o = self.warm
        for i, r in enumerate(S["windows"]):
            c = r.center()
            lit = self.cabin.window_level(i)
            p.setOpacity(fade * lit * min(1.0, (0.28 + 0.22 * flick) * firelight + 0.5 * self.cabin_boost))
            p.drawPixmap(QPointF(c.x() - o, c.y() - o), pm)
        self.cabin.draw(p, fade)          # people inside, the candle, lights out at bedtime
        # twinkling lights under the roof
        roof *= self.cabin.eaves_level()
        for k, (x, y) in enumerate(S["eaves"]):
            b = (0.35 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.1 + k * 1.9))) * roof
            if b <= 0.01:
                continue
            p.setOpacity(fade * b)
            p.drawPixmap(QPointF(x - 8, y - 8), self.glows[k % 4])
        pm, o = self.puff
        for x, y, _, _, age, life in self.smoke:
            q = age / life
            s = 0.35 + 1.4 * q
            p.setOpacity(fade * min(1.0, q * 6) * (1 - q) * 0.9)
            p.save()
            p.translate(x, y)
            p.scale(s, s)
            p.drawPixmap(QPointF(-o, -o), pm)
            p.restore()
        for x, y, _, _, age, _, b in self.tree_snow:
            cp, co = self.crumb_sprites[b]
            p.setOpacity(fade * min(1.0, (3.0 - age) / 1.0))
            p.drawPixmap(QPointF(x - co, y - co), cp)
        p.setOpacity(fade)
        self.decor.draw(p, fade)          # your tree lights and the gift boxes
        if self.owl is not None:
            self.owl.draw(p, fade)
        if self.wild is not None:
            self.wild.draw(p, fade)

    def snowman_pm(self, scarf, blink):
        key = (scarf, blink)
        if key not in self.sm_cache:
            self.sm_cache[key] = make_snowman(self.dpr, blink, SCARVES[scarf % len(SCARVES)])
        return self.sm_cache[key]

    def rebuild_snowmen(self):
        self.snowmen = []
        if self.app.settings["snowman"]:
            x = self.W - 130     # leaves room for the snow plow to peek in at the edge
            self.snowmen.append(Snowman(x, self.ground.surface(x), 0, main=True))
        for xf, scarf in self.app.settings["village"][-MAX_VILLAGE:]:
            x = float(xf) * self.W
            self.snowmen.append(Snowman(x, self.ground.surface(x), int(scarf)))

    def showEvent(self, e):
        super().showEvent(e)
        self.hwnd = int(self.winId())
        ex = user32.GetWindowLongPtrW(self.hwnd, GWL_EXSTYLE)
        user32.SetWindowLongPtrW(self.hwnd, GWL_EXSTYLE,
                                 ex | WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)

    def keep_on_top(self):
        if self.hwnd and self.isVisible():
            user32.SetWindowPos(self.hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_FLAGS)

    def set_fps(self, fps):
        self.timer.setInterval(max(1, int(1000 / fps)))

    # ---------------- appear / disappear ----------------
    def appear(self):
        self.fade_target = 1.0
        if not self.isVisible():
            self.fade = 0.0
            self.show()
            self.keep_on_top()
            self.last = self.clock.elapsed() / 1000.0
            self.timer.start()

    def disappear(self):
        self.fade_target = 0.0

    def _hide_now(self):
        self.timer.stop()
        self.hide()
        self.drawing = None
        self.mx = None

    # ---------------- flakes ----------------
    def set_flake_count(self, n):
        n = int(n)
        F = self.F
        if F is not None and abs(len(F["x"]) - n) < 4:
            return
        new = self._new_flakes(n if F is None else max(0, n - len(F["x"])), initial=F is None)
        if F is None:
            F = new
        elif n > len(F["x"]):
            F = {k: np.concatenate((F[k], new[k])) for k in F}
        else:
            keep = np.sort(np.random.choice(len(F["x"]), n, replace=False))
            F = {k: v[keep] for k, v in F.items()}
        order = np.argsort(F["z"], kind="stable")
        self.F = {k: v[order] for k, v in F.items()}

    def _new_flakes(self, n, initial):
        z = np.random.rand(n).astype(np.float32) ** 1.25
        W, H = self.W, self.H
        return {
            "x": np.random.uniform(-80, W + 80, n).astype(np.float32),
            "y": (np.random.uniform(-H * 0.9, -10, n) if initial
                  else np.random.uniform(-80, -10, n)).astype(np.float32),
            "z": z,
            "fall": ((22 + 78 * z) * np.random.uniform(0.8, 1.2, n)).astype(np.float32),
            "freq": np.random.uniform(0.4, 1.4, n).astype(np.float32),
            "amp": ((4 + 14 * z) * np.random.uniform(0.5, 1.0, n)).astype(np.float32),
            "ph": np.random.uniform(0, 2 * math.pi, n).astype(np.float32),
            "vx": np.zeros(n, np.float32),
            "vy": np.zeros(n, np.float32),
            "sx": np.zeros(n, np.float32),
            "b": np.minimum(NB - 1, (z * NB).astype(np.int32)),
            "c": ((z > 0.8) & (np.random.rand(n) < 0.3)),
            "rot": np.random.uniform(0, 360, n).astype(np.float32),
            "rs": np.random.uniform(-70, 70, n).astype(np.float32),
        }

    def _respawn(self, m):
        k = int(m.sum())
        if not k:
            return
        F = self.F
        F["x"][m] = np.random.uniform(-80, self.W + 80, k)
        F["y"][m] = np.random.uniform(-70, -8, k)
        F["vx"][m] = 0
        F["vy"][m] = 0

    # ---------------- crumbs (loose snow bits) ----------------
    def add_crumbs(self, x, y, vx, vy, s):
        C = self.crumbs
        for k, v in (("x", x), ("y", y), ("vx", vx), ("vy", vy), ("s", s), ("age", np.zeros(len(x)))):
            C[k] = np.concatenate((C[k], np.asarray(v, np.float32)))[-2500:]

    def burst(self, x, y, n, speed=200.0, up=120.0):
        a = np.random.uniform(0, 2 * math.pi, n)
        sp = np.random.uniform(0.3, 1.0, n) * speed
        self.add_crumbs(np.full(n, x) + np.random.uniform(-3, 3, n), np.full(n, y),
                        np.cos(a) * sp, np.sin(a) * sp * 0.6 - up, np.random.uniform(1.0, 2.6, n))

    def spill_ground(self, push):
        p = self.ground
        idx = np.nonzero(p.h > 0.7)[0][::2]
        if not len(idx):
            return
        hs = p.h[idx]
        reps = np.minimum((hs / 2.5).astype(int) + 1, 3)
        ii, hh = np.repeat(idx, reps), np.repeat(hs, reps)
        m = len(ii)
        self.add_crumbs(p.l + (ii + np.random.rand(m) * 2) * COL, p.t - np.random.rand(m) * hh,
                        np.random.uniform(-35, 35, m) + push * np.random.uniform(0.5, 1.3, m),
                        np.random.uniform(-260, -120, m), np.random.uniform(1.0, 2.6, m))
        p.h *= 0.15
        p.dirty = True

    # ---------------- main loop ----------------
    def tick(self):
        try:
            now = self.clock.elapsed() / 1000.0
            dt = min(0.05, max(0.0, now - self.last))
            self.last = now
            self.t += dt
            if self.fade_target > self.fade:
                self.fade = min(1.0, self.fade + dt / 0.8)
            elif self.fade_target < self.fade:
                self.fade = max(0.0, self.fade - dt / 0.25)
                if self.fade <= 0.0:
                    self._hide_now()
                    return
            if now - self.last_settle > 0.05:
                self.ground.settle(now - self.last_settle if self.last_settle else 0.05)
                self.last_settle = now
            self.simulate(dt)
            self.update()
        except Exception:
            log_exception()

    def wind(self):
        t = self.t
        base = 9 * math.sin(t * 0.05) + 6 * math.sin(t * 0.13 + 2)
        if self.app.settings["amount"] == "blizzard":
            base = base * 2.2 + 35
        return base + self.wind_gust

    def simulate(self, dt):
        t, F = self.t, self.F
        W, H = self.W, self.H
        self.wind_gust *= math.exp(-0.7 * dt)
        self.next_gust -= dt
        if self.next_gust <= 0:
            self.wind_gust += random.choice((-1, 1)) * random.uniform(35, 90)
            self.next_gust = random.uniform(18, 40)
        wind = self.wind()

        cur = QCursor.pos() - self.geometry().topLeft()
        cx, cy = float(cur.x()), float(cur.y())
        self.handle_input(cx, cy, dt)
        self.cursor = (cx, cy)
        self.magic.update(dt, cx, cy)
        if self.scene:
            self.update_scene(dt, cx, cy, wind)

        x, y, z = F["x"], F["y"], F["z"]
        sx = x + F["amp"] * np.sin(t * F["freq"] + F["ph"])
        if self.app.settings["mouse"]:
            R = 100.0
            dx, dy = sx - cx, y - cy
            d2 = dx * dx + dy * dy
            near = d2 < R * R
            if near.any():
                d = np.sqrt(d2[near]) + 1e-3
                f = (1 - d / R) ** 2
                F["vx"][near] += (dx[near] / d * 1600 * f + self.mvx * f * 2.2) * dt
                F["vy"][near] += (dy[near] / d * 900 * f + self.mvy * f * 1.2) * dt
        damp = math.exp(-2.4 * dt)
        F["vx"] *= damp
        F["vy"] *= damp
        np.clip(F["vx"], -600, 600, out=F["vx"])
        np.clip(F["vy"], -400, 600, out=F["vy"])

        prev_y = y.copy()
        x += (wind * (0.35 + 0.65 * z) + F["vx"]) * dt
        y += (F["fall"] + F["vy"]) * dt
        F["rot"] += F["rs"] * dt
        x[x < -100] += W + 200
        x[x > W + 100] -= W + 200
        F["sx"] = sx = x + F["amp"] * np.sin(t * F["freq"] + F["ph"])

        landed = np.zeros(len(x), bool)
        cand = z > 0.45
        # snow sticks to your frost drawings
        if self.strokes:
            gx = (sx / GRID).astype(np.int32)
            gy = (y / GRID).astype(np.int32)
            ok = cand & (gx >= 0) & (gx < self.grid.shape[1]) & (gy >= 0) & (gy < self.grid.shape[0])
            idx = np.nonzero(ok)[0]
            if len(idx):
                exp = self.grid[gy[idx], gx[idx]]
                hit = exp > t
                if hit.any():
                    hi = idx[hit]
                    S = self.stuck
                    for k, v in (("x", sx[hi]), ("y", y[hi]), ("b", np.minimum(2, (z[hi] * 3).astype(np.int32))),
                                 ("exp", exp[hit])):
                        S[k] = np.concatenate((S[k], v.astype(np.float32)))[-2500:]
                    landed[hi] = True
        # snow piles up along the taskbar
        p = self.ground
        m = cand & (sx >= 0) & (sx < W) & ~landed
        idx = np.nonzero(m)[0]
        if len(idx):
            cols = np.clip(((sx[idx] - p.l) / COL).astype(np.int32), 0, p.n - 1)
            surf = p.t - p.h[cols]
            hit = (prev_y[idx] <= surf) & (y[idx] >= surf)
            if hit.any():
                for i, c in zip(idx[hit].tolist(), cols[hit].tolist()):
                    p.add(c, 2.0 + 4.0 * float(z[i]))
                landed[idx[hit]] = True
        self._respawn(landed | (y > H + 12))

        if len(self.stuck["x"]):
            keep = self.stuck["exp"] > t
            if not keep.all():
                self.stuck = {k: v[keep] for k, v in self.stuck.items()}

        C = self.crumbs
        if len(C["x"]):
            C["vy"] += 600 * dt
            C["vx"] += (wind * 0.6 - C["vx"]) * min(1.0, dt * 1.5)
            py = C["y"].copy()
            C["x"] += C["vx"] * dt
            C["y"] += C["vy"] * dt
            C["age"] += dt
            gi = np.clip(((C["x"] - p.l) / COL).astype(np.int32), 0, p.n - 1)
            gs = p.t - p.h[gi]
            hitg = (py < gs) & (C["y"] >= gs) & (C["x"] >= 0) & (C["x"] < W) & (C["vy"] > 0)
            for c, s in zip(gi[hitg].tolist(), C["s"][hitg].tolist()):
                p.add(c, s * 0.8)
            keep = ~hitg & (C["y"] < H + 10) & (C["age"] < 6)
            for k in C:
                C[k] = C[k][keep]

        self.update_balls(dt)
        self.update_truck(dt)
        self.update_exhaust(dt)
        self.update_snowmen(dt)
        self.builder.update(dt)
        self.strokes = [s for s in self.strokes if s["exp"] > t]
        self.splats = [s for s in self.splats if t - s[2] < 4.0]

    # ---------------- input & toys ----------------
    def handle_input(self, cx, cy, dt):
        t = self.t
        if self.mx is not None and dt > 0:
            vx, vy = (cx - self.mx) / dt, (cy - self.my) / dt
            self.mvx += (vx - self.mvx) * min(1.0, dt * 12)
            self.mvy += (vy - self.mvy) * min(1.0, dt * 12)
            if self.app.settings["mouse"] and abs(vx) > 650:
                sgn = 1 if vx > 0 else -1
                if sgn != self.last_sgn:
                    self.reversals.append(t)
                    self.last_sgn = sgn
            self.reversals = [r for r in self.reversals if t - r < 0.9]
            if len(self.reversals) >= 5 and t - self.last_gust_t > 2.0:
                self.mouse_gust(self.last_sgn)
        self.mx, self.my = cx, cy

        if self.fade < 0.5:
            return
        ctrl, shift = key_down(VK_CONTROL), key_down(VK_SHIFT)
        alt = key_down(VK_MENU)
        lmb = key_down(VK_LBUTTON)
        clicked = lmb and not self.lmb_was_down
        self.lmb_was_down = lmb

        # Ctrl + move: draw frost
        if ctrl and not shift and not alt:
            if self.drawing is None:
                self.drawing = {"pts": [QPointF(cx, cy)], "path": QPainterPath(QPointF(cx, cy)),
                                "exp": t + STROKE_LIFE, "born": t}
                self.strokes.append(self.drawing)
                self.strokes = self.strokes[-80:]
                self.mark_grid(cx, cy, cx, cy, t + STROKE_LIFE)
            else:
                s = self.drawing
                last = s["pts"][-1]
                if math.hypot(cx - last.x(), cy - last.y()) >= 3:
                    s["pts"].append(QPointF(cx, cy))
                    s["path"].lineTo(cx, cy)
                    s["exp"] = t + STROKE_LIFE
                    self.mark_grid(last.x(), last.y(), cx, cy, s["exp"])
        else:
            self.drawing = None

        # Alt + move: roll a snowball; Alt + click a snowman: change its hat
        alt_only = alt and not ctrl and not shift
        self.builder.handle_input(cx, cy, dt, alt_only, clicked and alt_only)

        plain_click = clicked and not (shift or ctrl or alt)
        if plain_click and self.decor is not None and self.scene and self.decor.click(cx, cy):
            pass                # gift boxes / hanging tree lights
        elif (plain_click and self.truck is None and self.snow_is_deep()
                and self.peek_rect().contains(QPointF(cx, cy))):
            self.call_plow()   # you clicked the waiting snow plow
        elif clicked and not (shift or ctrl or alt) and self.scene and self.star_hit(cx, cy):
            self.catch_star()  # you caught a shooting star: make a wish
        elif clicked and shift and ctrl and not alt:
            self.place_snowman(cx, cy)
        elif clicked and shift and not ctrl and not alt:
            self.throw_snowball(cx, cy)

    def mark_grid(self, x0, y0, x1, y1, exp):
        n = int(math.hypot(x1 - x0, y1 - y0) / 2) + 1
        xs = np.linspace(x0, x1, n)
        ys = np.linspace(y0, y1, n)
        gx = (xs / GRID).astype(np.int32)
        gy = (ys / GRID).astype(np.int32)
        G = self.grid
        for ox in (-1, 0, 1):
            for oy in (-1, 0):
                X, Y = gx + ox, gy + oy
                ok = (X >= 0) & (X < G.shape[1]) & (Y >= 0) & (Y < G.shape[0])
                G[Y[ok], X[ok]] = exp

    def mouse_gust(self, direction):
        t = self.t
        self.last_gust_t = t
        self.reversals.clear()
        self.wind_gust += direction * 420
        self.spill_ground(direction * 220)
        self.builder.gust(direction)
        self.F["vx"] += direction * np.random.uniform(150, 350, len(self.F["x"])).astype(np.float32)
        # drawings and the snow stuck on them blow away
        for s in self.strokes:
            s["exp"] = min(s["exp"], t + 1.0)
        np.minimum(self.grid, t + 0.2, out=self.grid)
        S = self.stuck
        if len(S["x"]):
            n = len(S["x"])
            self.add_crumbs(S["x"], S["y"], direction * np.random.uniform(150, 380, n),
                            np.random.uniform(-160, -20, n), np.full(n, 1.6))
            self.stuck = {k: np.zeros(0, np.float32) for k in S}
        self.drawing = None
        for sm in self.snowmen:
            self.start_hop(sm, 40 + random.uniform(0, 20), spin=False)

    def snowball_origin(self):
        for sm in self.snowmen:
            if sm.main and not sm.falling:
                return sm.x + 24 * (1 if sm.x < self.W / 2 else -1), sm.y - 48
        return self.W - 30.0, float(self.ground_y)

    def throw_snowball(self, tx, ty):
        x0, y0 = self.snowball_origin()
        dist = math.hypot(tx - x0, ty - y0)
        self.balls.append({"x0": x0, "y0": y0, "x1": tx, "y1": ty, "p": 0.0,
                           "dur": 0.35 + min(0.6, dist / 2200), "arc": min(260, 40 + dist * 0.3)})
        for sm in self.snowmen:
            if sm.main:
                sm.squash = 0.6

    def update_balls(self, dt):
        alive = []
        for b in self.balls:
            b["p"] += dt / b["dur"]
            if b["p"] >= 1.0:
                x, y = b["x1"], b["y1"]
                self.burst(x, y, 28)
                self.splats.append((x, y, self.t, random.uniform(0, 360)))
                self.builder.hit(x, y)          # can knock the head off a snowman you built
                for sm in self.snowmen:
                    if abs(x - sm.x) < 24 and sm.y - SM_FOOT + 4 < y < sm.y + 4:
                        self.start_hop(sm, 70, spin=True)
            else:
                alive.append(b)
        self.balls = alive

    def place_snowman(self, x, y):
        x = min(max(x, 30.0), self.W - 30.0)
        village = self.app.settings["village"]
        others = [s for s in self.snowmen if not s.main]
        if len(others) >= MAX_VILLAGE:
            oldest = others[0]
            self.burst(oldest.x, oldest.y - 40, 40, speed=160)
            self.snowmen.remove(oldest)
            del village[0]
        scarf = random.randrange(1, len(SCARVES))
        self.snowmen.append(Snowman(x, min(y, self.ground_y - 1.0), scarf, falling=True))
        village.append([round(x / self.W, 4), scarf])
        self.app.save()

    def clear_toys(self):
        self.builder.clear()
        for s in self.snowmen:
            if not s.main:
                self.burst(s.x, s.y - 40, 40, speed=160)
        self.snowmen = [s for s in self.snowmen if s.main]
        for s in self.strokes:
            s["exp"] = min(s["exp"], self.t + 0.8)
        np.minimum(self.grid, self.t, out=self.grid)
        self.stuck = {k: np.zeros(0, np.float32) for k in self.stuck}

    # ---------------- snow plow ----------------
    def snow_is_deep(self):
        return float(self.ground.h.mean()) > DEEP_SNOW * GROUND_MAX

    def peek_rect(self):
        """Where the waiting plow peeks in from the right edge."""
        x = self.W - 64 + 3 * math.sin(self.t * 2.2)
        return QRectF(x, self.ground_y - TRUCK_H + 4, 64, TRUCK_H)

    def call_plow(self):
        if self.truck is None:
            self.truck = {"x": float(self.W) + 6, "speed": 0.0, "berm": 0.0, "rot": 0.0, "puff": 0.0}

    def update_truck(self, dt):
        tr = self.truck
        if tr is None:
            return
        tr["speed"] = min(240.0, tr["speed"] + 400 * dt)   # pulls away smoothly
        tr["x"] -= tr["speed"] * dt
        tr["rot"] += math.degrees(tr["speed"] * dt / WHEEL_R)
        x = tr["x"]
        g = self.ground
        # scrape everything under and behind the blade
        a, b = g.col_at(x + 6), g.col_at(x + TRUCK_W)
        if b > a:
            seg = g.h[a:b + 1]
            removed = float(np.clip(seg - 0.4, 0, None).sum())
            if removed > 0:
                np.minimum(seg, 0.4, out=seg)
                g.dirty = True
                tr["berm"] += removed
                n = min(5, int(removed / 6) + (1 if random.random() < 0.6 else 0))
                bh = self.berm_height()
                self.add_crumbs(np.full(n, x - bh * 0.6) + np.random.uniform(-6, 4, n),
                                self.ground_y - np.random.uniform(bh * 0.6, bh + 4, n),
                                -np.random.uniform(120, 300, n), -np.random.uniform(60, 220, n),
                                np.random.uniform(1.2, 2.6, n))
        # the heap in front of the blade keeps spilling a little
        if tr["berm"] > 20 and random.random() < 0.5:
            self.add_crumbs(np.array([x - self.berm_height() * 0.8]), np.array([self.ground_y - 3.0]),
                            np.array([-random.uniform(30, 90)]), np.array([-random.uniform(20, 80)]),
                            np.array([random.uniform(1.4, 2.4)]))
        # exhaust
        tr["puff"] -= dt
        if tr["puff"] <= 0:
            tr["puff"] = 0.12
            self.exhaust.append([x + 66.5, self.ground_y - TRUCK_H + 6, random.uniform(10, 30), 0.0])
        # snowmen in the way hop over the truck
        for sm in self.snowmen:
            if not sm.falling and sm.hop is None and x - 12 < sm.x < x + 20:
                self.start_hop(sm, 118, spin=False)
        if x + TRUCK_W + self.berm_height() * 2 < -10:
            self.truck = None

    def berm_height(self):
        return min(30.0, 2.6 * math.sqrt(self.truck["berm"])) if self.truck else 0.0

    def update_exhaust(self, dt):
        for e in self.exhaust:
            e[0] += (e[2] + self.wind() * 0.3) * dt
            e[1] -= 26 * dt
            e[3] += dt
        self.exhaust = [e for e in self.exhaust if e[3] < 1.6]

    def draw_truck(self, p, fade):
        tr, t = self.truck, self.t
        if tr is None:
            if not self.snow_is_deep():
                return
            r = self.peek_rect()
            x, bob, rot = r.left(), 0.0, 0.0
        else:
            x, bob, rot = tr["x"], math.sin(t * 18) * 0.8, tr["rot"]
        top = self.ground_y - TRUCK_H + 4 + bob
        # headlight beam on the snow ahead
        beam = QPolygonF([QPointF(x + 30, top + 46), QPointF(x - 170, top + 30), QPointF(x - 170, top + 78)])
        g = QLinearGradient(QPointF(x + 30, 0), QPointF(x - 170, 0))
        g.setColorAt(0, QColor(255, 240, 190, 90))
        g.setColorAt(1, QColor(255, 240, 190, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawPolygon(beam)
        # snow heap pushed by the blade
        bh = self.berm_height()
        if bh > 1:
            heap = QPainterPath(QPointF(x + 14, self.ground_y + 1))
            heap.quadTo(QPointF(x + 8, self.ground_y - bh * 1.3), QPointF(x - bh * 0.5, self.ground_y - bh))
            heap.quadTo(QPointF(x - bh * 1.6, self.ground_y - bh * 0.7), QPointF(x - bh * 2.1, self.ground_y + 1))
            heap.closeSubpath()
            hg = QLinearGradient(0, self.ground_y - bh, 0, self.ground_y)
            hg.setColorAt(0, QColor(255, 255, 255))
            hg.setColorAt(1, QColor(214, 226, 248))
            p.setBrush(hg)
            p.setPen(QPen(QColor(140, 168, 212, 150), 1.0))
            p.drawPath(heap)
            p.setPen(Qt.PenStyle.NoPen)
        p.drawPixmap(QPointF(x, top), self.truck_pm)
        wpm, wo = self.wheel_pm
        for wx, wy in WHEELS:
            p.save()
            p.translate(x + wx, top + wy)
            p.rotate(-rot)
            p.drawPixmap(QPointF(-wo, -wo), wpm)
            p.restore()
        # blinking amber beacon
        on = (t * 3.0) % 1.0 < 0.5
        bx, by = x + 49, top + 5
        p.setBrush(QColor(255, 170, 30) if on else QColor(150, 90, 20))
        p.drawRoundedRect(QRectF(bx - 4, by - 4, 8, 6), 2, 2)
        if on:
            p.setOpacity(fade * 0.9)
            p.drawPixmap(QPointF(bx - 8, by - 9), self.glows[2])
            p.setOpacity(fade)
        pm, o = self.puff
        for ex, ey, _, age in self.exhaust:
            q = age / 1.6
            s = 0.18 + 0.5 * q
            p.setOpacity(fade * 0.55 * (1 - q))
            p.save()
            p.translate(ex, ey)
            p.scale(s, s)
            p.drawPixmap(QPointF(-o, -o), pm)
            p.restore()
        p.setOpacity(fade)

    # ---------------- snowmen ----------------
    def start_hop(self, sm, arc, spin):
        if sm.falling or sm.hop is not None:
            return
        sm.hop = {"p": 0.0, "dur": 0.5 + arc / 400, "arc": arc, "spin": spin}

    def update_snowmen(self, dt):
        for sm in self.snowmen:
            ground = self.ground.surface(sm.x)
            if sm.falling:
                sm.vy += 1500 * dt
                sm.y += sm.vy * dt
                if sm.y >= ground:
                    sm.y = ground
                    sm.falling = False
                    sm.vy = 0
                    sm.squash = 1.0
                    self.burst(sm.x, ground - 2, 22, speed=150, up=80)
            elif sm.hop is not None:
                hp = sm.hop
                hp["p"] = min(1.0, hp["p"] + dt / hp["dur"])
                q = hp["p"]
                sm.y = ground - hp["arc"] * 4 * q * (1 - q)
                sm.spin = 360 * q * q * (3 - 2 * q) if hp["spin"] else 0.0
                if q >= 1.0:
                    sm.hop = None
                    sm.spin = 0.0
                    sm.squash = 1.0
            else:
                sm.y = ground
            sm.squash = max(0.0, sm.squash - dt * 4)

    # ---------------- painting ----------------
    def paintEvent(self, _):
        if self.F is None or self.fade <= 0:
            return
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            fade = self.fade
            p.setOpacity(fade)
            F = self.F
            split = int(np.searchsorted(F["z"], 0.45))
            ox, oy = self.magic.flake_offsets(F["z"])                 # parallax: near flakes shift most
            sxa, ya = F["sx"] + ox, F["y"] + oy
            sx, ys = sxa.tolist(), ya.tolist()
            bs, cr, rot = F["b"].tolist(), F["c"].tolist(), F["rot"].tolist()
            zl = F["z"].tolist()
            self.magic.draw_aurora(p, fade)                           # rippling northern lights
            if self.scene:
                self.draw_scene(p, fade)                              # the living wallpaper
            self.draw_flakes(p, 0, split, sx, ys, bs, cr, rot, zl)   # far layer
            self.draw_strokes(p, fade)
            self.draw_stuck(p, fade)
            pile = self.ground
            if pile.dirty and self.t - pile.built_at > 0.1:
                pile.render(self.dpr)
                pile.built_at = self.t
            self.draw_pile(p, pile)
            if self.app.festive:
                self.draw_lights(p, pile, fade)
            self.draw_truck(p, fade)
            self.draw_splats(p, fade)
            self.builder.draw(p, fade)
            for sm in self.snowmen:
                self.draw_snowman(p, sm)
            self.draw_crumbs(p)
            self.draw_balls(p)
            self.draw_flakes(p, split, len(sx), sx, ys, bs, cr, rot, zl)   # near layer
            self.magic.draw_glitter(p, fade)
            self.magic.draw_trail(p, fade)                            # ice sparkles behind the cursor
        except Exception:
            log_exception()        # never let one drawing error take the whole app down
        finally:
            p.end()

    def draw_flakes(self, p, a, b, sx, ys, bs, cr, rot, zl):
        sprites, offs, H = self.sprites, self.offs, self.H
        for i in range(a, b):
            y = ys[i]
            if y < -20 or y > H + 20:
                continue
            if cr[i]:
                pm, o = self.crystal[1 if zl[i] > 0.92 else 0]
                p.save()
                p.translate(sx[i], y)
                p.rotate(rot[i])
                p.drawPixmap(QPointF(-o, -o), pm)
                p.restore()
            else:
                bi = bs[i]
                o = offs[bi]
                p.drawPixmap(QPointF(sx[i] - o, y - o), sprites[bi])

    @staticmethod
    def _frost_pens():
        pens = (QPen(QColor(150, 200, 255, 70), 13), QPen(QColor(200, 228, 255, 170), 7.5),
                QPen(QColor(255, 255, 255, 245), 3.5))
        for pen in pens:
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        return pens

    def _stroke_path(self, s):
        path = s["path"]
        if len(s["pts"]) == 1:
            path = QPainterPath(s["pts"][0])
            path.lineTo(s["pts"][0] + QPointF(0.1, 0))
        return path

    def _bake_stroke(self, s):
        """A finished drawing is rendered once into an image; thick glowing
        lines are too expensive to redraw every frame."""
        path = self._stroke_path(s)
        box = path.boundingRect().adjusted(-8, -8, 8, 8)
        pm = new_pixmap(box.width(), box.height(), self.dpr)
        q = aa_painter(pm)
        q.translate(-box.topLeft())
        for pen in self._frost_pens():
            q.setPen(pen)
            q.drawPath(path)
        q.end()
        s["pm"] = (pm, box.topLeft())

    def draw_strokes(self, p, fade):
        if not self.strokes:
            return
        t = self.t
        pens = None
        p.setBrush(Qt.BrushStyle.NoBrush)
        for s in self.strokes:
            a = max(0.0, min(1.0, (s["exp"] - t) / 6.0, (t - s["born"]) / 0.15 + 0.3))
            p.setOpacity(a * fade)
            if s is self.drawing:
                pens = pens or self._frost_pens()
                path = self._stroke_path(s)
                for pen in pens:
                    p.setPen(pen)
                    p.drawPath(path)
            else:
                if "pm" not in s:
                    self._bake_stroke(s)
                pm, at = s["pm"]
                p.drawPixmap(at, pm)
            # a few twinkles along the frost
            pts = s["pts"]
            k0 = int(t * 3) % 7
            for k in range(k0, len(pts), 7):
                tw = 0.5 + 0.5 * math.sin(t * 6 + k)
                if tw > 0.7:
                    pt = pts[k]
                    p.setPen(QPen(QColor(255, 255, 255, int(255 * tw)), 1.0))
                    p.drawLine(pt + QPointF(-4, 0), pt + QPointF(4, 0))
                    p.drawLine(pt + QPointF(0, -4), pt + QPointF(0, 4))
        p.setOpacity(fade)

    def draw_stuck(self, p, fade):
        S = self.stuck
        if not len(S["x"]):
            return
        t = self.t
        for x, y, b, e in zip(S["x"].tolist(), S["y"].tolist(), S["b"].tolist(), S["exp"].tolist()):
            pm, o = self.crumb_sprites[int(b)]
            p.setOpacity(fade * min(1.0, (e - t) / 6.0))
            p.drawPixmap(QPointF(x - o, y - o), pm)
        p.setOpacity(fade)

    def draw_pile(self, p, pile):
        if pile.fill.isEmpty() or not hasattr(pile, "image"):
            return
        pm, at = pile.image
        p.drawPixmap(at, pm)
        h = pile.h
        step = int(self.t * 1.6)
        p.setPen(Qt.PenStyle.NoPen)
        for i in range((step * 7) % 23, pile.n, 23):
            if h[i] > 3:
                a = 0.5 + 0.5 * math.sin(self.t * 5 + i)
                if a > 0.55:
                    x, y = pile.l + (i + 0.5) * COL, pile.t - float(h[i]) + 2.5
                    p.setBrush(QColor(255, 255, 255, int(255 * a)))
                    p.drawEllipse(QPointF(x, y), 1.1, 1.1)
                    p.setBrush(QColor(200, 225, 255, int(160 * a)))
                    p.drawRect(QRectF(x - 3.2, y - 0.35, 6.4, 0.7))
                    p.drawRect(QRectF(x - 0.35, y - 3.2, 0.7, 6.4))

    def draw_lights(self, p, pile, fade):
        t, top = self.t, pile.t
        x0, x1 = pile.l, pile.r
        if getattr(self, "wire", None) is None:      # the wire never changes: draw it once
            pm = new_pixmap(x1 - x0, 16, self.dpr)
            q = aa_painter(pm)
            path = QPainterPath(QPointF(0, 2))
            x = 0.0
            while x < x1 - x0:
                nx = min(x1 - x0, x + 32)
                path.quadTo(QPointF((x + nx) / 2, 11), QPointF(nx, 2))
                x = nx
            q.setPen(QPen(QColor(25, 70, 40, 210), 1.2))
            q.drawPath(path)
            q.end()
            self.wire = pm
        p.drawPixmap(QPointF(x0, top), self.wire)
        k = 0
        x = x0 + 16
        while x < x1 - 4:
            b = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 2.3 + k * 1.7))
            p.setOpacity(b * fade)
            p.drawPixmap(QPointF(x - 8, top + 1.5), self.glows[k % 4])
            k += 1
            x += 16
        p.setOpacity(fade)

    def draw_splats(self, p, fade):
        pm, o = self.splat_pm
        for x, y, born, ang in self.splats:
            age = self.t - born
            a = min(1.0, (4.0 - age) / 1.5)
            s = 0.6 + 0.4 * min(1.0, age * 12)
            p.save()
            p.setOpacity(a * fade)
            p.translate(x, y)
            p.rotate(ang)
            p.scale(s, s)
            p.drawPixmap(QPointF(-o, -o), pm)
            p.restore()
        p.setOpacity(fade)

    def draw_snowman(self, p, sm):
        blink = ((self.t + sm.blink_phase) % 4.3) < 0.13
        pm = self.snowman_pm(sm.scarf, blink)
        s = sm.squash
        p.save()
        p.translate(sm.x, sm.y)
        if sm.spin:
            p.translate(0, -SM_FOOT / 2)
            p.rotate(sm.spin)
            p.translate(0, SM_FOOT / 2)
        elif sm.hop is None and not sm.falling:
            p.rotate(math.sin(self.t * 1.4 + sm.blink_phase) * 2.0)
        p.scale(1 + 0.14 * s, 1 - 0.16 * s)
        p.drawPixmap(QPointF(-SM_W / 2, -SM_FOOT), pm)
        p.restore()

    def draw_crumbs(self, p):
        C = self.crumbs
        if not len(C["x"]):
            return
        for x, y, s in zip(C["x"].tolist(), C["y"].tolist(), C["s"].tolist()):
            pm, o = self.crumb_sprites[0 if s < 1.5 else (1 if s < 2.1 else 2)]
            p.drawPixmap(QPointF(x - o, y - o), pm)

    def draw_balls(self, p):
        pm, o = self.snowball
        for b in self.balls:
            q = b["p"]
            x = b["x0"] + (b["x1"] - b["x0"]) * q
            y = b["y0"] + (b["y1"] - b["y0"]) * q - b["arc"] * 4 * q * (1 - q)
            p.drawPixmap(QPointF(x - o, y - o), pm)


# ----------------------------------------------------------------------------
# App: tray menu, hotkey, desktop watching, power awareness
# ----------------------------------------------------------------------------
class SnowApp:
    def __init__(self, qapp: QApplication, today, demo=False, phase=None, clock=None):
        self.qapp = qapp
        self.first_run = not os.path.exists(CONFIG_FILE)     # someone just installed it
        self.settings = load_settings()
        self.today_override = today
        self.demo = demo
        self.phase_override = phase
        self.started_at = datetime.datetime.now()
        self.time_override = None
        if clock is not None:
            self.time_override = datetime.datetime.combine(today or datetime.date.today(), clock)
        self.phase = self.compute_phase()
        self.applied_phase = None
        self.cursor_applied = False
        if os.path.exists(CURSOR_MARKER):     # last run ended without restoring the cursor
            icecursor.restore()
            try:
                os.remove(CURSOR_MARKER)
            except OSError:
                pass
        atexit.register(self.cursor_off)
        self.paused = False
        self.on_desktop = False
        self.power = power_state()
        self.idle = False
        self.own_pid = os.getpid()
        self.refresh_season()
        self.overlay = SnowOverlay(self)
        self.apply_power()
        self.build_tray()

        self.hotkey_down = False
        self.hk = QTimer()
        self.hk.timeout.connect(self.poll_hotkey)
        self.hk.start(40)
        self.watch = QTimer()
        self.watch.timeout.connect(self.check_desktop)
        self.watch.start(150)
        self.house = QTimer()
        self.house.timeout.connect(self.housekeeping)
        self.house.start(1000)
        scr = QApplication.primaryScreen()
        scr.geometryChanged.connect(self.on_screen_changed)
        scr.availableGeometryChanged.connect(self.on_screen_changed)
        self.check_desktop()
        if self.first_run and not demo:
            QTimer.singleShot(800, self.welcome)

    def welcome(self):
        """First launch: put up the winter wallpaper (theirs is backed up) and say where things are."""
        try:
            self.set_wallpaper_mode(True)
        except Exception:
            log_exception()
        self.save()
        self.tray.showMessage(
            APP_NAME,
            "It's snowing on your desktop (press Win + D to see it). It hides whenever you use an app. "
            "Right-click the ❄ icon near the clock for options and 'How to play'.",
            self.tray.icon(), 9000)

    def today(self):
        return self.today_override or datetime.date.today()

    # ---- time of day ----
    def location(self):
        loc = self.settings.get("location")
        if isinstance(loc, (list, tuple)) and len(loc) == 2:
            return float(loc[0]), float(loc[1])
        return wallpaper.default_location()

    def now(self) -> datetime.datetime:
        """The current time (or the --time preview, which keeps ticking from that clock time)."""
        real = datetime.datetime.now()
        if self.time_override is None:
            return real
        return self.time_override + (real - self.started_at)

    def compute_phase(self) -> str:
        if self.phase_override:
            return self.phase_override
        lat, lon = self.location()
        return wallpaper.phase_at(self.now(), lat, lon)

    # ---- wallpaper ----
    def wallpaper_is_ours(self) -> bool:
        return wallpaper.is_ours(wallpaper.current_wallpaper(), CONFIG_DIR)

    def _physical_size(self):
        g = QApplication.primaryScreen().geometry()
        d = QApplication.primaryScreen().devicePixelRatio()
        return int(round(g.width() * d)), int(round(g.height() * d))

    def apply_phase_wallpaper(self, regenerate=False) -> bool:
        """Show the wallpaper for the current time of day (painting it if needed)."""
        os.makedirs(CONFIG_DIR, exist_ok=True)
        path = wall_path(self.phase)
        if regenerate or not os.path.exists(path):
            w, h = self._physical_size()
            wallpaper.generate(path, w, h, self.phase)
        ok = wallpaper.set_winter(CONFIG_DIR, path)
        if ok:
            self.applied_phase = self.phase
        return ok

    def enable_wallpaper(self) -> bool:
        w, h = self._physical_size()
        for ph in wallpaper.PHASE_NAMES:       # paint all four times of day up front
            wallpaper.generate(wall_path(ph), w, h, ph)
        return self.apply_phase_wallpaper()

    def set_wallpaper_mode(self, on: bool):
        try:
            if on:
                ok = self.enable_wallpaper()
            else:
                ok = wallpaper.restore_original(CONFIG_DIR) if self.wallpaper_is_ours() else True
            self.settings["wallpaper"] = bool(on) and ok
            self.save()
        except Exception:
            log_exception()
            self.settings["wallpaper"] = False
        if hasattr(self, "wall_action"):
            self.wall_action.setChecked(self.settings["wallpaper"])
        self.overlay.load_scene()

    def refresh_season(self):
        self.kind, self.days, self.season_factor = season(self.today())
        self.festive = self.kind == "christmas"

    def apply_power(self):
        fps, mult = {"ac": (60, 1.0), "battery": (30, 0.65), "saver": (24, 0.45)}[self.power]
        if self.idle:
            fps = min(fps, 20)
        W, H = self.overlay.W, self.overlay.H
        area = math.sqrt(W * H / (1920 * 1080))
        self.overlay.set_fps(fps)
        self.overlay.set_flake_count(AMOUNTS[self.settings["amount"]] * self.season_factor * mult * area)

    def screen_rect_physical(self):
        g = QApplication.primaryScreen().geometry()
        d = self.overlay.dpr
        return (int(g.left() * d), int(g.top() * d), int(g.right() * d + d), int(g.bottom() * d + d))

    def check_desktop(self):
        try:
            self.on_desktop = self.demo or desktop_is_clear(self.own_pid, self.screen_rect_physical())
            if self.on_desktop and not self.paused:
                self.overlay.appear()
                self.cursor_on()
            else:
                self.cursor_off()          # apps always get Windows' normal cursor back right away
                self.overlay.disappear()
        except Exception:
            log_exception()

    # ---- ice cursor ----
    def cursor_on(self):
        if self.cursor_applied or not self.settings.get("icecursor", True) or self.demo:
            return
        try:
            if not os.path.exists(CURSOR_PATH):
                os.makedirs(CONFIG_DIR, exist_ok=True)
                icecursor.write_cur(CURSOR_PATH)
            if icecursor.apply(CURSOR_PATH):
                self.cursor_applied = True
                open(CURSOR_MARKER, "w").close()
        except Exception:
            log_exception()

    def cursor_off(self):
        if not self.cursor_applied:
            return
        icecursor.restore()
        self.cursor_applied = False
        try:
            os.remove(CURSOR_MARKER)
        except OSError:
            pass

    def toggle_pause(self):
        self.paused = not self.paused
        self.pause_action.setChecked(self.paused)
        self.check_desktop()
        self.update_tooltip()

    def housekeeping(self):
        try:
            changed = False
            pw = power_state()
            if pw != self.power:
                self.power, changed = pw, True
            idle = idle_seconds() > 120
            if idle != self.idle:
                self.idle, changed = idle, True
            kind = self.kind
            self.refresh_season()
            if changed or kind != self.kind:
                self.apply_power()
            # dawn -> day -> dusk -> night, following the real sun
            self.phase = self.compute_phase()
            ours = bool(self.settings["wallpaper"]) and self.wallpaper_is_ours()
            if ours and self.phase != self.applied_phase:
                self.apply_phase_wallpaper()
                self.overlay.load_scene()
            # if you switch wallpapers in Windows Settings, the cabin/moon animations step aside
            elif (self.overlay.scene is not None) != ours or (
                    self.overlay.scene is not None and self.overlay.scene["phase"] != self.phase):
                self.overlay.load_scene()
            self.overlay.keep_on_top()
            self.update_tooltip()
        except Exception:
            log_exception()

    def poll_hotkey(self):
        ctrl_alt = key_down(VK_CONTROL) and key_down(VK_MENU)
        down = ctrl_alt and key_down(0x53)   # Ctrl + Alt + S
        if down and not self.hotkey_down:
            self.toggle_pause()
        self.hotkey_down = down
        plow = ctrl_alt and key_down(0x50)   # Ctrl + Alt + P
        if plow and not getattr(self, "plow_down", False):
            self.overlay.call_plow()
        self.plow_down = plow

    def on_screen_changed(self, *_):
        self.overlay.setup_screen()
        self.apply_power()

    def save(self):
        save_settings(self.settings)

    # ---- tray ----
    def build_tray(self):
        self.tray = QSystemTrayIcon(make_tray_icon())
        menu = QMenu()
        self.menu = menu
        self.pause_action = QAction("Pause snow    (Ctrl+Alt+S)", menu, checkable=True)
        self.pause_action.triggered.connect(lambda: self.toggle_pause())
        menu.addAction(self.pause_action)
        menu.addSeparator()

        amt = menu.addMenu("Snow amount")
        grp = QActionGroup(amt)
        for key, label in (("light", "Light flurries"), ("cozy", "Cozy"), ("blizzard", "Blizzard")):
            a = QAction(label, amt, checkable=True)
            a.setChecked(self.settings["amount"] == key)
            a.triggered.connect(lambda _=False, k=key: self.set_setting("amount", k))
            grp.addAction(a)
            amt.addAction(a)

        for key, label in (("snowman", "Snowman"), ("mouse", "Mouse breeze && shake gust"),
                           ("wildlife", "Wildlife (rabbit, fox, deer, robins)"),
                           ("icecursor", "Ice cursor (desktop only)"),
                           ("trail", "Sparkle trail"),
                           ("aurora", "Moving northern lights"),
                           ("parallax", "Parallax depth")):
            a = QAction(label, menu, checkable=True)
            a.setChecked(self.settings[key])
            a.triggered.connect(lambda checked, k=key: self.set_setting(k, checked))
            menu.addAction(a)

        self.wall_action = QAction("Winter wallpaper  (off = restore my old one)", menu, checkable=True)
        self.wall_action.setChecked(bool(self.settings["wallpaper"]))
        self.wall_action.triggered.connect(lambda checked: self.set_wallpaper_mode(checked))
        menu.addAction(self.wall_action)

        plow = QAction("Call the snow plow    (Ctrl+Alt+P)", menu)
        plow.triggered.connect(lambda: self.overlay.call_plow())
        menu.addAction(plow)

        lights = QAction("Remove tree lights", menu)
        lights.triggered.connect(self.remove_lights)
        menu.addAction(lights)

        clear = QAction("Clear drawings && snowman village", menu)
        clear.triggered.connect(self.clear_toys)
        menu.addAction(clear)

        help_menu = menu.addMenu("How to play")
        for line in ("Click a gift box:  take out a string of lights",
                     "Then click along a tree:  hang it (box or Esc to finish)",
                     "Click a light's hook point:  move it (drop on a box to remove)",
                     "Alt + move mouse:  roll a snowball (it grows)",
                     "Let go of Alt over another ball:  stack it into a snowman",
                     "Alt + click your snowman:  change its hat",
                     "Ctrl + move mouse:  draw frost", "Shift + click:  throw a snowball",
                     "Ctrl + Shift + click:  build a snowman", "Shake the mouse:  gust of wind",
                     "Hover a pine tree:  it drops its snow", "Hover the cabin:  stoke the fire",
                     "Hover the moon:  it glows",
                     "Deep snow?  Click the plow peeking in (or Ctrl+Alt+P)",
                     "Move near an animal:  it notices you and runs",
                     "Click a shooting star:  catch it and make a wish"):
            a = QAction(line, help_menu)
            a.setEnabled(False)
            help_menu.addAction(a)
        menu.addSeparator()
        auto = QAction("Start with Windows", menu, checkable=True)
        auto.setChecked(self.settings["autostart"])
        auto.triggered.connect(lambda checked: self.set_setting("autostart", checked))
        menu.addAction(auto)
        menu.addSeparator()
        quit_a = QAction("Quit", menu)
        quit_a.triggered.connect(self.quit)
        menu.addAction(quit_a)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.on_tray)
        self.tray.show()
        self.update_tooltip()

    def on_tray(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.toggle_pause()

    def clear_toys(self):
        self.settings["village"] = []
        self.overlay.clear_toys()      # also clears the snowmen you built
        self.save()

    def remove_lights(self):
        if self.overlay.decor is not None:
            self.overlay.decor.clear()
        else:
            self.settings["lights"] = []
            self.save()

    def set_setting(self, key, value):
        self.settings[key] = value
        self.save()
        if key == "amount":
            self.apply_power()
        elif key == "autostart":
            set_autostart(bool(value))
        elif key == "snowman":
            self.overlay.rebuild_snowmen()
        elif key == "wildlife":
            self.overlay.load_scene()
        elif key == "icecursor":
            if value:
                self.check_desktop()
            else:
                self.cursor_off()

    def update_tooltip(self):
        state = "paused" if self.paused else ("snowing on your desktop" if self.on_desktop else "waiting for the desktop")
        if self.kind == "countdown":
            extra = f"{self.days} days to Christmas, snow level {int(self.season_factor * 100)}%"
        elif self.kind == "christmas":
            extra = "Merry Christmas!"
        else:
            extra = "Happy holidays" if self.kind == "holidays" else "Let it snow"
        power = {"ac": "", "battery": " (battery mode)", "saver": " (low power mode)"}[self.power]
        wishes = int(self.settings.get("wishes", 0) or 0)
        wish = f"\nWishes caught: {wishes} ✨" if wishes else ""
        self.tray.setToolTip(f"{APP_NAME}: {state}{power}\n{extra}{wish}")

    def add_wish(self):
        self.settings["wishes"] = int(self.settings.get("wishes", 0) or 0) + 1
        self.save()
        self.update_tooltip()

    def quit(self):
        self.cursor_off()
        self.overlay.timer.stop()
        self.tray.hide()
        self.qapp.quit()


def log_exception():
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"--- {datetime.datetime.now()}\n{traceback.format_exc()}\n")
    except Exception:
        pass


def main():
    ap = argparse.ArgumentParser(description=APP_NAME)
    ap.add_argument("--date", help="pretend today is YYYY-MM-DD")
    ap.add_argument("--christmas", action="store_true", help="preview Christmas Day")
    ap.add_argument("--demo", action="store_true", help="snow even while apps are open (for recording)")
    ap.add_argument("--time", help="pretend the clock reads HH:MM (e.g. 23:40 to watch the cabin's bedtime)")
    ap.add_argument("--phase", choices=("dawn", "day", "dusk", "night"),
                    help="preview a time of day instead of following the real sun")
    ap.add_argument("--wallpaper", choices=("on", "off"),
                    help="on: use the winter wallpaper (your current one is backed up); off: restore it")
    args = ap.parse_args()
    today = None
    if args.christmas:
        today = datetime.date(datetime.date.today().year, 12, 25)
    elif args.date:
        today = datetime.date.fromisoformat(args.date)

    # PyQt closes the whole app on an unhandled error unless an excepthook is set:
    # log it instead, so a small bug can never make the snow disappear
    def _log_hook(etype, value, tb):
        try:
            os.makedirs(CONFIG_DIR, exist_ok=True)
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(f"--- {datetime.datetime.now()}\n{''.join(traceback.format_exception(etype, value, tb))}\n")
        except Exception:
            pass
    sys.excepthook = _log_hook

    kernel32.CreateMutexW(None, False, "LetItSnow_SingleInstance")
    if ctypes.get_last_error() == 183:   # already running
        return

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setApplicationName(APP_NAME)
    app.setWindowIcon(make_tray_icon())
    clock = datetime.time.fromisoformat(args.time) if args.time else None
    _snow = SnowApp(app, today, demo=args.demo, phase=args.phase, clock=clock)  # noqa: F841  (keep a reference)
    if args.wallpaper:
        _snow.set_wallpaper_mode(args.wallpaper == "on")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
