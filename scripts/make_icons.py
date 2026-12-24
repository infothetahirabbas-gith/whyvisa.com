#!/usr/bin/env python3
"""Rasterize the WhyVisa.com logo mark to the full favicon/icon set.

Draws the same mark as favicon.svg (navy to teal gradient rounded square,
white W over globe arcs, gold dot) with Pillow at 4x supersampling, then
writes favicon.ico (16/32/48), favicon-16x16.png, favicon-32x32.png,
apple-touch-icon.png (180), android-chrome-192x192.png and
android-chrome-512x512.png into the site root. No emojis, no em dashes.
"""
import pathlib
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAVY = (11, 31, 58)
MID = (14, 58, 93)
TEAL = (11, 122, 117)
GOLD = (201, 162, 39)
SS = 4  # supersampling factor


def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_mark(size):
    s = size * SS
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    # diagonal navy -> mid -> teal gradient
    grad = Image.new("RGB", (s, s))
    px = grad.load()
    for y in range(s):
        for x in range(s):
            t = (x + y) / (2 * s)
            px[x, y] = lerp(NAVY, MID, t * 2) if t < 0.5 else lerp(MID, TEAL, (t - 0.5) * 2)
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.25), fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    u = s / 48.0  # design units, matches the SVG viewBox
    # globe arcs
    d.ellipse([9.5 * u, 9.5 * u, 38.5 * u, 38.5 * u], outline=(255, 255, 255, 77), width=max(1, int(1.6 * u)))
    d.ellipse([17.5 * u, 9.5 * u, 30.5 * u, 38.5 * u], outline=(255, 255, 255, 56), width=max(1, int(1.4 * u)))
    # white W
    pts = [(11.5, 16.5), (16.8, 32), (22, 21.5), (27.2, 32), (32.5, 16.5)]
    d.line([(x * u, y * u) for x, y in pts], fill=(255, 255, 255, 255),
           width=max(1, int(3.4 * u)), joint="curve")
    for x, y in (pts[0], pts[-1]):
        r = 1.7 * u
        d.ellipse([x * u - r, y * u - r, x * u + r, y * u + r], fill=(255, 255, 255, 255))
    # gold accent dot
    cx, cy, r = 36.5 * u, 12.5 * u, 3 * u
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=GOLD + (255,))
    return img.resize((size, size), Image.LANCZOS)


def main():
    outputs = {
        "favicon-16x16.png": 16,
        "favicon-32x32.png": 32,
        "apple-touch-icon.png": 180,
        "android-chrome-192x192.png": 192,
        "android-chrome-512x512.png": 512,
    }
    for name, size in outputs.items():
        draw_mark(size).save(ROOT / name)
        print(name, size)
    ico = draw_mark(256)
    ico.save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
    print("favicon.ico 16/32/48")


if __name__ == "__main__":
    main()
