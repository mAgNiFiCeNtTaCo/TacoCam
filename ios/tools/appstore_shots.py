"""App Store screenshots: the app's real screen from the simulator, with a real camera picture under the buttons.

The simulator has no camera, so `.github/workflows/ios-screenshots.yml` shoots each screen twice, with the preview
area plain black and plain white. From the pair this works out how see-through every pixel of the buttons and text
is, then lays them over the camera picture the way the phone shows it (fitted to the screen width, centred).

    python ios/tools/appstore_shots.py <folder with *-black.png / *-white.png> <wide.png> <close.png> <out folder>

The camera pictures are 1080x1920 portrait frames from the phone (a "Save last 30 s" clip). They stay out of git.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

# App Store Connect's "iPhone with Dynamic Island (medium display)" size (6.1"/6.3"), asked for in 2026-12
APPSTORE_SIZE = (1206, 2622)
# screen name -> which camera picture sits behind it
SCREENS = {"wide": "wide", "close": "close", "settings": "wide"}


def camera_layer(picture, size):
    """The phone's preview: the picture fitted inside the screen (resizeAspect), black around it."""
    w, h = size
    pic = Image.open(picture).convert("RGB")
    scale = min(w / pic.width, h / pic.height)
    pw, ph = round(pic.width * scale), round(pic.height * scale)
    base = Image.new("RGB", size, "black")
    base.paste(pic.resize((pw, ph), Image.LANCZOS), ((w - pw) // 2, (h - ph) // 2))
    return np.asarray(base, dtype=np.float32)


def composite(on_black, on_white, base):
    b = np.asarray(Image.open(on_black).convert("RGB"), dtype=np.float32)
    w = np.asarray(Image.open(on_white).convert("RGB"), dtype=np.float32)
    # over black: B = a*C; over white: W = a*C + (1-a)*255  ->  1-a = (W-B)/255
    see_through = np.clip((w - b).mean(axis=2, keepdims=True) / 255.0, 0, 1)
    out = np.clip(b + see_through * base, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def main(ui_dir, wide, close, out_dir):
    ui_dir, out_dir = Path(ui_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    pictures = {"wide": wide, "close": close}
    for n, (screen, pic) in enumerate(SCREENS.items(), 1):
        black, white = ui_dir / f"{screen}-black.png", ui_dir / f"{screen}-white.png"
        size = Image.open(black).size
        img = composite(black, white, camera_layer(pictures[pic], size))
        img = img.resize(APPSTORE_SIZE, Image.LANCZOS)
        dst = out_dir / f"{n}-{screen}.png"
        img.save(dst)
        print(dst, img.size)


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
