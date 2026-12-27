#!/usr/bin/env python3
"""Convert raw sprites/scenes in assets/sprites_raw/ to native 16-bit pixel-locked PNGs in assets/sprites_clean/."""

from __future__ import annotations

import argparse
import statistics
import sys
from collections import deque
from pathlib import Path

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "assets" / "sprites_raw"
CLEAN_DIR = ROOT / "assets" / "sprites_clean"

BAYER_4X4 = (
    (0, 8, 2, 10),
    (12, 4, 14, 6),
    (3, 11, 1, 9),
    (15, 7, 13, 5),
)


def color_dist(c1: tuple[int, int, int], c2: tuple[int, int, int]) -> float:
    return ((c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2) ** 0.5


def border_bg_color(img: Image.Image) -> tuple[int, int, int]:
    w, h = img.size
    px = img.load()
    samples = []
    step_x = max(1, w // 32)
    step_y = max(1, h // 32)
    for x in range(0, w, step_x):
        for y in (0, h - 1):
            r, g, b, a = px[x, y]
            if a > 128:
                samples.append((r, g, b))
    for y in range(0, h, step_y):
        for x in (0, w - 1):
            r, g, b, a = px[x, y]
            if a > 128:
                samples.append((r, g, b))
    if not samples:
        return (255, 255, 255)
    return (
        int(statistics.median(c[0] for c in samples)),
        int(statistics.median(c[1] for c in samples)),
        int(statistics.median(c[2] for c in samples)),
    )


def strip_bottom_right_corner(img: Image.Image, bg: tuple[int, int, int], tol: float, corner_pct: float) -> None:
    w, h = img.size
    cw = max(1, int(w * corner_pct))
    ch = max(1, int(h * corner_pct))
    px = img.load()
    touched_fg = 0
    for y in range(h - ch, h):
        for x in range(w - cw, w):
            r, g, b, a = px[x, y]
            if a >= 128 and color_dist((r, g, b), bg) > tol:
                touched_fg += 1
            px[x, y] = (0, 0, 0, 0)
    if touched_fg > 0:
        print(f"  WARN: --strip-corner masked {touched_fg} non-background pixels in bottom-right {corner_pct:.0%}")


def edge_flood_remove_bg(img: Image.Image, bg: tuple[int, int, int], tol: float) -> Image.Image:
    out = img.copy()
    w, h = out.size
    px = out.load()
    visited = bytearray(w * h)
    q: deque[tuple[int, int]] = deque()

    def try_push(x: int, y: int) -> None:
        idx = y * w + x
        if visited[idx]:
            return
        r, g, b, a = px[x, y]
        if a < 128 or color_dist((r, g, b), bg) <= tol:
            visited[idx] = 1
            q.append((x, y))

    for x in range(w):
        try_push(x, 0)
        try_push(x, h - 1)
    for y in range(h):
        try_push(0, y)
        try_push(w - 1, y)

    while q:
        x, y = q.popleft()
        px[x, y] = (0, 0, 0, 0)
        if x > 0:
            try_push(x - 1, y)
        if x + 1 < w:
            try_push(x + 1, y)
        if y > 0:
            try_push(x, y - 1)
        if y + 1 < h:
            try_push(x, y + 1)
    return out


def remove_inner_white_holes(img: Image.Image, tol: float, max_pct: float) -> Image.Image:
    out = img.copy()
    w, h = out.size
    px = out.load()
    visited = bytearray(w * h)
    max_pixels = int(w * h * max_pct)
    white = (255, 255, 255)

    for sy in range(1, h - 1):
        for sx in range(1, w - 1):
            idx = sy * w + sx
            if visited[idx]:
                continue
            r, g, b, a = px[sx, sy]
            if a < 128 or color_dist((r, g, b), white) > tol:
                continue
            comp: list[tuple[int, int]] = []
            q: deque[tuple[int, int]] = deque([(sx, sy)])
            visited[idx] = 1
            touches_border = False
            dark_neighbors = 0
            total_neighbors = 0

            while q:
                x, y = q.popleft()
                comp.append((x, y))
                if x == 0 or y == 0 or x == w - 1 or y == h - 1:
                    touches_border = True
                for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                    if 0 <= nx < w and 0 <= ny < h:
                        nidx = ny * w + nx
                        nr, ng, nb, na = px[nx, ny]
                        if na >= 128 and color_dist((nr, ng, nb), white) <= tol:
                            if not visited[nidx]:
                                visited[nidx] = 1
                                q.append((nx, ny))
                        elif na >= 128:
                            total_neighbors += 1
                            if (nr + ng + nb) / 3.0 < 110:
                                dark_neighbors += 1

            if (
                not touches_border
                and len(comp) <= max_pixels
                and total_neighbors > 0
                and (dark_neighbors / total_neighbors) >= 0.5
            ):
                for x, y in comp:
                    px[x, y] = (0, 0, 0, 0)
    return out


def downsample_ignoring_transparent(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    w, h = img.size
    px = img.load()
    dst = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    dpx = dst.load()

    for gy in range(target_h):
        y0 = int(gy * h / target_h)
        y1 = max(y0 + 1, int((gy + 1) * h / target_h))
        for gx in range(target_w):
            x0 = int(gx * w / target_w)
            x1 = max(x0 + 1, int((gx + 1) * w / target_w))
            r_sum = g_sum = b_sum = 0
            opaque_cnt = 0
            total_cnt = 0
            for y in range(y0, min(y1, h)):
                for x in range(x0, min(x1, w)):
                    r, g, b, a = px[x, y]
                    total_cnt += 1
                    if a >= 128:
                        r_sum += r
                        g_sum += g
                        b_sum += b
                        opaque_cnt += 1
            if total_cnt > 0 and (opaque_cnt * 255 // total_cnt) >= 128 and opaque_cnt > 0:
                dpx[gx, gy] = (r_sum // opaque_cnt, g_sum // opaque_cnt, b_sum // opaque_cnt, 255)
            else:
                dpx[gx, gy] = (0, 0, 0, 0)
    return dst


def quantize_opaque_only(img: Image.Image, max_colors: int) -> Image.Image:
    w, h = img.size
    px = img.load()
    opaque_coords = []
    opaque_rgb = []
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a >= 128:
                opaque_coords.append((x, y))
                opaque_rgb.append((r, g, b))
    if not opaque_coords:
        return img

    strip = Image.new("RGB", (len(opaque_rgb), 1))
    strip.putdata(opaque_rgb)
    q_strip = strip.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    q_data = list(q_strip.get_flattened_data() if hasattr(q_strip, "get_flattened_data") else q_strip.getdata())

    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()
    for (x, y), (r, g, b) in zip(opaque_coords, q_data):
        opx[x, y] = (r, g, b, 255)
    return out


def apply_bayer_bias(img: Image.Image, strength: int = 12) -> Image.Image:
    out = img.copy()
    w, h = out.size
    px = out.load()
    for y in range(h):
        row = BAYER_4X4[y & 3]
        for x in range(w):
            r, g, b = px[x, y]
            bias = int(((row[x & 3] / 16.0) - 0.5) * strength)
            px[x, y] = (
                max(0, min(255, r + bias)),
                max(0, min(255, g + bias)),
                max(0, min(255, b + bias)),
            )
    return out


def process_sprite(path: Path, args: argparse.Namespace) -> Image.Image:
    tw = args.target_w or args.grid
    th = args.target_h or args.grid
    img = Image.open(path).convert("RGBA")
    # Detect whether input already has native transparency (from Nano Banana 3)
    alpha_extrema = img.getchannel("A").getextrema()
    has_native_alpha = alpha_extrema[0] < 128

    if args.keep_alpha and has_native_alpha:
        # Clean stray semi-transparent fringe pixels by binarizing alpha >= 128
        px = img.load()
        w, h = img.size
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a < 128:
                    px[x, y] = (0, 0, 0, 0)
                else:
                    px[x, y] = (r, g, b, 255)
    else:
        bg = border_bg_color(img)
        if args.strip_corner:
            strip_bottom_right_corner(img, bg, args.bg_tol, args.corner_pct)
        img = edge_flood_remove_bg(img, bg, args.bg_tol)
        if args.remove_inner_white:
            img = remove_inner_white_holes(img, args.bg_tol, args.inner_max_pct)

    bbox = img.getbbox()
    if bbox and not args.no_crop:
        img = img.crop(bbox)
    # Pad to target aspect ratio before downsampling so sprite is never stretched
    target_ar = tw / th
    cur_ar = img.width / max(1, img.height)
    if cur_ar > target_ar:
        pad_w = img.width
        pad_h = max(img.height, int(round(img.width / target_ar)))
    else:
        pad_h = img.height
        pad_w = max(img.width, int(round(img.height * target_ar)))
    canvas = Image.new("RGBA", (pad_w, pad_h), (0, 0, 0, 0))
    canvas.paste(img, ((pad_w - img.width) // 2, (pad_h - img.height) // 2))

    small = downsample_ignoring_transparent(canvas, tw, th)
    max_colors = args.colors if args.colors is not None else 16
    quant = quantize_opaque_only(small, max_colors)
    if args.scale == 1:
        return quant
    return quant.resize((tw * args.scale, th * args.scale), Image.Resampling.NEAREST)


def process_scene(path: Path, args: argparse.Namespace) -> Image.Image:
    tw = args.target_w or 180
    th = args.target_h or 320
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if args.patch_corner:
        pw = max(1, int(w * 0.12))
        ph = max(1, int(h * 0.10))
        x0, y0 = w - pw, h - ph
        px = img.load()
        samples = [px[x, y] for x in range(max(0, x0 - 12), w) for y in range(max(0, y0 - 12), y0)]
        if samples:
            fill = tuple(int(statistics.median(c[i] for c in samples)) for i in range(3))
            for y in range(y0, h):
                for x in range(x0, w):
                    px[x, y] = fill
    small = img.resize((tw, th), Image.Resampling.BOX)
    if args.bayer:
        small = apply_bayer_bias(small, strength=14)
    max_colors = args.colors if args.colors is not None else 28
    quant = small.quantize(colors=max_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    if args.scale == 1:
        return quant
    return quant.resize((tw * args.scale, th * args.scale), Image.Resampling.NEAREST)


def process_bg916(path: Path, args: argparse.Namespace) -> Image.Image:
    img = Image.open(path).convert("RGB")
    w, h = img.size
    if args.patch_corner:
        pw = max(1, int(w * 0.12))
        ph = max(1, int(h * 0.10))
        x0, y0 = w - pw, h - ph
        px = img.load()
        samples = [px[x, y] for x in range(max(0, x0 - 12), w) for y in range(max(0, y0 - 12), y0)]
        if samples:
            fill = tuple(int(statistics.median(c[i] for c in samples)) for i in range(3))
            for y in range(y0, h):
                for x in range(x0, w):
                    px[x, y] = fill
    return img.resize((1080, 1920), Image.Resampling.NEAREST)


def main() -> int:
    parser = argparse.ArgumentParser(description="Pixel-lock raw sprites or native 180x320 scenes.")
    parser.add_argument("--file", help="Single filename inside assets/sprites_raw/ (or relative/absolute path)")
    parser.add_argument("--out", help="Optional explicit output PNG path")
    parser.add_argument("--mode", choices=["sprite", "scene", "bg916"], default="sprite")
    parser.add_argument("--keep-alpha", action="store_true", help="Preserve native alpha if present; fallback to edge flood-fill otherwise")
    parser.add_argument("--bg-tol", type=float, default=28.0)
    parser.add_argument("--remove-inner-white", action="store_true")
    parser.add_argument("--inner-max-pct", type=float, default=0.04)
    parser.add_argument("--strip-corner", action="store_true")
    parser.add_argument("--corner-pct", type=float, default=0.08)
    parser.add_argument("--patch-corner", action="store_true")
    parser.add_argument("--bayer", action="store_true", help="Apply subtle 4x4 Bayer dithering on scene backgrounds")
    parser.add_argument("--grid", type=int, default=48, help="Square fallback grid when --target-w/--target-h omitted")
    parser.add_argument("--target-w", type=int, default=None, help="Native target width (e.g. 180, 72, 32)")
    parser.add_argument("--target-h", type=int, default=None, help="Native target height (e.g. 320, 72, 32)")
    parser.add_argument("--colors", type=int, default=None, help="Max opaque palette colors (default: 16 sprites, 28 scenes)")
    parser.add_argument("--no-crop", action="store_true", help="Do not trim transparent bbox (keeps aligned silhouettes)")
    parser.add_argument("--scale", type=int, default=1, help="Integer NEAREST upscale factor (default 1 = true native)")
    parser.add_argument("--purge-raw", action="store_true", help="Opt-in: delete raw source after processing")
    args = parser.parse_args()

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    if args.file:
        p = Path(args.file)
        targets = [p if p.exists() else RAW_DIR / args.file]
    else:
        targets = sorted(
            p for p in RAW_DIR.iterdir()
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        )

    if not targets:
        print(f"No image files found in {RAW_DIR.relative_to(ROOT)}")
        return 0

    for src in targets:
        if not src.exists():
            print(f"FAIL: missing raw file {src}")
            return 1
        if args.mode == "scene":
            out_img = process_scene(src, args)
        elif args.mode == "bg916":
            out_img = process_bg916(src, args)
        else:
            out_img = process_sprite(src, args)
        dst = Path(args.out) if args.out else (CLEAN_DIR / f"{src.stem}.png")
        dst.parent.mkdir(parents=True, exist_ok=True)
        out_img.save(dst, format="PNG")
        print(f"OK  {src.name} -> {dst} ({out_img.width}x{out_img.height}, mode={args.mode}, scale={args.scale})")
        if args.purge_raw:
            src.unlink()
            print(f"    purged raw: {src.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
