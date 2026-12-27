"""Slice and polish the 2 new raw assets into C:\\elite-ball-projects\\assets\\sprites\\.

Inputs (auto-detected or exact filenames in assets/sprites_raw/):
- raw_macro_arm_low (756x1344) -> bg_macro_arm_low.png (270x480)
- raw_fx_extras (1024x1024 2x2) ->
    * TL: spr_mct_gate.png (~36x22)
    * TR: spr_muscle_belly.png (~56x32)
    * BL: spr_shield_check.png (~32x36)
    * BR: spr_spark_burst.png (~36x36)
"""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageDraw

RAW_DIR = Path(r"C:\elite-ball-projects\assets\sprites_raw")
OUT_DIR = Path(r"C:\elite-ball-projects\assets\sprites")
PREVIEW_PATH = Path(r"C:\elite-ball-projects\assets\sprites_extra_preview.png")

ARM_LOW_FILE = RAW_DIR / "watermark-removed-47145839-7626-4237-8704-040c7a7b9481.webp"
FX_EXTRAS_FILE = RAW_DIR / "d3998095-b119-4028-a103-939501d9c0b6.webp"


def quantize_flat(img_rgba: Image.Image, colors: int = 32) -> Image.Image:
    """Clean flat quantization preserving alpha channel with zero Floyd-Steinberg speckle."""
    rgba = img_rgba.convert("RGBA")
    arr = np.array(rgba, dtype=np.uint8)
    alpha = arr[:, :, 3]
    rgb = Image.fromarray(arr[:, :, :3], mode="RGB")
    q = rgb.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    q_rgb = np.array(q.convert("RGB"), dtype=np.uint8)
    out = np.dstack([q_rgb, alpha])
    return Image.fromarray(out, mode="RGBA")


def remove_white_bg_floodfill(img_rgba: Image.Image, tol: int = 30) -> Image.Image:
    """Remove exterior white background via border-connected BFS without touching interior highlights."""
    arr = np.array(img_rgba.convert("RGBA"), dtype=np.uint8)
    h, w, _ = arr.shape
    # If already mostly transparent around border, keep existing alpha
    border_alpha = np.concatenate([arr[0, :, 3], arr[-1, :, 3], arr[:, 0, 3], arr[:, -1, 3]])
    if np.mean(border_alpha < 20) > 0.7:
        return img_rgba.convert("RGBA")

    is_white = (
        (arr[:, :, 0] >= 255 - tol)
        & (arr[:, :, 1] >= 255 - tol)
        & (arr[:, :, 2] >= 255 - tol)
    )
    visited = np.zeros((h, w), dtype=bool)
    q: deque[Tuple[int, int]] = deque()

    for x in range(w):
        for y in (0, h - 1):
            if is_white[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_white[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_white[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    arr[visited, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


def trim_and_resize(
    img_rgba: Image.Image,
    max_w: int,
    max_h: int,
    colors: int = 28,
    snap_dark_edges: bool = True,
) -> Image.Image:
    arr = np.array(img_rgba.convert("RGBA"), dtype=np.uint8)
    mask = arr[:, :, 3] > 24
    ys, xs = np.where(mask)
    if len(xs) == 0:
        raise ValueError("Empty sprite after background removal")
    crop = img_rgba.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    # Preserve aspect ratio inside (max_w - 2, max_h - 2) then add 1px transparent margin
    avail_w = max(4, max_w - 2)
    avail_h = max(4, max_h - 2)
    scale = min(avail_w / crop.width, avail_h / crop.height)
    nw = max(4, int(round(crop.width * scale)))
    nh = max(4, int(round(crop.height * scale)))

    resized = crop.resize((nw, nh), Image.Resampling.BOX)
    r_arr = np.array(resized, dtype=np.uint8)
    # Crisp binary alpha cutoff so zero semi-transparent fringe exists on pixel grid
    r_arr[:, :, 3] = np.where(r_arr[:, :, 3] >= 110, 255, 0)

    # Gently snap dark edge pixels toward #090C14
    if snap_dark_edges:
        opaque = r_arr[:, :, 3] == 255
        dark = opaque & (r_arr[:, :, 0] < 38) & (r_arr[:, :, 1] < 42) & (r_arr[:, :, 2] < 52)
        r_arr[dark, 0] = 9
        r_arr[dark, 1] = 12
        r_arr[dark, 2] = 20

    clean = quantize_flat(Image.fromarray(r_arr, mode="RGBA"), colors=colors)
    out = Image.new("RGBA", (nw + 2, nh + 2), (0, 0, 0, 0))
    out.paste(clean, (1, 1))
    return out


def process_bg(src_path: Path, dst_path: Path) -> Tuple[int, int]:
    im = Image.open(src_path).convert("RGBA")
    # Center-crop to exact 9:16
    w, h = im.size
    target_ratio = 9 / 16
    cur_ratio = w / h
    if abs(cur_ratio - target_ratio) > 0.005:
        if cur_ratio > target_ratio:
            nw = int(round(h * target_ratio))
            x0 = (w - nw) // 2
            im = im.crop((x0, 0, x0 + nw, h))
        else:
            nh = int(round(w / target_ratio))
            y0 = (h - nh) // 2
            im = im.crop((0, y0, w, y0 + nh))
    down = im.resize((270, 480), Image.Resampling.BOX)
    q = quantize_flat(down, colors=32)
    q.save(dst_path)
    return q.size


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    exported = []

    # 1. bg_macro_arm_low.png
    bg_out = OUT_DIR / "bg_macro_arm_low.png"
    sz = process_bg(ARM_LOW_FILE, bg_out)
    exported.append((bg_out.name, sz))

    # 2. 2x2 fx extras sheet
    fx = Image.open(FX_EXTRAS_FILE).convert("RGBA")
    fw, fh = fx.size
    hw, hh = fw // 2, fh // 2
    quads = [
        ("spr_mct_gate.png", (0, 0, hw, hh), 36, 22, 28, True),
        ("spr_muscle_belly.png", (hw, 0, fw, hh), 56, 32, 28, True),
        ("spr_shield_check.png", (0, hh, hw, fh), 32, 36, 28, True),
        ("spr_spark_burst.png", (hw, hh, fw, fh), 36, 36, 24, False),
    ]

    for name, box, mw, mh, cols, snap_dark in quads:
        cell = fx.crop(box)
        nobg = remove_white_bg_floodfill(cell, tol=28)
        spr = trim_and_resize(nobg, mw, mh, colors=cols, snap_dark_edges=snap_dark)
        dst = OUT_DIR / name
        spr.save(dst)
        exported.append((name, spr.size))

    # Build 4x NEAREST preview sheet for the 4 sliced sprites
    sheet = Image.new("RGBA", (960, 320), (10, 14, 26, 255))
    draw = ImageDraw.Draw(sheet)
    for idx, (name, sz) in enumerate(exported[1:]):
        im = Image.open(OUT_DIR / name).convert("RGBA")
        up = im.resize((im.width * 4, im.height * 4), Image.Resampling.NEAREST)
        cx = 120 + idx * 240
        cy = 150
        # subtle checkerboard box
        bx0, by0 = cx - 95, cy - 95
        for y in range(by0, by0 + 190, 10):
            for x in range(bx0, bx0 + 190, 10):
                c = (20, 28, 46, 255) if ((x // 10 + y // 10) % 2 == 0) else (14, 20, 34, 255)
                draw.rectangle([x, y, x + 9, y + 9], fill=c)
        sheet.alpha_composite(up, (cx - up.width // 2, cy - up.height // 2))
        draw.text((bx0 + 6, by0 + 198), f"{name} ({sz[0]}x{sz[1]})", fill=(255, 210, 63, 255))
    sheet.save(PREVIEW_PATH)

    print("=== EXPORTED 5 NEW SPRITES ===")
    for name, sz in exported:
        print(f"  {name}: {sz[0]}x{sz[1]}")
    print(f"Preview saved -> {PREVIEW_PATH}")


if __name__ == "__main__":
    main()
