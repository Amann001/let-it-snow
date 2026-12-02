# ❄ Let It Snow

Cozy, interactive snow for your Windows desktop.

It **only snows on a clear desktop**. When you open or switch to any app, the
snow fades out in a quarter of a second and the app stops working completely,
so it never gets in the way of your work. When you're back on the desktop
(minimize everything or press `Win + D`), it fades back in.

## Run it

```powershell
pip install PyQt6 numpy
pythonw snow.py
```

`pythonw` runs it without a console window. Look for the ❄ icon near the clock.

Or just download **`release/LetItSnow.exe`**. It's a single file and no Python is needed.

### Build the exe and the demo video yourself

```powershell
pip install pyinstaller imageio-ffmpeg
python tools/build_exe.py          # -> release/LetItSnow.exe
python tools/render_demo.py demo   # -> demo/LetItSnow_demo.mp4 (30 s, 1080p, 60 fps)
```

The demo is rendered frame by frame from the real app with a virtual clock and a
scripted cursor, so it's perfectly smooth and shows nothing from your own desktop.

## Play with it

| Do this | What happens |
|---|---|
| Hold **Alt** + move the mouse | Roll a snowball along the snow. It grows the farther it rolls and really picks up snow, leaving a groove. Let go of Alt to leave it there, or hold Alt over it again to keep rolling |
| Let go of **Alt** over another ball | It's lifted on top. Stack as many as you like: with two or more balls it gets a face, arms, buttons and a scarf. A bigger ball on a smaller one rolls off, like in real life |
| **Alt** + click your snowman | Change its hat: top hat, bobble beanie, earmuffs or none |
| **Ctrl** + move the mouse | Draw glowing frost. Falling snow sticks to your drawing, and it melts after ~30 s |
| **Shift** + click | The snowman throws a snowball at that spot. Hit a snowman and it spins, or knock the head off one you built |
| **Ctrl + Shift** + click | Drop a new snowman with a random scarf. Build a village of up to 7 (it's remembered) |
| Move the mouse near snow | Flakes drift away from your warm cursor |
| **Shake** the mouse left-right | A gust blows away the snow, your drawings and the stuck flakes |
| Snow piled up deep? Click the **snow plow** peeking in at the right edge (or **Ctrl + Alt + P**) | It drives across with headlights and a blinking beacon, pushes a heap of snow with its blade, and leaves the taskbar clean. Snowmen hop over it |
| **Ctrl + Alt + S** | Pause / resume from anywhere |

## The living wallpaper

`pythonw snow.py --wallpaper on` (or the tray menu) sets a moonlit winter scene
as your wallpaper: northern lights, snowy mountains, pine forests and a log
cabin. It's painted from code, so the app knows where everything is and brings
it to life on the desktop:

| Do this | What happens |
|---|---|
| Just watch | Chimney smoke, flickering firelight, twinkling roof lights and stars, shooting stars |
| Hover over a pine tree | It drops the snow off its branches |
| Hover over the cabin | The fire gets stoked: brighter windows, more smoke |
| Hover over the moon | It glows |

### Day and night

The scene comes in four versions, dawn, day, dusk and night, and switches by
itself at your real sunrise and sunset. These are calculated offline with the NOAA
solar formulas. The location defaults to one guessed from your time zone (New Delhi for IST); set
`"location": [lat, lon]` in `settings.json` to use your own. Stars, shooting stars and
the aurora come out at night, the cabin's firelight glows from dusk to dawn, and
in the daytime the sun glows when you hover over it. Preview any phase with `--phase dawn|day|dusk|night`.

### Magic touches

| Effect | When | What it does |
|---|---|---|
| 🧊 Ice cursor | on the desktop | Your arrow becomes a frosted ice crystal with a tiny snowflake charm. Windows' normal cursor comes back the moment you open an app |
| ✨ Sparkle trail | on the desktop | Tiny ice glints and frost dust flicker and fade behind the cursor as you move |
| 🌌 Northern lights | night (faintly at dusk) | Realistic aurora curtains sweep across the whole sky: a bright green lower edge fading into teal and violet, shimmering rays, folds that glow, and an occasional outburst where it flares up and dances faster |
| 🌠 Wish on a shooting star | night | Click a shooting star as it passes and it bursts into gold and pastel glitter. Your wish count is in the tray tooltip |
| 🪟 Parallax depth | always | Moving the mouse shifts the snow and sky by depth: near flakes move most, the aurora barely moves |

Each one can be switched off in the tray menu.

### Wildlife

| Animal | When | What it does |
|---|---|---|
| 🐇 Rabbit | any time | Hops across the snow leaving footprints. Get close and it sits up, then dashes off |
| 🦊 Fox | dawn, dusk, night | Trots along the hillside, stops to sniff. Looks at your cursor, then runs |
| 🦌 Deer | dawn, dusk, night | Grazes at the forest edge. Come close and it leaps away into the trees |
| 🐦 Robins | dawn, day, dusk | Perch on the fence. Hover and they flutter off, then come back later |
| 🦉 Owl | dusk, night | Sits on a branch of the tall pine. Its glowing eyes follow your cursor and it blinks and tilts its head. Hover and it fluffs up, flaps, swivels its head and drops a feather |

### Decorate the trees yourself

Two gift boxes sit in the snow in front of the cabin: **red** holds multicolour lights,
**green** holds warm-white fairy lights. Hover over one and its lid pops open with a glow.

1. **Click a gift box** to take out a string of lights. The glowing end follows your cursor.
2. **Click points along any tree** to hang it, zig-zagging to wrap it. The wire sags naturally
   between points, bulbs appear along it, and you see a live preview before each click.
3. **Click the box again, or press Esc,** to finish. Hang as many strings as you like.

To adjust, **click any hook point** to pick it up, then click to drop it somewhere else. Drop it on a
gift box instead to remove that point. "Remove tree lights" in the tray menu clears them all.
Your decorations are saved.

### Life in the cabin

- Someone walks past the windows every half-minute or so, sometimes stopping to look out.
- A candle on the windowsill gets lit with a little match flare, and flickers all evening.
- **Bedtime follows your real clock:** the right window goes dark at 11:30 pm, the left at 11:45, and at
  midnight the candle and roof lights go out and the chimney smoke slows to a trickle. The cabin sleeps until dawn.
- Hover over the sleeping cabin and someone wakes up and switches a light on for a few seconds.
- Preview bedtime any time with `python snow.py --time 23:40`.

Footprints fade after about 40 seconds. Turn the animals off with "Wildlife" in the tray menu.

Your previous wallpaper is backed up first (to `%APPDATA%\LetItSnow`). Turn off
"Winter wallpaper" in the tray menu, or run `pythonw snow.py --wallpaper off`,
to get it back.

## Tray menu (right-click the ❄ icon)

- Pause snow
- Snow amount: Light flurries / Cozy / Blizzard
- Snowman on/off, mouse breeze & gust on/off
- Winter wallpaper (off = restore your old one)
- Clear drawings & snowman village
- How to play
- Start with Windows (off by default)
- Quit

## Seasonal touches

- **December countdown:** the snow starts light on Dec 1 and gets heavier every day until Christmas.
- **Christmas Day:** twinkling fairy lights along the taskbar.
- Hover over the tray icon to see how many days are left.

Preview flags: `--christmas`, `--date 2026-12-10`, and `--demo` (snows even
over open apps, handy for recording a clip for LinkedIn).

## Easy on your laptop

| Situation | Frame rate | Snow amount | CPU (i5-13450HX) |
|---|---|---|---|
| Any app open | stopped | none | ~0% |
| Desktop, plugged in | 60 fps | full | ~2% |
| Desktop, on battery | 30 fps | 65% | ~1% |
| Battery saver on | 24 fps | 45% | ~1% |
| No input for 2 min | 20 fps | same | lower |

- Clicks and typing always pass straight through to the desktop.
- Nothing is installed. Settings, the wallpaper and its backup live in `%USERPROFILE%\.letitsnow`
  (not AppData, because packaged apps get AppData redirected somewhere Explorer can't see).
- Only one copy can run at a time.

## How it works

- **Overlay:** a full-screen, always-on-top, click-through layered window
  (`WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE`), drawn with PyQt6.
- **Desktop detection:** every 150 ms it walks the Win32 window stack (`EnumWindows`) from the
  top down to the desktop (`Progman`). Any real app window above the desktop, or an active window
  other than the desktop or taskbar, makes the snow fade out and the frame timer stop.
- **Particles:** numpy arrays with three depth layers, sway, wind gusts, and a cursor force field.
  Only near flakes land, so the far layer reads as distant snow.
- **Snow pile:** a height map with little avalanches between neighbouring columns, a capped
  rounded profile and slow melting. It's rendered into a cached image at 10 Hz rather than every frame.
- **Snow sticking to drawings:** each frost stroke is rasterised into a coarse grid of
  "expires at" timestamps, so checking every flake against every drawing is a single vectorised lookup.
- **Procedural wallpaper** (`wallpaper.py`): mountains from midpoint displacement, aurora curtains
  from thousands of gradient strokes, pines, the cabin and the moon, all painted with QPainter at
  your screen's resolution. It writes a layout file alongside the image, so the overlay can place
  smoke, firelight and hover zones exactly, even with display scaling. It's set with
  `SystemParametersInfoW`, after the original wallpaper and fit settings are backed up.
- **Day/night:** every phase is painted with the same random seed, so the shapes are identical
  and only the light changes. That keeps the animals, smoke and hover zones lined up in all four.
- **Wildlife** (`wildlife.py`): each animal is a small state machine (walk / sniff / look / run,
  graze / alert / startle / leap, and so on) with a few pre-rendered poses drawn in vector shapes,
  walking along ground lines exported from the wallpaper's layout file.
- **Aurora** (`aurora.py`): computed as a light field over the sky with numpy (240×112). Each of three
  curtains has a sine-wave lower edge, an exponential upward falloff, fold brightening from the
  edge's slope, and ray structure from scrolling smoothed noise. Three intensity channels
  (green base, coloured tops, pink fringe) are combined into a premultiplied image 10 times a
  second, smoothly upscaled into a half-resolution cache, and stretched into place each frame (about 2 ms).
- **Ice cursor** (`icecursor.py`): drawn with QPainter at 32/40/48/64 px and written out as a
  real multi-size Windows `.cur` file (32-bit DIB entries). It's swapped in with `SetSystemCursor`
  only while the snow is showing, and reloaded with `SPI_SETCURSORS` the moment you leave the
  desktop or quit. A marker file means a crash can't leave it stuck: the next start restores it.
- **Parallax:** the cursor's position (smoothed) offsets each layer in proportion to its depth.
  It's purely visual, so the snow physics are untouched.
- **Battery awareness:** `GetSystemPowerStatus` and `GetLastInputInfo` pick the frame rate and
  number of flakes.
- **Performance work:** profiling showed that big antialiased paths (text, thick strokes, a
  full-width wire) dominated each frame, so they're drawn once into images and reused.
  That took it from ~95% of a core down to ~30–40% at 60 fps.
