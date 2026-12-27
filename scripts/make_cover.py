#!/usr/bin/env python3
"""Generate exact 1080x1350 (4:5) pixel-crisp covers from native 270x480 keyframes.

Always upscales via nearest-neighbor first (4x -> 1080x1920) and crops exact 1080x1350
so there are zero 1080x1348 rounding bugs. Overlays crisp Silkscreen-Bold title inside
the inner 1:1 IG profile-grid safe band with hard #090C14 outline + 1px shadow.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
FONT_PATH = ROOT / "assets" / "fonts" / "Silkscreen-Bold.ttf"
TARGET_W, TARGET_H = 1080, 1350
INK = (9, 12, 20, 255)


def _hex_to_rgba(hex_color: str) -> tuple[int, int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), 255)


def _prepare_canvas(src: Image.Image, crop_y: int | None = None) -> Image.Image:
    im = src.convert("RGBA")
    w, h = im.size
    if (w, h) == (270, 480):
        # Exact 4x integer nearest-neighbor upscale -> 1080x1920
        im = im.resize((1080, 1920), Image.Resampling.NEAREST)
        w, h = im.size
    elif w < TARGET_W or h < TARGET_H:
        scale = max(TARGET_W / w, TARGET_H / h)
        nw = max(TARGET_W, int(round(w * scale)))
        nh = max(TARGET_H, int(round(h * scale)))
        # Ensure integer multiple if exact 4:5 or 9:16 fits cleanly
        im = im.resize((nw, nh), Image.Resampling.NEAREST)
        w, h = im.size
    elif w != TARGET_W:
        nh = max(TARGET_H, int(round(h * (TARGET_W / w))))
        im = im.resize((TARGET_W, nh), Image.Resampling.NEAREST)
        w, h = im.size

    x0 = max(0, (w - TARGET_W) // 2)
    if crop_y is None:
        y0 = int(round((h - TARGET_H) * 0.42))
    else:
        y0 = int(crop_y)
    y0 = max(0, min(h - TARGET_H, y0))
    return im.crop((x0, y0, x0 + TARGET_W, y0 + TARGET_H))


def _draw_pixel_title(
    canvas: Image.Image,
    title: str,
    title_color: str = "#FFD043",
    title_y: int = 240,
    font_size: int = 56,
) -> Image.Image:
    if not title.strip():
        return canvas
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = ImageFont.truetype(str(FONT_PATH), size=font_size) if FONT_PATH.exists() else ImageFont.load_default()
    lines = [ln.strip().upper() for ln in title.replace("\\n", "\n").splitlines() if ln.strip()]
    fill = _hex_to_rgba(title_color)
    line_step = int(round(font_size * 1.28))

    for i, line in enumerate(lines):
        cy = title_y + i * line_step
        cx = TARGET_W // 2
        # Hard 4-dir pixel outline + 4px (=1px native @4x) hard drop shadow, zero blur
        for ox, oy in ((-4, 0), (4, 0), (0, -4), (0, 4), (-4, -4), (4, -4), (-4, 4), (4, 4), (4, 8)):
            draw.text((cx + ox, cy + oy), line, font=font, fill=INK, anchor="mm")
        draw.text((cx, cy), line, font=font, fill=fill, anchor="mm")
    return Image.alpha_composite(canvas, overlay)


def make_cover(
    in_path: Path,
    out_path: Path,
    title: str = "",
    title_color: str = "#FFD043",
    title_y: int = 250,
    font_size: int = 56,
    crop_y: int | None = None,
) -> Path:
    with Image.open(in_path) as src:
        canvas = _prepare_canvas(src, crop_y=crop_y)
    canvas = _draw_pixel_title(canvas, title=title, title_color=title_color, title_y=title_y, font_size=font_size)
    out = canvas.convert("RGB")
    if out.size != (TARGET_W, TARGET_H):
        raise RuntimeError(f"Internal error: expected {TARGET_W}x{TARGET_H}, got {out.size}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_path, format="PNG")
    print(f"OK  COVER: {out_path} ({out.size[0]}x{out.size[1]}, {out_path.stat().st_size:,} bytes)")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Create exact 1080x1350 (4:5) pixel-crisp cover PNG.")
    parser.add_argument("--input", "-i", required=True, help="Input keyframe PNG (e.g. native 270x480)")
    parser.add_argument("--out", "-o", required=True, help="Output 1080x1350 PNG path")
    parser.add_argument("--title", default="", help="Optional Silkscreen-Bold title (use \\n for line break)")
    parser.add_argument("--color", default="#FFD043", help="Title hex color (default Festival Gold #FFD043)")
    parser.add_argument("--title-y", type=int, default=250, help="Top line center Y inside 1080x1350")
    parser.add_argument("--font-size", type=int, default=56, help="Silkscreen-Bold pixel size (multiple of 4 recommended)")
    parser.add_argument("--crop-y", type=int, default=None, help="Optional Y crop offset on 1080x1920 upscale")
    args = parser.parse_args()

    inp = Path(args.input)
    if not inp.exists():
        print(f"FAIL: input not found: {inp}", file=sys.stderr)
        return 1
    make_cover(inp, Path(args.out), title=args.title, title_color=args.color, title_y=args.title_y, font_size=args.font_size, crop_y=args.crop_y)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
