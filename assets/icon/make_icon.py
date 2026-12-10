#!/usr/bin/env python3
"""Regenerates every STRINGFORGE icon file in this directory from one set of geometry
constants. Run this after changing the design instead of hand-editing the PNG/ICO/ICNS
files — icon.svg is a hand-authored vector twin of the same geometry and should be
updated to match if these numbers change (see the printed coordinates at the end).

Usage:
    pip install Pillow
    python make_icon.py
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

OUT_DIR = Path(__file__).resolve().parent
SIZE = 1024  # master render size; every other size is downsampled from this

BG_TOP = (4, 13, 8)
BG_BOTTOM = (9, 24, 14)
GREEN = (57, 255, 106)
BORDER = (22, 90, 48)

# Glyph geometry: a thick '>' chevron (a 3-point rounded polyline) plus a trailing
# '_' cursor bar — hand-drawn rather than font-rendered so alignment and centering
# are explicit numbers, not font-metric guesswork.
CHEVRON_W, CHEVRON_H, CHEVRON_THICKNESS = 300, 440, 108
UNDERSCORE_W, UNDERSCORE_H, UNDERSCORE_GAP, UNDERSCORE_DY = 260, 86, 46, 140


def _vertical_gradient(size: int, top: tuple, bottom: tuple) -> Image.Image:
    grad = Image.new("RGB", (1, size))
    for y in range(size):
        t = y / (size - 1)
        grad.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)))
    return grad.resize((size, size))


def _rounded_mask(size: int, radius: int) -> Image.Image:
    m = Image.new("L", (size, size), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def _build(cx: float, cy: float, glow_passes: int = 3, glow_radius: int = 14):
    radius = int(SIZE * 0.22)
    base = _vertical_gradient(SIZE, BG_TOP, BG_BOTTOM)
    mask = _rounded_mask(SIZE, radius)
    canvas = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    canvas.paste(base, (0, 0), mask)

    draw = ImageDraw.Draw(canvas)
    inset = int(SIZE * 0.018)
    draw.rounded_rectangle([inset, inset, SIZE - 1 - inset, SIZE - 1 - inset],
                           radius=radius - inset, outline=BORDER, width=max(2, int(SIZE * 0.012)))

    glyph = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glyph)

    w, h, t = CHEVRON_W, CHEVRON_H, CHEVRON_THICKNESS
    p_top = (cx - w / 2, cy - h / 2)
    p_apex = (cx + w / 2, cy)
    p_bottom = (cx - w / 2, cy + h / 2)
    gd.line([p_top, p_apex, p_bottom], fill=GREEN, width=t, joint="curve")
    r = t / 2
    for p in (p_top, p_apex, p_bottom):
        gd.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=GREEN)

    ux0 = cx + w / 2 + UNDERSCORE_GAP
    uy0 = cy + UNDERSCORE_DY - UNDERSCORE_H / 2
    gd.rounded_rectangle([ux0, uy0, ux0 + UNDERSCORE_W, uy0 + UNDERSCORE_H],
                         radius=UNDERSCORE_H / 2, fill=GREEN)

    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    blurred = glyph.filter(ImageFilter.GaussianBlur(radius=glow_radius))
    for _ in range(glow_passes):
        glow = Image.alpha_composite(glow, blurred)
    canvas = Image.alpha_composite(canvas, glow)
    canvas = Image.alpha_composite(canvas, glyph)

    final = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    final.paste(canvas, (0, 0), mask)
    return final, (p_top, p_apex, p_bottom, ux0, uy0)


def main() -> None:
    # Pass 1: build at dead-center, measure the glyph group's true bounding box, then
    # re-render shifted so the *glyph* (not the square canvas) is visually centered.
    cx0, cy0 = SIZE / 2, SIZE / 2
    _, (p_top, p_apex, p_bottom, ux0, uy0) = _build(cx0, cy0)
    t = CHEVRON_THICKNESS
    min_x = min(p_top[0], p_bottom[0]) - t / 2
    max_x = ux0 + UNDERSCORE_W
    min_y = p_top[1] - t / 2
    max_y = uy0 + UNDERSCORE_H
    shift_x = SIZE / 2 - (min_x + max_x) / 2
    shift_y = SIZE / 2 - (min_y + max_y) / 2

    final, (p_top, p_apex, p_bottom, ux0, uy0) = _build(cx0 + shift_x, cy0 + shift_y)
    final.save(OUT_DIR / "icon_1024.png")

    for s in (16, 24, 32, 48, 64, 128, 256, 512, 1024):
        final.resize((s, s), Image.LANCZOS).save(OUT_DIR / f"icon_{s}.png")

    final.save(OUT_DIR / "icon.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
    final.save(OUT_DIR / "icon.icns")

    print("Wrote icon_16.png .. icon_1024.png, icon.ico, icon.icns to", OUT_DIR)
    print("Glyph coordinates (for keeping icon.svg in sync):")
    print(f"  chevron polyline: {p_top[0]:.1f},{p_top[1]:.1f} "
          f"{p_apex[0]:.1f},{p_apex[1]:.1f} {p_bottom[0]:.1f},{p_bottom[1]:.1f}")
    print(f"  underscore rect:  x={ux0:.1f} y={uy0:.1f} "
          f"w={UNDERSCORE_W} h={UNDERSCORE_H} rx={UNDERSCORE_H / 2}")


if __name__ == "__main__":
    main()
