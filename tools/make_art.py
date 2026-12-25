#!/usr/bin/env python3
"""Above the Puddle original art, drawn in code with PIL. No AI images.

Kazakhstan steppe power-plant town at dusk: deep teal sky, amber
windows, steppe-gold ground, big sky-reflecting puddles, a clothesline
of bright garments. Family of four + eight long patterned garments for
the dress-up / DIY loop. Supersampled for anti-aliasing.
Outputs PNGs into art/ plus art/atlas.atlas."""
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ART = os.path.join(ROOT, "art")
os.makedirs(ART, exist_ok=True)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
rng = random.Random(20261225)

OUTLINE = (28, 34, 38, 255)


def canvas(w, h, s=3):
    return Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)), s


def finish(img, w, h, name):
    out = img.resize((w, h), Image.LANCZOS)
    out.save(os.path.join(ART, name), optimize=True)
    print(name, out.size, os.path.getsize(os.path.join(ART, name)))
    return out


def sc(box, s):
    return [v * s for v in box]


def ell(d, box, s, **kw):
    d.ellipse(sc(box, s), **kw)


def rrect(d, box, s, radius, **kw):
    d.rounded_rectangle(sc(box, s), radius=radius * s, **kw)


def line(d, pts, s, **kw):
    d.line([(x * s, y * s) for x, y in pts], **kw)


def poly(d, pts, s, **kw):
    d.polygon([(x * s, y * s) for x, y in pts], **kw)


def shade(col, f):
    return tuple(max(0, min(255, int(c * f))) for c in col[:3]) + (255,)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def vgradient(img, s, y0, y1, top, bottom, x0=0, x1=None):
    d = ImageDraw.Draw(img)
    w = img.size[0] // s if x1 is None else x1
    for y in range(int(y0), int(y1)):
        t = (y - y0) / max(1, (y1 - y0))
        d.line([(x0 * s, y * s), (w * s, y * s)],
               fill=mix(top, bottom, t), width=s)


def speckle(img, s, box, n, colors, rmax=2.2):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    x0, y0, x1, y1 = box
    for _ in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        r = rng.uniform(0.6, rmax)
        ell(d, [x - r, y - r, x + r, y + r], s,
            fill=rng.choice(colors))
    img.alpha_composite(layer)


def glow(img, s, cx, cy, r, color=(255, 176, 80), alpha=110):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    ell(d, [cx - r, cy - r, cx + r, cy + r], s, fill=color + (alpha,))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.55 * s))
    img.alpha_composite(layer)


def blob_pts(cx, cy, rx, ry, wob=0.16, seed=1):
    r = random.Random(seed)
    pts = []
    for i in range(28):
        a = i / 28 * 2 * math.pi
        k = 1 + wob * math.sin(a * 3 + seed) + r.uniform(-0.05, 0.05)
        pts.append((cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts


def draw_puddle(img, s, cx, cy, rx, ry, seed=1, streaks=7):
    """Sky-reflecting puddle: teal gradient blob, amber window streaks,
    pale rim highlight, ripple arcs."""
    pts = blob_pts(cx, cy, rx, ry, seed=seed)
    # wet dark earth halo
    halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
    poly(ImageDraw.Draw(halo),
         blob_pts(cx, cy + ry * 0.12, rx * 1.12, ry * 1.25, seed=seed),
         s, fill=(52, 44, 34, 150))
    img.alpha_composite(halo)
    # gradient body via mask
    mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(mask)
    md.polygon([(x * s, y * s) for x, y in pts], fill=255)
    grad = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vgradient(grad, s, cy - ry, cy + ry, (54, 124, 140), (18, 62, 80),
              x0=int(cx - rx), x1=int(cx + rx))
    img.paste(grad, (0, 0), mask)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # amber reflection streaks (wobbly vertical dashes)
    r = random.Random(seed * 7 + 3)
    for _ in range(streaks):
        x = cx + r.uniform(-rx * 0.75, rx * 0.75)
        top = cy - ry * r.uniform(0.1, 0.55)
        ln = ry * r.uniform(0.7, 1.3)
        col = r.choice([(255, 186, 92, 130), (255, 214, 140, 110),
                        (240, 150, 80, 110)])
        steps = 5
        for k in range(steps):
            yy = top + ln * k / steps
            xx = x + math.sin(k * 1.7 + seed) * 3
            wdt = r.uniform(2, 7) * (1 - k / (steps * 1.6))
            line(d, [(xx - wdt, yy), (xx + wdt, yy)], s, fill=col,
                 width=max(1, int(2 * s)))
    # pale sky sheen band + rim
    line(d, pts + [pts[0]], s, fill=(196, 230, 232, 150), width=2 * s)
    for k in range(3):
        rr = 0.35 + k * 0.2
        d.arc(sc([cx - rx * rr, cy - ry * rr, cx + rx * rr,
                  cy + ry * rr], s), 200, 330,
              fill=(220, 242, 244, 85), width=2 * s)
    img.alpha_composite(layer)


# ---------------------------------------------------------- background --
def cooling_tower(d, s, cx, base, w, h, body, rim):
    """Hyperboloid cooling tower silhouette with rim + shading."""
    pts_l, pts_r = [], []
    for i in range(17):
        t = i / 16                      # 0 bottom -> 1 top
        y = base - t * h
        half = w / 2 * (1 - 0.34 * math.sin(t * math.pi * 0.72))
        if t > 0.9:
            half = w / 2 * 0.72
        pts_l.append((cx - half, y))
        pts_r.append((cx + half, y))
    poly(d, pts_l + pts_r[::-1], s, fill=body)
    # lit right edge + shadow left
    line(d, pts_r, s, fill=rim, width=3 * s)
    line(d, pts_l, s, fill=shade(body, 0.72), width=4 * s)
    # top rim ellipse (opening)
    top_half = w / 2 * 0.72
    ell(d, [cx - top_half, base - h - 7, cx + top_half, base - h + 7],
        s, fill=shade(body, 1.25), outline=rim, width=2 * s)
    ell(d, [cx - top_half * 0.8, base - h - 4, cx + top_half * 0.8,
            base - h + 4], s, fill=shade(body, 0.6))
    # horizontal banding
    for t in (0.25, 0.5, 0.75):
        y = base - t * h
        half = w / 2 * (1 - 0.34 * math.sin(t * math.pi * 0.72))
        line(d, [(cx - half, y), (cx + half, y)], s,
             fill=shade(body, 0.85), width=2 * s)


def house(d, s, x, base, w, h, wall, roof, win_cols=2, seed=1):
    r = random.Random(seed)
    d.rectangle(sc([x, base - h, x + w, base], s), fill=wall)
    # side shading
    d.rectangle(sc([x + w * 0.72, base - h, x + w, base], s),
                fill=shade(wall, 0.82))
    poly(d, [(x - 8, base - h), (x + w / 2, base - h - h * 0.52),
             (x + w + 8, base - h)], s, fill=roof)
    line(d, [(x - 8, base - h), (x + w / 2, base - h - h * 0.52)], s,
         fill=shade(roof, 1.35), width=3 * s)
    # chimney
    d.rectangle(sc([x + w * 0.68, base - h - h * 0.55,
                    x + w * 0.68 + 12, base - h - h * 0.2], s),
                fill=shade(wall, 0.7))
    for i in range(win_cols):
        wx = x + 14 + i * (w - 40) / max(1, win_cols - 1) if win_cols > 1 \
            else x + w / 2 - 11
        lit = r.random() < 0.85
        col = (255, 196, 104, 255) if lit else (30, 58, 70, 255)
        rrect(d, [wx, base - h + 16, wx + 22, base - h + 44], s, 2,
              fill=col, outline=(24, 30, 34, 255), width=3 * s)
        line(d, [(wx + 11, base - h + 16), (wx + 11, base - h + 44)], s,
             fill=(24, 30, 34, 255), width=2 * s)
        line(d, [(wx, base - h + 30), (wx + 22, base - h + 30)], s,
             fill=(24, 30, 34, 255), width=2 * s)
    # door
    rrect(d, [x + w / 2 - 11, base - 42, x + w / 2 + 11, base], s, 3,
          fill=shade(roof, 0.9), outline=(24, 30, 34, 255), width=2 * s)


def background():
    W, H = 1136, 640
    img, s = canvas(W, H, s=2)
    d = ImageDraw.Draw(img)
    horizon = 392
    # Dusk sky: deep teal -> teal -> amber band at horizon.
    for y in range(horizon):
        t = y / horizon
        if t < 0.62:
            col = mix((13, 46, 62), (30, 96, 110), t / 0.62)
        elif t < 0.86:
            col = mix((30, 96, 110), (196, 118, 72), (t - 0.62) / 0.24)
        else:
            col = mix((196, 118, 72), (244, 176, 96), (t - 0.86) / 0.14)
        d.line([(0, y * s), (W * s, y * s)], fill=col, width=s)
    # Stars fading in up top + crescent moon.
    for _ in range(130):
        x, y = rng.uniform(0, W), rng.uniform(0, 190)
        a = int(200 * (1 - y / 210))
        r = rng.uniform(0.8, 1.8)
        ell(d, [x - r, y - r, x + r, y + r], s,
            fill=(240, 246, 240, max(0, a)))
    glow(img, s, 1006, 74, 46, color=(240, 238, 210), alpha=70)
    d = ImageDraw.Draw(img)
    ell(d, [978, 46, 1034, 102], s, fill=(246, 240, 214, 255))
    ell(d, [992, 40, 1042, 94], s, fill=(18, 58, 74, 255))
    # Cloud bands (dark teal with amber under-rim).
    for cx, cy, cw in [(210, 92, 380), (560, 58, 430), (880, 140, 340),
                        (360, 168, 300), (70, 210, 260)]:
        for k in range(6):
            x = cx - cw // 2 + k * cw // 6
            ell(d, [x, cy - 20 + (k % 2) * 12, x + 150, cy + 22], s,
                fill=(24, 70, 86, 255))
        for k in range(6):
            x = cx - cw // 2 + k * cw // 6
            ell(d, [x + 18, cy - 24 + (k % 2) * 12, x + 120,
                    cy - 2 + (k % 2) * 12], s, fill=(34, 88, 104, 255))
    # Distant steppe ridge.
    poly(d, [(0, horizon), (0, 356), (220, 338), (470, 358),
             (720, 340), (960, 356), (W, 344), (W, horizon)], s,
         fill=(44, 74, 74, 255))
    # ---- Power plant (left-center distance) ----
    plant_base = horizon + 6
    body = (58, 82, 92, 255)
    # main hall with amber window grid
    d.rectangle(sc([96, 300, 470, plant_base], s), fill=(46, 68, 78, 255))
    d.rectangle(sc([96, 288, 470, 302], s), fill=(34, 52, 62, 255))
    for row in range(3):
        for col_i in range(11):
            x = 116 + col_i * 32
            y = 314 + row * 26
            lit = rng.random() < 0.78
            d.rectangle(sc([x, y, x + 18, y + 14], s),
                        fill=(255, 190, 96, 255) if lit
                        else (26, 50, 60, 255))
    glow(img, s, 280, 345, 150, alpha=46)
    d = ImageDraw.Draw(img)
    # cooling towers
    cooling_tower(d, s, 168, plant_base, 150, 196, body, (120, 160, 168, 255))
    cooling_tower(d, s, 330, plant_base, 118, 158, shade(body, 0.88),
                  (104, 142, 150, 255))
    # steam puffs above towers
    steam = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(steam)
    for cx, cy, r in [(168, 176, 34), (196, 152, 42), (236, 134, 50),
                      (330, 214, 26), (356, 194, 34)]:
        for k in range(4):
            ell(sd, [cx - r + k * r * 0.4, cy - r * 0.42 + (k % 2) * 8,
                     cx + r * 0.4 + k * r * 0.4, cy + r * 0.42], s,
                fill=(214, 226, 226, 105))
    img.alpha_composite(steam)
    d = ImageDraw.Draw(img)
    # chimneys with red/white bands + beacon lights
    for cx, top, wdt in [(448, 128, 26), (496, 168, 20)]:
        for i in range(7):
            y0 = top + i * (plant_base - top) / 7
            y1 = top + (i + 1) * (plant_base - top) / 7
            half = wdt / 2 * (0.72 + 0.28 * i / 7)
            col = (196, 84, 66, 255) if i % 2 == 0 else (226, 220, 206, 255)
            poly(d, [(cx - half, y0), (cx + half, y0),
                     (cx + half * 1.04, y1), (cx - half * 1.04, y1)], s,
                 fill=col)
        glow(img, s, cx, top - 4, 16, color=(255, 90, 70), alpha=150)
        d = ImageDraw.Draw(img)
        ell(d, [cx - 4, top - 8, cx + 4, top], s, fill=(255, 110, 84, 255))
        smoke = Image.new("RGBA", img.size, (0, 0, 0, 0))
        smd = ImageDraw.Draw(smoke)
        for k in range(3):
            ell(smd, [cx + 6 + k * 26, top - 26 - k * 14,
                      cx + 46 + k * 26, top - 6 - k * 14], s,
                fill=(206, 218, 218, 90))
        img.alpha_composite(smoke)
        d = ImageDraw.Draw(img)
    # transmission pylon + sagging wires
    px = 596
    line(d, [(px - 34, plant_base), (px - 8, 252)], s,
         fill=(30, 44, 52, 255), width=5 * s)
    line(d, [(px + 34, plant_base), (px + 8, 252)], s,
         fill=(30, 44, 52, 255), width=5 * s)
    for yy in (300, 340, 378):
        line(d, [(px - 26, yy), (px + 26, yy - 26)], s,
             fill=(30, 44, 52, 255), width=3 * s)
        line(d, [(px + 26, yy), (px - 26, yy - 26)], s,
             fill=(30, 44, 52, 255), width=3 * s)
    line(d, [(px - 52, 262), (px + 52, 262)], s, fill=(30, 44, 52, 255),
         width=5 * s)
    line(d, [(px - 40, 288), (px + 40, 288)], s, fill=(30, 44, 52, 255),
         width=5 * s)
    for wy, sag in [(262, 26), (288, 30)]:
        for x0, x1 in [(470, px - 52), (px + 52, 830)]:
            pts = [(x0 + (x1 - x0) * t / 20,
                    wy + sag * math.sin(math.pi * t / 20))
                   for t in range(21)]
            line(d, pts, s, fill=(20, 34, 42, 255), width=2 * s)
    # ---- Town houses (right) ----
    house(d, s, 690, plant_base, 150, 92, (196, 164, 128, 255),
          (110, 62, 52, 255), win_cols=3, seed=5)
    house(d, s, 856, plant_base, 128, 78, (172, 150, 122, 255),
          (64, 92, 102, 255), win_cols=2, seed=9)
    house(d, s, 996, plant_base, 122, 100, (206, 178, 140, 255),
          (128, 72, 54, 255), win_cols=2, seed=13)
    # apartment block far right edge
    d.rectangle(sc([1072, 262, W, plant_base], s), fill=(120, 116, 112, 255))
    for row in range(4):
        for col_i in range(2):
            x = 1084 + col_i * 28
            y = 276 + row * 30
            lit = rng.random() < 0.7
            d.rectangle(sc([x, y, x + 16, y + 18], s),
                        fill=(255, 196, 104, 255) if lit
                        else (34, 56, 66, 255))
    # ---- Steppe ground ----
    vgradient(img, s, horizon, H, (150, 112, 62), (84, 64, 42))
    d = ImageDraw.Draw(img)
    # dirt yard patch (lighter, centre)
    patch = Image.new("RGBA", img.size, (0, 0, 0, 0))
    poly(ImageDraw.Draw(patch),
         [(180, H), (330, 452), (820, 452), (990, H)], s,
         fill=(168, 132, 82, 110))
    img.alpha_composite(patch)
    speckle(img, s, (0, horizon + 8, W, H), 650,
            [(110, 84, 46, 110), (176, 138, 78, 100),
             (70, 54, 36, 110), (196, 158, 92, 80)], rmax=2.0)
    d = ImageDraw.Draw(img)
    # dry grass tufts
    for _ in range(420):
        x = rng.uniform(0, W)
        y = rng.uniform(horizon + 16, H - 4)
        ln = rng.uniform(7, 20) * (0.5 + (y - horizon) / (H - horizon))
        col = rng.choice([(196, 158, 84, 255), (168, 128, 66, 255),
                          (214, 178, 104, 255), (140, 108, 58, 255)])
        for k in range(3):
            line(d, [(x, y), (x + rng.uniform(-6, 6), y - ln)], s,
                 fill=col, width=2 * s)
    # fence posts receding left
    for i in range(6):
        x = 26 + i * 58
        y = 452 - i * 7
        hgt = 52 - i * 4
        rrect(d, [x, y - hgt, x + 9, y], s, 2, fill=(84, 62, 42, 255))
    line(d, [(30, 416), (330, 392)], s, fill=(60, 46, 32, 255),
         width=3 * s)
    line(d, [(30, 440), (330, 418)], s, fill=(60, 46, 32, 255),
         width=3 * s)
    # ---- Clothesline (right foreground) with bright garments ----
    pole1, pole2, line_y = 806, 1108, 452
    for px_ in (pole1, pole2):
        rrect(d, [px_ - 5, line_y - 6, px_ + 5, 596], s, 3,
              fill=(74, 56, 40, 255))
        line(d, [(px_ - 26, line_y + 4), (px_ + 26, line_y + 4)], s,
             fill=(74, 56, 40, 255), width=6 * s)
    pts = [(pole1 + (pole2 - pole1) * t / 24,
            line_y + 16 * math.sin(math.pi * t / 24)) for t in range(25)]
    line(d, pts, s, fill=(238, 234, 220, 255), width=3 * s)
    garment_cols = [(206, 64, 74), (32, 148, 150), (244, 176, 52),
                    (122, 74, 168), (70, 160, 92)]
    for i, col in enumerate(garment_cols):
        x = 830 + i * 56
        y = line_y + 14 * math.sin(math.pi * (x - pole1) / (pole2 - pole1))
        wdt, hgt = 46, 74 + (i % 3) * 16
        sway = (i % 2) * 5 - 2
        poly(d, [(x, y), (x + wdt, y), (x + wdt + sway, y + hgt),
                 (x + sway, y + hgt)], s, fill=col + (255,),
             outline=shade(col, 0.62))
        for k in range(1, 4):
            line(d, [(x + 3, y + k * hgt // 4),
                     (x + wdt - 3, y + k * hgt // 4)], s,
                 fill=(255, 255, 255, 80), width=3 * s)
        line(d, [(x + sway, y + hgt), (x + wdt + sway, y + hgt)], s,
             fill=shade(col, 0.7), width=4 * s)
        for px_ in (x + 6, x + wdt - 12):
            rrect(d, [px_, y - 9, px_ + 7, y + 7], s, 2,
                  fill=(226, 188, 118, 255))
    # street lamp left foreground
    glow(img, s, 118, 438, 74, alpha=120)
    d = ImageDraw.Draw(img)
    rrect(d, [114, 442, 122, 606], s, 3, fill=(36, 48, 54, 255))
    line(d, [(118, 446), (152, 432)], s, fill=(36, 48, 54, 255),
         width=6 * s)
    ell(d, [140, 420, 166, 446], s, fill=(255, 206, 118, 255),
        outline=(36, 48, 54, 255), width=3 * s)
    # ---- Big foreground puddles ----
    draw_puddle(img, s, 330, 566, 252, 52, seed=4, streaks=10)
    draw_puddle(img, s, 742, 606, 196, 38, seed=9, streaks=8)
    draw_puddle(img, s, 96, 622, 118, 26, seed=15, streaks=5)
    draw_puddle(img, s, 1010, 540, 104, 24, seed=21, streaks=5)
    draw_puddle(img, s, 560, 500, 120, 22, seed=27, streaks=5)
    # stepping stones across the big puddle
    d = ImageDraw.Draw(img)
    for cx, cy, rx in [(238, 556, 34), (348, 574, 40), (462, 552, 32)]:
        ell(d, [cx - rx, cy - 11, cx + rx, cy + 11], s,
            fill=(104, 100, 94, 255), outline=(66, 62, 56, 255),
            width=2 * s)
        ell(d, [cx - rx * 0.7, cy - 8, cx + rx * 0.55, cy + 3], s,
            fill=(138, 134, 124, 255))
    # vignette
    vig = Image.new("RGBA", img.size, (0, 0, 0, 0))
    vd = ImageDraw.Draw(vig)
    vd.ellipse(sc([-W * 0.25, -H * 0.35, W * 1.25, H * 1.3], s),
               fill=(0, 0, 0, 0))
    # darken corners with a blurred frame
    frame = Image.new("RGBA", img.size, (8, 20, 28, 120))
    fmask = Image.new("L", img.size, 0)
    fd = ImageDraw.Draw(fmask)
    fd.ellipse(sc([-W * 0.18, -H * 0.3, W * 1.18, H * 1.22], s), fill=255)
    fmask = fmask.filter(ImageFilter.GaussianBlur(60 * s))
    frame.putalpha(Image.eval(fmask, lambda v: int((255 - v) * 0.47)))
    img.alpha_composite(frame)
    flat = Image.new("RGBA", img.size, (16, 52, 66, 255))
    flat.alpha_composite(img)
    finish(flat, W, H, "background.png")


# ---------------------------------------------------------------- title --
def draw_scissors(d, s, cx, cy, scale=1.0, angle=0):
    """Simple scissors motif centred at cx, cy."""
    def rot(x, y):
        a = math.radians(angle)
        return (cx + (x * math.cos(a) - y * math.sin(a)) * scale,
                cy + (x * math.sin(a) + y * math.cos(a)) * scale)
    steel = (214, 224, 228, 255)
    for sign in (-1, 1):
        blade = [rot(0, 0), rot(44, sign * 20), rot(50, sign * 12),
                 rot(6, sign * 4)]
        poly(d, blade, s, fill=steel, outline=(70, 84, 92, 255))
        hx, hy = rot(-30, sign * 18)
        r = 13 * scale
        ell(d, [hx - r, hy - r * 0.8, hx + r, hy + r * 0.8], s,
            outline=(206, 64, 74, 255), width=max(2, int(6 * scale)) * s)
        line(d, [rot(-18, sign * 12), rot(0, 0)], s, fill=steel,
             width=max(2, int(6 * scale)) * s)
    ell(d, [cx - 5 * scale, cy - 5 * scale, cx + 5 * scale,
            cy + 5 * scale], s, fill=(244, 176, 52, 255),
        outline=(120, 80, 24, 255), width=2 * s)


def title():
    W, H = 760, 200
    img, s = canvas(W, H)
    d = ImageDraw.Draw(img)
    # puddle under the words with reflection streaks
    draw_puddle(img, s, 430, 172, 300, 22, seed=6, streaks=9)
    d = ImageDraw.Draw(img)
    draw_scissors(d, s, 74, 78, scale=1.15, angle=-24)
    lines = [("ABOVE THE", (250, 242, 222, 255), 8),
             ("PUDDLE", (255, 196, 92, 255), 84)]
    for text, col, y in lines:
        size = 86
        while size > 30:
            font = ImageFont.truetype(FONT_BOLD, size * s)
            box = d.textbbox((0, 0), text, font=font)
            if box[2] - box[0] <= 560 * s:
                break
            size -= 4
        x = 168
        for dx, dy in [(5, 5), (-4, 4), (4, -4), (-4, -4), (0, 6),
                       (6, 0), (-6, 0)]:
            d.text(((x + dx) * s, (y + dy) * s), text, font=font,
                   fill=(14, 44, 56, 255))
        d.text((x * s, y * s), text, font=font, fill=col)
        # top highlight pass (composited, not replaced)
        hl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(hl).text((x * s, (y - 2) * s), text, font=font,
                                fill=(255, 255, 255, 55))
        img.alpha_composite(hl)
        d = ImageDraw.Draw(img)
    finish(img, W, H, "title.png")


# --------------------------------------------------------------- people --
def person(name, skin, hair, style, top, bottom, height=1.0,
           skirt=False, beard=False):
    """Front-view family member, feet at y=392, friendly flat style."""
    W, H = 220, 400
    img, s = canvas(W, H)
    d = ImageDraw.Draw(img)
    feet = 392
    top_y = feet - 372 * height          # crown
    head_r = 40 * (0.82 + 0.18 * height)
    cx = 110
    head_cy = top_y + head_r
    neck_y = head_cy + head_r * 0.92
    hip_y = feet - 150 * height
    shoulder_y = neck_y + 14
    # soft ground shadow
    ell(d, [cx - 62, feet - 8, cx + 62, feet + 6], s, fill=(0, 0, 0, 60))
    # long hair behind body
    if style == "long":
        rrect(d, [cx - head_r - 8, head_cy - head_r * 0.5,
                  cx + head_r + 8, shoulder_y + 96 * height], s, 26,
              fill=hair + (255,), outline=shade(hair, 0.6), width=3 * s)
    # legs
    leg_w = 26
    if skirt:
        for sign in (-1, 1):
            rrect(d, [cx + sign * 24 - leg_w / 2, hip_y + 56,
                      cx + sign * 24 + leg_w / 2, feet - 16], s, 10,
                  fill=skin + (255,), outline=shade(skin, 0.78),
                  width=3 * s)
        poly(d, [(cx - 44, hip_y - 6), (cx + 44, hip_y - 6),
                 (cx + 64, hip_y + 78), (cx - 64, hip_y + 78)], s,
             fill=bottom + (255,), outline=shade(bottom, 0.62))
        line(d, [(cx - 64, hip_y + 78), (cx + 64, hip_y + 78)], s,
             fill=shade(bottom, 0.7), width=6 * s)
        for k in (-30, -10, 12, 32):
            line(d, [(cx + k * 0.7, hip_y + 2), (cx + k, hip_y + 74)], s,
                 fill=shade(bottom, 0.82), width=3 * s)
    else:
        for sign in (-1, 1):
            rrect(d, [cx + sign * 25 - leg_w / 2 - 2, hip_y,
                      cx + sign * 25 + leg_w / 2 + 2, feet - 14], s, 9,
                  fill=bottom + (255,), outline=shade(bottom, 0.6),
                  width=3 * s)
            line(d, [(cx + sign * 25, hip_y + 16),
                     (cx + sign * 25, feet - 24)], s,
                 fill=shade(bottom, 0.8), width=3 * s)
    # shoes
    for sign in (-1, 1):
        rrect(d, [cx + sign * 25 - 21, feet - 18, cx + sign * 25 + 23,
                  feet], s, 7, fill=(58, 42, 36, 255),
              outline=(34, 26, 22, 255), width=3 * s)
        line(d, [(cx + sign * 25 - 21, feet - 5),
                 (cx + sign * 25 + 23, feet - 5)], s,
             fill=(240, 234, 220, 255), width=4 * s)
    # torso (simple under-layer top)
    torso = [(cx - 46, shoulder_y), (cx + 46, shoulder_y),
             (cx + 42, hip_y + 8), (cx - 42, hip_y + 8)]
    poly(d, torso, s, fill=top + (255,), outline=shade(top, 0.6))
    # side shading + centre detail
    poly(d, [(cx + 22, shoulder_y), (cx + 46, shoulder_y),
             (cx + 42, hip_y + 8), (cx + 20, hip_y + 8)], s,
         fill=shade(top, 0.86))
    line(d, [(cx, shoulder_y + 16), (cx, hip_y)], s,
         fill=shade(top, 0.78), width=3 * s)
    for k in range(3):
        yy = shoulder_y + 34 + k * 30 * height
        if yy < hip_y - 8:
            ell(d, [cx - 4, yy, cx + 4, yy + 8], s,
                fill=shade(top, 0.55))
    # neckline
    d.pieslice(sc([cx - 17, shoulder_y - 12, cx + 17, shoulder_y + 20],
                  s), 0, 180, fill=skin + (255,),
               outline=shade(top, 0.6), width=3 * s)
    # arms (sleeves + hands), angled slightly out
    hand_y = hip_y + 34 * height
    for sign in (-1, 1):
        sx, sy = cx + sign * 44, shoulder_y + 8
        hx, hy = cx + sign * 72, hand_y
        line(d, [(sx, sy), (hx, hy)], s, fill=top + (255,),
              width=int(27 * s))
        line(d, [(sx, sy), (hx, hy)], s, fill=shade(top, 0.62),
              width=int(27 * s))
        line(d, [(sx, sy), (hx, hy)], s, fill=top + (255,),
              width=int(21 * s))
        # cuff + hand
        mx, my = sx + (hx - sx) * 0.78, sy + (hy - sy) * 0.78
        line(d, [(mx, my), (hx, hy)], s, fill=shade(top, 0.8),
              width=int(23 * s))
        ell(d, [hx - 13, hy - 6, hx + 13, hy + 22], s,
            fill=skin + (255,), outline=shade(skin, 0.78), width=3 * s)
    # neck + head
    rrect(d, [cx - 11, neck_y - 16, cx + 11, shoulder_y + 8], s, 6,
          fill=shade(skin, 0.92))
    ell(d, [cx - head_r, head_cy - head_r, cx + head_r,
            head_cy + head_r * 1.08], s, fill=skin + (255,),
        outline=shade(skin, 0.78), width=3 * s)
    # ears
    for sign in (-1, 1):
        ell(d, [cx + sign * head_r - 7, head_cy - 2,
                cx + sign * head_r + 7, head_cy + 16], s,
            fill=skin + (255,), outline=shade(skin, 0.78), width=2 * s)
    # hair styles
    if style == "bun":
        ell(d, [cx - 17, top_y - 20, cx + 17, top_y + 12], s,
            fill=hair + (255,), outline=shade(hair, 0.6), width=3 * s)
        d.pieslice(sc([cx - head_r - 2, head_cy - head_r - 4,
                       cx + head_r + 2, head_cy + head_r * 0.55], s),
                   180, 360, fill=hair + (255,))
        d.arc(sc([cx - head_r, head_cy - head_r, cx + head_r,
                  head_cy + head_r * 0.6], s), 180, 360,
              fill=shade(hair, 0.6), width=3 * s)
    elif style == "ponytail":
        poly(d, [(cx + head_r * 0.55, top_y + 8),
                 (cx + head_r + 22, top_y + 44),
                 (cx + head_r + 12, shoulder_y + 66),
                 (cx + head_r * 0.4, shoulder_y + 30)], s,
             fill=hair + (255,), outline=shade(hair, 0.6))
        d.pieslice(sc([cx - head_r - 2, head_cy - head_r - 4,
                       cx + head_r + 2, head_cy + head_r * 0.5], s),
                   180, 360, fill=hair + (255,))
        ell(d, [cx + head_r * 0.42, top_y + 2, cx + head_r * 0.42 + 16,
                top_y + 18], s, fill=(244, 176, 52, 255))
    elif style == "short":
        d.pieslice(sc([cx - head_r - 2, head_cy - head_r - 5,
                       cx + head_r + 2, head_cy + head_r * 0.42], s),
                   180, 360, fill=hair + (255,))
        for k in range(5):
            x = cx - head_r * 0.7 + k * head_r * 0.35
            line(d, [(x, top_y + 12), (x + 8, top_y + 26)], s,
                 fill=shade(hair, 1.35), width=3 * s)
    else:  # long fringe
        d.pieslice(sc([cx - head_r - 2, head_cy - head_r - 4,
                       cx + head_r + 2, head_cy + head_r * 0.5], s),
                   180, 360, fill=hair + (255,))
    if beard:
        d.pieslice(sc([cx - head_r * 0.82, head_cy - head_r * 0.1,
                       cx + head_r * 0.82, head_cy + head_r * 1.12], s),
                   15, 165, fill=hair + (255,))
        ell(d, [cx - 13, head_cy + head_r * 0.42, cx + 13,
                head_cy + head_r * 0.78], s, fill=skin + (255,))
    # face
    eye_y = head_cy + head_r * 0.08
    for sign in (-1, 1):
        ell(d, [cx + sign * 16 - 4.5, eye_y - 6, cx + sign * 16 + 4.5,
                eye_y + 6], s, fill=(32, 28, 26, 255))
        ell(d, [cx + sign * 16 - 1.5, eye_y - 4, cx + sign * 16 + 2,
                eye_y], s, fill=(255, 255, 255, 255))
        d.arc(sc([cx + sign * 16 - 10, eye_y - 18, cx + sign * 16 + 10,
                  eye_y - 2], s), 200, 340, fill=shade(hair, 0.85),
              width=4 * s)
    line(d, [(cx, eye_y + 6), (cx - 3, eye_y + 16)], s,
         fill=shade(skin, 0.8), width=3 * s)
    d.arc(sc([cx - 15, head_cy + head_r * 0.34, cx + 15,
              head_cy + head_r * 0.82], s), 18, 162,
          fill=(154, 82, 66, 255), width=4 * s)
    for sign in (-1, 1):
        ell(d, [cx + sign * 26 - 9, head_cy + head_r * 0.34,
                cx + sign * 26 + 9, head_cy + head_r * 0.34 + 11], s,
            fill=(236, 148, 128, 150))
    finish(img, W, H, name)


# ------------------------------------------------------------ garments --
def garment_mask(s, shapes):
    mask = Image.new("L", (200 * s, 340 * s), 0)
    md = ImageDraw.Draw(mask)
    for pts in shapes:
        md.polygon([(x * s, y * s) for x, y in pts], fill=255)
    return mask


def apply_pattern(img, s, mask, kind, accent, accent2):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if kind == "stripes_h":
        for y in range(46, 330, 34):
            d.rectangle(sc([0, y, 200, y + 13], s), fill=accent + (235,))
    elif kind == "stripes_v":
        for x in range(18, 200, 32):
            d.rectangle(sc([x, 0, x + 12, 340], s), fill=accent + (220,))
    elif kind == "checks":
        for x in range(0, 200, 36):
            d.rectangle(sc([x, 0, x + 17, 340], s), fill=accent + (120,))
        for y in range(20, 340, 36):
            d.rectangle(sc([0, y, 200, y + 17], s), fill=accent2 + (120,))
    elif kind == "dots":
        for row, y in enumerate(range(56, 330, 40)):
            for x in range(28 + (row % 2) * 20, 195, 40):
                ell(d, [x - 8, y - 8, x + 8, y + 8], s,
                    fill=accent + (240,))
                ell(d, [x - 3, y - 3, x + 3, y + 3], s,
                    fill=accent2 + (240,))
    elif kind == "floral":
        r = random.Random(7)
        for _ in range(26):
            x, y = r.uniform(24, 176), r.uniform(52, 318)
            for k in range(5):
                a = k / 5 * 2 * math.pi
                px, py = x + 9 * math.cos(a), y + 9 * math.sin(a)
                ell(d, [px - 7, py - 7, px + 7, py + 7], s,
                    fill=accent + (245,))
            ell(d, [x - 5, y - 5, x + 5, y + 5], s,
                fill=accent2 + (255,))
            ell(d, [x + 10, y + 8, x + 24, y + 16], s,
                fill=(84, 160, 92, 220))
    elif kind == "zigzag":
        for base_y in range(84, 330, 52):
            pts = []
            for i, x in enumerate(range(8, 200, 24)):
                pts.append((x, base_y + (0 if i % 2 == 0 else 18)))
            line(d, pts, s, fill=accent + (245,), width=8 * s)
            line(d, [(x, y + 14) for x, y in pts], s,
                 fill=accent2 + (220,), width=4 * s)
    from PIL import ImageChops
    layer.putalpha(ImageChops.multiply(layer.split()[3], mask))
    img.alpha_composite(layer)


def garment(name, base, accent, accent2, kind, style):
    """Long garment 200x340. Hem band at y 306-330 reads clearly when
    the sprite is scaled vertically. style: coat/dress/robe/skirt/
    suit/tunic."""
    W, H = 200, 340
    img, s = canvas(W, H)
    d = ImageDraw.Draw(img)
    hem = 330
    if style == "suit":
        # jacket + trousers
        shapes = [[(58, 26), (142, 26), (148, 168), (52, 168)],
                  [(26, 40), (58, 30), (52, 150), (24, 156)],
                  [(174, 40), (142, 30), (148, 150), (176, 156)],
                  [(56, 168), (96, 168), (94, hem), (58, hem)],
                  [(104, 168), (144, 168), (142, hem), (106, hem)]]
    elif style == "skirt":
        shapes = [[(62, 26), (138, 26), (134, 128), (66, 128)],
                  [(34, 42), (62, 32), (60, 112), (36, 118)],
                  [(166, 42), (138, 32), (140, 112), (164, 118)],
                  [(66, 128), (134, 128), (168, hem), (32, hem)]]
    elif style in ("dress", "robe"):
        flare = 66 if style == "dress" else 54
        shapes = [[(64, 24), (136, 24), (128, 140),
                   (100 + flare, hem), (100 - flare, hem), (72, 140)],
                  [(30, 44), (64, 30), (70, 138), (40, 146)],
                  [(170, 44), (136, 30), (130, 138), (160, 146)]]
    else:  # coat / tunic: straight long body
        shapes = [[(58, 24), (142, 24), (150, hem), (50, hem)],
                  [(24, 42), (58, 30), (52, 168), (22, 174)],
                  [(176, 42), (142, 30), (148, 168), (178, 174)]]
    mask = garment_mask(s, shapes)
    # base fill through mask
    base_img = Image.new("RGBA", img.size, base + (255,))
    img.paste(base_img, (0, 0), mask)
    # skirt top uses accent as its own colour block
    if style == "skirt":
        top_mask = garment_mask(s, shapes[:3])
        img.paste(Image.new("RGBA", img.size, accent + (255,)),
                  (0, 0), top_mask)
    apply_pattern(img, s, mask, kind, accent, accent2)
    if style == "skirt":
        # re-assert top colour with its own dots
        top_mask = garment_mask(s, shapes[:3])
        img.paste(Image.new("RGBA", img.size, accent + (255,)),
                  (0, 0), top_mask)
        d = ImageDraw.Draw(img)
        for y in (58, 92):
            for x in (78, 100, 122):
                ell(d, [x - 5, y - 5, x + 5, y + 5], s,
                    fill=accent2 + (255,))
    # cylindrical shading: dark edges, light centre-left
    shade_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade_layer)
    for x in range(200):
        t = x / 200
        dark = int(70 * max(0, abs(t - 0.42) - 0.18) / 0.4)
        if dark > 0:
            sd.line([(x * s, 0), (x * s, H * s)],
                    fill=(10, 16, 24, min(90, dark)), width=s)
        light = int(46 * max(0, 1 - abs(t - 0.4) / 0.22))
        if light > 0:
            sd.line([(x * s, 0), (x * s, H * s)],
                    fill=(255, 250, 235, light), width=s)
    from PIL import ImageChops
    shade_layer.putalpha(ImageChops.multiply(shade_layer.split()[3],
                                             mask))
    img.alpha_composite(shade_layer)
    # fold lines (composited)
    folds = Image.new("RGBA", img.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(folds)
    for fx in (72, 100, 128):
        if style != "suit":
            line(fd, [(fx, 150), (fx + (fx - 100) * 0.35, hem - 26)], s,
                 fill=(0, 0, 0, 46), width=4 * s)
    img.alpha_composite(folds)
    d = ImageDraw.Draw(img)
    # outlines
    for pts in shapes:
        line(d, pts + [pts[0]], s, fill=shade(base, 0.45), width=4 * s)
    # neckline / collar
    if style == "robe":
        poly(d, [(76, 24), (100, 92), (124, 24), (112, 24), (100, 66),
                 (88, 24)], s, fill=accent + (255,),
             outline=shade(accent, 0.6))
        # sash
        d.rectangle(sc([64, 138, 136, 162], s), fill=accent + (255,))
        line(d, [(64, 138), (136, 138)], s, fill=shade(accent, 0.6),
             width=3 * s)
        line(d, [(64, 162), (136, 162)], s, fill=shade(accent, 0.6),
             width=3 * s)
        poly(d, [(118, 162), (140, 162), (134, 214), (116, 206)], s,
             fill=accent + (255,), outline=shade(accent, 0.6))
    elif style == "coat":
        poly(d, [(74, 24), (100, 78), (88, 24)], s,
             fill=shade(base, 0.72), outline=shade(base, 0.45))
        poly(d, [(126, 24), (100, 78), (112, 24)], s,
             fill=shade(base, 0.8), outline=shade(base, 0.45))
        line(d, [(100, 78), (100, hem - 24)], s,
             fill=shade(base, 0.5), width=4 * s)
        for y in range(104, 290, 38):
            ell(d, [86, y, 96, y + 10], s, fill=accent + (255,),
                outline=shade(accent, 0.6), width=2 * s)
            ell(d, [104, y, 114, y + 10], s, fill=accent + (255,),
                outline=shade(accent, 0.6), width=2 * s)
        # belt + pockets
        d.rectangle(sc([54, 168, 146, 190], s), fill=accent + (255,))
        rrect(d, [88, 170, 112, 188], s, 3, outline=shade(accent, 0.55),
              width=4 * s)
        for px_ in (62, 118):
            rrect(d, [px_, 216, px_ + 24, 240], s, 4,
                  outline=shade(base, 0.5), width=3 * s)
    elif style == "suit":
        poly(d, [(78, 26), (100, 96), (122, 26), (110, 26), (100, 70),
                 (90, 26)], s, fill=(246, 240, 226, 255),
             outline=shade(base, 0.5))
        poly(d, [(96, 40), (104, 40), (102, 92), (98, 92)], s,
             fill=accent + (255,))
        line(d, [(100, 96), (100, 168)], s, fill=shade(base, 0.5),
             width=4 * s)
        for y in (112, 140):
            ell(d, [95, y, 105, y + 10], s, fill=accent2 + (255,))
        d.rectangle(sc([56, 160, 144, 172], s), fill=shade(base, 0.6))
    elif style == "dress":
        d.pieslice(sc([78, 12, 122, 56], s), 0, 180,
                   fill=accent + (255,), outline=shade(accent, 0.6),
                   width=3 * s)
        d.rectangle(sc([70, 132, 130, 150], s), fill=accent + (255,))
        ell(d, [92, 134, 108, 150], s, fill=accent2 + (255,),
            outline=shade(accent2, 0.6), width=2 * s)
    elif style == "skirt":
        d.pieslice(sc([80, 14, 120, 52], s), 0, 180,
                   fill=accent2 + (255,), outline=shade(accent2, 0.6),
                   width=3 * s)
        d.rectangle(sc([64, 124, 136, 140], s), fill=accent2 + (255,))
    else:  # tunic
        d.pieslice(sc([80, 12, 120, 52], s), 0, 180,
                   fill=accent + (255,), outline=shade(accent, 0.6),
                   width=3 * s)
        line(d, [(100, 44), (100, 150)], s, fill=accent + (255,),
             width=6 * s)
        for y in range(62, 150, 26):
            ell(d, [95, y, 105, y + 10], s, fill=accent2 + (255,))
    # cuffs
    if style in ("coat", "tunic"):
        cuff_y, cuff_ranges = 158, [(29, 51), (149, 171)]
    elif style == "suit":
        cuff_y, cuff_ranges = 140, [(29, 51), (149, 171)]
    else:
        cuff_y, cuff_ranges = 132, [(39, 65), (135, 161)]
    if style != "skirt":
        for x0, x1 in cuff_ranges:
            line(d, [(x0, cuff_y), (x1, cuff_y - 6)], s,
                 fill=accent + (255,), width=8 * s)
    # clear hem band + stitch line (the DIY cut line)
    if style == "suit":
        for x0, x1 in [(58, 94), (106, 142)]:
            d.rectangle(sc([x0, hem - 24, x1, hem], s),
                        fill=accent + (255,))
            line(d, [(x0, hem - 24), (x1, hem - 24)], s,
                 fill=shade(accent, 0.6), width=3 * s)
    else:
        hx0 = 34 if style in ("dress", "skirt") else 50
        hx1 = 200 - hx0
        hem_mask = garment_mask(s, [[(0, hem - 26), (200, hem - 26),
                                     (200, hem), (0, hem)]])
        both = Image.composite(mask, Image.new("L", img.size, 0),
                               hem_mask)
        img.paste(Image.new("RGBA", img.size, accent + (255,)),
                  (0, 0), both)
        d = ImageDraw.Draw(img)
        line(d, [(hx0, hem - 26), (hx1, hem - 26)], s,
             fill=shade(accent, 0.6), width=3 * s)
        for x in range(hx0 + 8, hx1 - 4, 16):
            line(d, [(x, hem - 13), (x + 8, hem - 13)], s,
                 fill=(255, 252, 240, 230), width=3 * s)
        line(d, [(hx0, hem), (hx1, hem)], s, fill=shade(base, 0.45),
             width=4 * s)
    finish(img, W, H, name)


# ---------------------------------------------------------------- icons --
def panel():
    W, H = 400, 300
    img, s = canvas(W, H)
    d = ImageDraw.Draw(img)
    rrect(d, [4, 4, W - 4, H - 4], s, 30, fill=(250, 242, 224, 255),
          outline=(18, 84, 98, 255), width=7 * s)
    rrect(d, [20, 20, W - 20, H - 20], s, 20,
          outline=(214, 164, 84, 255), width=3 * s)
    # corner studs (kept inside the 9-slice border zone)
    for cx, cy in [(34, 34), (W - 34, 34), (34, H - 34), (W - 34, H - 34)]:
        ell(d, [cx - 7, cy - 7, cx + 7, cy + 7], s,
            fill=(244, 176, 52, 255), outline=(160, 108, 34, 255),
            width=2 * s)
    finish(img, W, H, "panel.png")


def star():
    img, s = canvas(96, 96)
    d = ImageDraw.Draw(img)
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = 44 if i % 2 == 0 else 19
        pts.append((48 + r * math.cos(ang), 50 + r * math.sin(ang)))
    poly(d, pts, s, fill=(255, 196, 64, 255), outline=(166, 106, 18, 255))
    line(d, pts + [pts[0]], s, fill=(166, 106, 18, 255), width=4 * s)
    poly(d, [(48, 8), (48, 50), (66, 38)], s, fill=(255, 224, 130, 255))
    ell(d, [38, 30, 50, 42], s, fill=(255, 240, 180, 220))
    finish(img, 96, 96, "star.png")


def lock():
    img, s = canvas(96, 96)
    d = ImageDraw.Draw(img)
    d.arc(sc([26, 8, 70, 58], s), 180, 360, fill=(96, 108, 118, 255),
          width=11 * s)
    rrect(d, [18, 42, 78, 90], s, 10, fill=(244, 176, 52, 255),
          outline=(160, 108, 34, 255), width=4 * s)
    rrect(d, [18, 42, 78, 58], s, 8, fill=(255, 208, 104, 255))
    ell(d, [41, 56, 55, 70], s, fill=(84, 58, 22, 255))
    d.rectangle(sc([45, 64, 51, 80], s), fill=(84, 58, 22, 255))
    finish(img, 96, 96, "lock.png")


def check():
    img, s = canvas(96, 96)
    d = ImageDraw.Draw(img)
    ell(d, [6, 6, 90, 90], s, fill=(62, 168, 88, 255),
        outline=(34, 108, 56, 255), width=5 * s)
    ell(d, [16, 12, 52, 36], s, fill=(140, 220, 160, 160))
    line(d, [(26, 50), (42, 66), (72, 30)], s, fill=(255, 255, 255, 255),
         width=11 * s)
    finish(img, 96, 96, "check.png")


def scissors_icon():
    img, s = canvas(128, 128)
    d = ImageDraw.Draw(img)
    draw_scissors(d, s, 62, 64, scale=1.25, angle=-18)
    finish(img, 128, 128, "scissors.png")


def needle_icon():
    img, s = canvas(128, 128)
    d = ImageDraw.Draw(img)
    # thread spool
    rrect(d, [26, 34, 74, 46], s, 4, fill=(196, 152, 96, 255),
          outline=(130, 96, 52, 255), width=3 * s)
    rrect(d, [26, 94, 74, 106], s, 4, fill=(196, 152, 96, 255),
          outline=(130, 96, 52, 255), width=3 * s)
    d.rectangle(sc([32, 46, 68, 94], s), fill=(206, 64, 74, 255))
    for y in range(50, 94, 7):
        line(d, [(32, y), (68, y + 5)], s, fill=(160, 40, 54, 255),
             width=3 * s)
    line(d, [(36, 46), (36, 94)], s, fill=(255, 170, 170, 160),
         width=5 * s)
    # loose thread curve to the needle eye
    pts = [(68, 58), (92, 44), (104, 58), (98, 76)]
    line(d, pts, s, fill=(206, 64, 74, 255), width=4 * s)
    # needle diagonal
    line(d, [(98, 76), (52, 118)], s, fill=(214, 224, 228, 255),
         width=6 * s)
    line(d, [(98, 76), (52, 118)], s, fill=(120, 134, 142, 255),
         width=2 * s)
    ell(d, [90, 68, 106, 84], s, outline=(120, 134, 142, 255),
        width=4 * s)
    poly(d, [(52, 118), (44, 124), (58, 122)], s,
         fill=(214, 224, 228, 255))
    finish(img, 128, 128, "needle.png")


def fabric_icon():
    W, H = 160, 120
    img, s = canvas(W, H)
    d = ImageDraw.Draw(img)
    # unrolled sheet with checks
    sheet = [(52, 34), (148, 22), (152, 96), (56, 106)]
    poly(d, sheet, s, fill=(32, 148, 150, 255),
         outline=(18, 96, 100, 255))
    for k in range(1, 5):
        x0 = 52 + k * 19
        line(d, [(x0, 34 - k * 2.4), (x0 + 4, 106 - k * 2)], s,
             fill=(250, 242, 224, 170), width=5 * s)
    for k in range(1, 4):
        y0 = 34 + k * 18
        line(d, [(53, y0), (150, y0 - 11)], s,
             fill=(244, 176, 52, 170), width=5 * s)
    # roll (cylinder) on the left
    rrect(d, [18, 26, 58, 108], s, 12, fill=(24, 120, 126, 255),
          outline=(16, 82, 88, 255), width=4 * s)
    ell(d, [18, 16, 58, 40], s, fill=(64, 180, 182, 255),
        outline=(16, 82, 88, 255), width=4 * s)
    ell(d, [27, 21, 49, 35], s, fill=(250, 242, 224, 255),
        outline=(16, 82, 88, 255), width=3 * s)
    ell(d, [34, 25, 42, 31], s, fill=(24, 120, 126, 255))
    line(d, [(28, 44), (28, 100)], s, fill=(140, 220, 220, 150),
         width=6 * s)
    finish(img, W, H, "fabric.png")


def puddle_icon():
    img, s = canvas(240, 80)
    draw_puddle(img, s, 120, 42, 104, 30, seed=11, streaks=8)
    finish(img, 240, 80, "puddle.png")


def camera_icon():
    img, s = canvas(128, 128)
    d = ImageDraw.Draw(img)
    rrect(d, [46, 26, 82, 44], s, 6, fill=(44, 58, 66, 255),
          outline=(24, 34, 40, 255), width=3 * s)
    rrect(d, [12, 40, 116, 104], s, 14, fill=(30, 96, 110, 255),
          outline=(16, 56, 68, 255), width=4 * s)
    rrect(d, [12, 40, 116, 58], s, 12, fill=(52, 132, 148, 255))
    ell(d, [42, 48, 86, 92], s, fill=(24, 40, 48, 255),
        outline=(200, 220, 224, 255), width=4 * s)
    ell(d, [52, 58, 76, 82], s, fill=(64, 150, 170, 255))
    ell(d, [57, 61, 68, 72], s, fill=(220, 246, 250, 255))
    rrect(d, [92, 48, 108, 60], s, 3, fill=(255, 224, 140, 255),
          outline=(160, 124, 52, 255), width=2 * s)
    ell(d, [20, 48, 30, 58], s, fill=(206, 64, 74, 255))
    finish(img, 128, 128, "camera.png")


def particle():
    img, s = canvas(32, 32)
    d = ImageDraw.Draw(img)
    for r, a in [(15, 40), (12, 80), (9, 140), (6, 220), (4, 255)]:
        ell(d, [16 - r, 16 - r, 16 + r, 16 + r], s,
            fill=(255, 255, 255, a))
    img = img.filter(ImageFilter.GaussianBlur(1.2 * s))
    finish(img, 32, 32, "particle.png")


def main():
    background()
    title()
    # woman, man, teen girl, young boy
    person("person1.png", (232, 178, 140), (46, 32, 26), "long",
           (250, 242, 224), (18, 110, 120), height=0.97, skirt=True)
    person("person2.png", (206, 150, 112), (30, 26, 24), "short",
           (196, 210, 220), (52, 66, 88), height=1.0, beard=True)
    person("person3.png", (240, 192, 152), (92, 54, 34), "ponytail",
           (244, 196, 92), (74, 96, 150), height=0.88)
    person("person4.png", (222, 166, 124), (36, 28, 24), "short",
           (120, 190, 130), (206, 110, 64), height=0.66)
    garment("garment1.png", (198, 52, 64), (244, 176, 52),
            (250, 242, 224), "plain", "coat")
    garment("garment2.png", (20, 140, 148), (250, 242, 224),
            (244, 176, 52), "dots", "dress")
    garment("garment3.png", (116, 70, 166), (244, 196, 92),
            (250, 242, 224), "zigzag", "robe")
    garment("garment4.png", (66, 160, 92), (244, 196, 92),
            (206, 64, 74), "checks", "skirt")
    garment("garment5.png", (44, 66, 120), (206, 64, 74),
            (244, 196, 92), "plain", "suit")
    garment("garment6.png", (236, 122, 52), (250, 242, 224),
            (198, 52, 64), "floral", "dress")
    garment("garment7.png", (214, 66, 128), (250, 242, 224),
            (244, 196, 92), "stripes_v", "tunic")
    garment("garment8.png", (36, 130, 84), (250, 242, 224),
            (244, 176, 52), "stripes_h", "coat")
    panel(); star(); lock(); check(); scissors_icon(); needle_icon()
    fabric_icon(); puddle_icon(); camera_icon(); particle()
    names = ["background", "title",
             "person1", "person2", "person3", "person4",
             "garment1", "garment2", "garment3", "garment4",
             "garment5", "garment6", "garment7", "garment8",
             "panel", "star", "lock", "check", "scissors", "needle",
             "fabric", "puddle", "camera", "particle"]
    with open(os.path.join(ART, "atlas.atlas"), "w") as f:
        for n in names:
            f.write('images {\n  image: "/art/%s.png"\n}\n' % n)
    print("atlas.atlas", len(names), "images")


if __name__ == "__main__":
    main()
