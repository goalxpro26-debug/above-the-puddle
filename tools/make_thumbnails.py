#!/usr/bin/env python3
"""Above the Puddle GD thumbnails from a real gameplay screenshot.
JPG only; exact sizes 512x384 / 512x512 / 200x120 / 1280x720 /
1280x550; no squeezing (crops match target aspect exactly). A bold
outlined ABOVE THE PUDDLE title sits in its own band above the
gameplay crop on 512x384, 512x512 and 1280x720. The 1280x550
thumbnail carries no title. The 200x120 thumbnail is a gameplay
crop only: no added text, logo or buttons, framed on the central
play area to avoid the HUD.
Usage: python3 tools/make_thumbnails.py [source.png]
Default source: verify/11-thumb-source.png."""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
OUT = os.path.join(PROJ, "dist", "gd-upload")
TITLE = "ABOVE THE PUDDLE"
BAND_BG = (18, 42, 52)
TITLE_FILL = (252, 244, 220)
TITLE_OUTLINE = (190, 82, 42)


def crop_exact(im, frac_box, tw, th):
    """Crop frac_box of im, trimmed to the tw:th aspect, resized
    to exactly tw x th. Trimming is centered; nothing is squeezed."""
    W, H = im.size
    x0, y0, x1, y1 = (int(frac_box[0] * W), int(frac_box[1] * H),
                      int(frac_box[2] * W), int(frac_box[3] * H))
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(W, x1), min(H, y1)
    w, h = x1 - x0, y1 - y0
    want = tw / th
    if w / h > want:
        nw = max(1, int(round(h * want)))
        cx = (x0 + x1) // 2
        x0 = min(max(0, cx - nw // 2), W - nw)
        x1 = x0 + nw
    else:
        nh = max(1, int(round(w / want)))
        cy = (y0 + y1) // 2
        y0 = min(max(0, cy - nh // 2), H - nh)
        y1 = y0 + nh
    return im.crop((x0, y0, x1, y1)).resize((tw, th), Image.LANCZOS)


def load_font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def add_title(body, w, h, band_h):
    """Paste the gameplay body (already w x h-band_h) under a title
    band and draw the bold outlined title inside the band, never
    over the gameplay."""
    canvas = Image.new("RGB", (w, h), BAND_BG)
    canvas.paste(body, (0, band_h))
    d = ImageDraw.Draw(canvas)
    fs = int(min(w * 0.085, band_h * 0.72))
    while fs > 10:
        font = load_font(fs)
        stroke = max(2, fs // 9)
        width = d.textbbox((0, 0), TITLE, font=font,
                           stroke_width=stroke)[2]
        if width <= int(w * 0.96):
            break
        fs = int(fs * 0.92)
    d.text((w // 2, band_h // 2), TITLE, font=font, anchor="mm",
           fill=TITLE_FILL, stroke_width=stroke,
           stroke_fill=TITLE_OUTLINE)
    return canvas


def main():
    if len(sys.argv) > 1:
        src = sys.argv[1]
    else:
        src = os.path.join(PROJ, "verify", "11-thumb-source.png")
    if not os.path.exists(src):
        print("no source screenshot at " + src +
              "; capture verify/11-thumb-source.png first")
        return 1
    im = Image.open(src).convert("RGB")
    print("source", src, im.size)
    os.makedirs(OUT, exist_ok=True)
    jobs = [
        # name, w, h, frac crop box, title band height or None
        ("thumb-512x384.jpg", 512, 384, (0.02, 0.05, 0.98, 0.98), 62),
        ("thumb-512x512.jpg", 512, 512, (0.08, 0.04, 0.92, 0.98), 68),
        ("thumb-1280x720.jpg", 1280, 720, (0.0, 0.03, 1.0, 0.99), 110),
        ("thumb-1280x550.jpg", 1280, 550, (0.0, 0.08, 1.0, 0.96), None),
        # One garment card close-up: no text, logo or buttons in
        # frame (name above and LEN label below are cropped out).
        ("thumb-200x120.jpg", 200, 120, (0.735, 0.165, 0.86, 0.365), None),
    ]
    for name, w, h, box, band_h in jobs:
        if band_h is not None:
            body = crop_exact(im, box, w, h - band_h)
            out = add_title(body, w, h, band_h)
        else:
            out = crop_exact(im, box, w, h)
        assert out.size == (w, h), (name, out.size)
        path = os.path.join(OUT, name)
        out.save(path, "JPEG", quality=90)
        print(name, out.size, os.path.getsize(path), "bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
