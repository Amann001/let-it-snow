# ❄ Let It Snow

**A living winter desktop for Windows.** Snow falls, the northern lights ripple, a fox trots by,
and you can roll snowballs into a snowman. It only appears on your desktop and fades away
the moment you open an app, so it never gets in the way of your work.

![Let It Snow](assets/screenshot.jpg)

## ⬇ Download

**[Download LetItSnow.exe](https://github.com/Amann001/let-it-snow/releases/latest/download/LetItSnow.exe)**
(Windows 10/11, one file, nothing to install). See all versions on the [Releases page](https://github.com/Amann001/let-it-snow/releases).

1. Double-click `LetItSnow.exe`.
2. Windows may say "Windows protected your PC" because the app isn't code-signed. Click **More info**, then **Run anyway**.
3. Press **Win + D** to see your desktop. Right-click the ❄ icon near the clock for settings.

The 30-second demo video is attached to the release too.

## What's in it

- **Snow** in three depth layers that piles up along the taskbar, and a **snow plow** to clear it
- **Northern lights** computed as a light field, with occasional outbursts
- **Day and night** following your real sunrise and sunset: dawn, day, dusk, night
- **Wildlife** that reacts to your cursor: a deer, a fox, a rabbit, robins, and an owl whose eyes follow you
- **Cabin life**: someone walks past the windows, a candle flickers, and the lights go out at bedtime
- **An ice-crystal cursor** with a sparkle trail (desktop only)

## Things to try

| Do this | What happens |
|---|---|
| Hold **Alt** + move the mouse | Roll a snowball that grows as it picks up snow |
| Let go of **Alt** over another ball | Stack it, and build a snowman as tall as you like |
| **Alt** + click a snowman | Change its hat |
| Click a **gift box** by the cabin | Take out a string of lights, then click along a tree to hang them |
| **Shift** + click | Throw a snowball |
| **Ctrl** + move the mouse | Draw glowing frost |
| Click a **shooting star** | Make a wish |
| Hover the owl, the trees, the cabin, the moon | They react |
| Shake the mouse | A gust of wind |
| **Ctrl + Alt + S** | Pause or resume |

## Light on your laptop

About 1 to 3% CPU while you're looking at the desktop, and 0% while you work: as soon as an app
is open, it stops completely. On battery it drops to 30 fps automatically.

## Uninstall

Right-click the ❄ icon, untick **Winter wallpaper** (your old wallpaper comes back) and
**Start with Windows**, then choose **Quit**. Delete the exe and the `.letitsnow` folder in your user folder.

## Run from source

```powershell
pip install PyQt6 numpy
pythonw let_it_snow/snow.py
```

More detail on how it works is in [let_it_snow/README.md](let_it_snow/README.md).

### Build it yourself

```powershell
pip install pyinstaller imageio-ffmpeg
python tools/build_exe.py                 # -> release/LetItSnow.exe
python tools/render_demo.py demo          # -> demo/LetItSnow_demo.mp4
```

The promo video is a [Remotion](https://www.remotion.dev) project in `promo/`. Its footage is
rendered from the real app with `tools/render_demo.py --clean --scale 1.6` into `promo/public/footage/`.

Built with Python, PyQt6 and NumPy.

## License

[MIT](LICENSE): free to use, modify and share.
