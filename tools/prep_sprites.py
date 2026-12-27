"""Prepare raw AI/pixel sheets from assets/sprites_raw/ into pixel-grid PNGs in assets/sprites/."""

from __future__ import annotations

from collections import deque
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\elite-ball-projects")
RAW_DIR = ROOT / "assets" / "sprites_raw"
OUT_DIR = ROOT / "assets" / "sprites"
PREVIEW_PATH = ROOT / "assets" / "sprites_preview.png"

INK_RGB = np.array([0x09, 0x0C, 0x14], dtype=np.uint8)
SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp"}


def discover_raw_files(raw_dir: Path) -> dict[str, Path]:
    """Match explicit raw_* filenames first, then classify remaining UUID files by visual features."""
    files = sorted(
        p for p in raw_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
    )
    roles: dict[str, Path] = {}
    used: set[Path] = set()

    name_keys = [
        "raw_macro_arm",
        "raw_muscle_cutaway",
        "raw_ldh_parts",
        "raw_molecules_sheet",
    ]
    for key in name_keys:
        for p in files:
            if p not in used and key in p.stem.lower():
                roles[key] = p
                used.add(p)
                break

    remaining = [p for p in files if p not in used]
    if not remaining:
        return roles

    portraits: list[tuple[Path, float]] = []
    sheets: list[tuple[Path, float]] = []

    for p in remaining:
        with Image.open(p) as im:
            rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
            h, w, _ = rgb.shape
            if h > w * 1.3:
                # Score muscle cutaway vs macro arm: cutaway has strong red+yellow bands across middle/lower rows
                mid = rgb[int(h * 0.35) : int(h * 0.85), :, :]
                warm_mask = (mid[:, :, 0] > 140) & (mid[:, :, 0] > mid[:, :, 2] + 45)
                portraits.append((p, float(warm_mask.mean())))
            else:
                # Score 2x2 machine sheet vs 10-icon molecules sheet by counting horizontal non-white bands:
                # 2x2 machine sheet has 2 main rows; 10-icon sheet has 4 icon rows (+ text rows = 8 bands).
                non_white = (rgb < 235).any(axis=2)
                row_active = non_white.mean(axis=1) > 0.015
                bands = 0
                in_band = False
                for active in row_active:
                    if active and not in_band:
                        bands += 1
                        in_band = True
                    elif not active and in_band:
                        in_band = False
                sheets.append((p, float(bands)))

    if portraits:
        portraits.sort(key=lambda item: item[1], reverse=True)
        if "raw_muscle_cutaway" not in roles and portraits:
            roles["raw_muscle_cutaway"] = portraits.pop(0)[0]
        if "raw_macro_arm" not in roles and portraits:
            roles["raw_macro_arm"] = portraits.pop(0)[0]

    if sheets:
        # More horizontal bands -> 10-icon molecules sheet; fewer bands (2) -> 2x2 machine sheet
        sheets.sort(key=lambda item: item[1], reverse=True)
        if "raw_molecules_sheet" not in roles and sheets:
            roles["raw_molecules_sheet"] = sheets.pop(0)[0]
        if "raw_ldh_parts" not in roles and sheets:
            roles["raw_ldh_parts"] = sheets.pop(0)[0]

    return roles


def center_crop_9_16(im: Image.Image) -> Image.Image:
    w, h = im.size
    target_ratio = 9.0 / 16.0
    cur_ratio = w / h
    if abs(cur_ratio - target_ratio) < 0.005:
        return im
    if cur_ratio > target_ratio:
        new_w = int(round(h * target_ratio))
        left = (w - new_w) // 2
        return im.crop((left, 0, left + new_w, h))
    new_h = int(round(w / target_ratio))
    top = (h - new_h) // 2
    return im.crop((0, top, w, top + new_h))


def quantize_rgb_clean(rgb_im: Image.Image, colors: int = 32) -> Image.Image:
    """Clean median-cut quantization with ZERO dithering speckle."""
    pal = rgb_im.convert("RGB").quantize(
        colors=colors,
        method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE,
    )
    return pal.convert("RGB")


def process_background(src: Path, dst: Path, colors: int = 32) -> tuple[int, int]:
    with Image.open(src) as im:
        im = center_crop_9_16(im.convert("RGBA"))
        small = im.resize((270, 480), resample=Image.Resampling.BOX)
        q_rgb = quantize_rgb_clean(small.convert("RGB"), colors=colors)
        out = q_rgb.convert("RGBA")
        out.save(dst, format="PNG", optimize=True)
        return out.size


def has_existing_transparency(arr: np.ndarray) -> bool:
    alpha = arr[:, :, 3]
    border = np.concatenate([alpha[0, :], alpha[-1, :], alpha[:, 0], alpha[:, -1]])
    return float((border < 128).mean()) > 0.25


def flood_fill_white(
    arr: np.ndarray,
    tol: int = 32,
    seeds: list[tuple[int, int]] | None = None,
) -> np.ndarray:
    """Remove white/near-white background via 4-connected BFS flood-fill from border or explicit seeds."""
    out = arr.copy()
    h, w, _ = out.shape
    rgb = out[:, :, :3].astype(np.int16)
    alpha = out[:, :, 3]

    thresh = 255 - tol
    is_bg = (
        (alpha < 20)
        | (
            (rgb[:, :, 0] >= thresh)
            & (rgb[:, :, 1] >= thresh)
            & (rgb[:, :, 2] >= thresh)
        )
    )

    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    if seeds is None:
        for x in range(w):
            for y in (0, h - 1):
                if is_bg[y, x] and not visited[y, x]:
                    visited[y, x] = True
                    q.append((y, x))
        for y in range(h):
            for x in (0, w - 1):
                if is_bg[y, x] and not visited[y, x]:
                    visited[y, x] = True
                    q.append((y, x))
    else:
        for sx, sy in seeds:
            if 0 <= sy < h and 0 <= sx < w and is_bg[sy, sx] and not visited[sy, sx]:
                visited[sy, sx] = True
                q.append((sy, sx))

    while q:
        cy, cx = q.popleft()
        out[cy, cx, 3] = 0
        if cy > 0 and not visited[cy - 1, cx] and is_bg[cy - 1, cx]:
            visited[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and not visited[cy + 1, cx] and is_bg[cy + 1, cx]:
            visited[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and not visited[cy, cx - 1] and is_bg[cy, cx - 1]:
            visited[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and not visited[cy, cx + 1] and is_bg[cy, cx + 1]:
            visited[cy, cx + 1] = True
            q.append((cy, cx + 1))

    return out


def remove_soft_cyan_aura(arr: np.ndarray) -> np.ndarray:
    """Gently clear very bright pale-cyan outer haze around spr_nadh without eating dark outlines."""
    out = arr.copy()
    h, w, _ = out.shape
    rgb = out[:, :, :3].astype(np.int16)
    alpha = out[:, :, 3]

    # Very light cyan-white glow pixels (high brightness, low red gap)
    is_haze = (
        (alpha > 0)
        & (rgb[:, :, 2] >= 220)
        & (rgb[:, :, 1] >= 220)
        & (rgb[:, :, 0] >= 185)
    )
    # Only clear haze connected to transparent exterior
    visited = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for y in range(h):
        for x in range(w):
            if alpha[y, x] == 0:
                visited[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_haze[ny, nx]:
                visited[ny, nx] = True
                out[ny, nx, 3] = 0
                q.append((ny, nx))
    return out


def crop_out_bottom_label(arr: np.ndarray) -> np.ndarray:
    """Discard the black text label underneath an icon by finding the horizontal transparent gap."""
    alpha = arr[:, :, 3]
    row_counts = (alpha > 20).sum(axis=1)
    h = len(row_counts)

    # Locate contiguous non-empty vertical bands
    bands: list[tuple[int, int]] = []
    in_band = False
    start = 0
    for y in range(h):
        if row_counts[y] > 0 and not in_band:
            in_band = True
            start = y
        elif row_counts[y] == 0 and in_band:
            in_band = False
            bands.append((start, y))
    if in_band:
        bands.append((start, h))

    if len(bands) >= 2:
        # The last band near the bottom (height < 22% of cell) is the text label
        last_start, last_end = bands[-1]
        if last_start > h * 0.55 and (last_end - last_start) < h * 0.25:
            return arr[:last_start, :, :]

    # Fallback: keep top 74% of cell if no clean gap was detected
    return arr[: int(h * 0.74), :, :]


def trim_and_polish_sprite(
    arr: np.ndarray,
    target_w: int,
    target_h: int,
    force_square: bool = False,
    colors: int = 28,
) -> Image.Image:
    """Trim padding, downscale cleanly to pixel-grid size, quantize, snap stray dark edges, keep 1px margin."""
    alpha = arr[:, :, 3]
    ys, xs = np.where(alpha > 20)
    if len(xs) == 0 or len(ys) == 0:
        return Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))

    cropped = arr[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1, :]
    ch, cw, _ = cropped.shape

    inner_w = max(4, target_w - 2)
    inner_h = max(4, target_h - 2)
    scale = min(inner_w / cw, inner_h / ch)
    new_w = max(1, int(round(cw * scale)))
    new_h = max(1, int(round(ch * scale)))

    pil_crop = Image.fromarray(cropped, mode="RGBA")
    # Premultiply RGB by alpha before BOX downscale to prevent white fringe bleeding
    rgba_f = cropped.astype(np.float32)
    a_norm = rgba_f[:, :, 3:4] / 255.0
    premult = np.concatenate([rgba_f[:, :, :3] * a_norm, rgba_f[:, :, 3:4]], axis=2)
    premult_im = Image.fromarray(np.clip(premult, 0, 255).astype(np.uint8), mode="RGBA")
    resized = premult_im.resize((new_w, new_h), resample=Image.Resampling.BOX)
    r_arr = np.asarray(resized, dtype=np.float32)

    # Hard crisp alpha threshold for pixel-grid sharpness (zero semi-transparent blur)
    mask = r_arr[:, :, 3] >= 120
    a_safe = np.maximum(r_arr[:, :, 3:4] / 255.0, 1e-4)
    unpremult_rgb = np.clip(r_arr[:, :, :3] / a_safe, 0, 255).astype(np.uint8)
    unpremult_rgb[~mask] = 0

    # Quantize only opaque pixels cleanly
    q_im = quantize_rgb_clean(Image.fromarray(unpremult_rgb, mode="RGB"), colors=colors)
    q_rgb = np.asarray(q_im, dtype=np.uint8).copy()

    # Gently snap stray dark edge pixels on the 1px outer silhouette toward studio ink #090C14
    padded_mask = np.pad(mask, 1, mode="constant", constant_values=False)
    is_edge = mask & (
        (~padded_mask[:-2, 1:-1])
        | (~padded_mask[2:, 1:-1])
        | (~padded_mask[1:-1, :-2])
        | (~padded_mask[1:-1, 2:])
    )
    luma = (
        0.299 * q_rgb[:, :, 0]
        + 0.587 * q_rgb[:, :, 1]
        + 0.114 * q_rgb[:, :, 2]
    )
    dark_edge = is_edge & (luma < 52)
    q_rgb[dark_edge] = INK_RGB

    out_rgba = np.zeros((new_h, new_w, 4), dtype=np.uint8)
    out_rgba[:, :, :3] = q_rgb
    out_rgba[mask, 3] = 255
    sprite_im = Image.fromarray(out_rgba, mode="RGBA")

    if force_square:
        canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
        ox = (target_w - new_w) // 2
        oy = (target_h - new_h) // 2
        canvas.paste(sprite_im, (ox, oy))
        return canvas

    # Tight bounds with exact 1px transparent margin
    canvas = Image.new("RGBA", (new_w + 2, new_h + 2), (0, 0, 0, 0))
    canvas.paste(sprite_im, (1, 1))
    return canvas


def process_ldh_sheet(src: Path, out_dir: Path) -> dict[str, tuple[int, int]]:
    results: dict[str, tuple[int, int]] = {}
    with Image.open(src) as im:
        arr = np.asarray(im.convert("RGBA"))
    if not has_existing_transparency(arr):
        arr = flood_fill_white(arr, tol=30)

    h, w, _ = arr.shape
    mh, mw = h // 2, w // 2
    quads = {
        "machine_glycolysis.png": (arr[0:mh, 0:mw], (76, 76), False, False),
        "gear_glycolysis.png": (arr[0:mh, mw:w], (30, 30), True, True),
        "machine_ldh_base.png": (arr[mh:h, 0:mw], (84, 84), False, True),
        "machine_ldh_jaw.png": (arr[mh:h, mw:w], (48, 24), False, False),
    }

    for name, (quad, (tw, th), force_sq, clear_center) in quads.items():
        q_clean = quad.copy()
        if clear_center:
            # Find white cavity near quadrant center (gear axle hole or LDH portal slot)
            qh, qw, _ = q_clean.shape
            cy, cx = qh // 2, qw // 2
            seeds: list[tuple[int, int]] = []
            for dy in range(-qh // 6, qh // 6 + 1, 6):
                for dx in range(-qw // 6, qw // 6 + 1, 6):
                    py, px = cy + dy, cx + dx
                    if 0 <= py < qh and 0 <= px < qw:
                        r, g, b, a = q_clean[py, px]
                        if a > 20 and r >= 225 and g >= 225 and b >= 225:
                            seeds.append((px, py))
            if seeds:
                q_clean = flood_fill_white(q_clean, tol=30, seeds=seeds)

        out_im = trim_and_polish_sprite(q_clean, tw, th, force_square=force_sq, colors=30)
        out_path = out_dir / name
        out_im.save(out_path, format="PNG", optimize=True)
        results[name] = out_im.size

    return results


def find_contiguous_bands(mask_1d: np.ndarray, min_len: int = 4) -> list[tuple[int, int]]:
    bands: list[tuple[int, int]] = []
    in_band = False
    start = 0
    for idx, val in enumerate(mask_1d):
        if val and not in_band:
            in_band = True
            start = idx
        elif not val and in_band:
            in_band = False
            if idx - start >= min_len:
                bands.append((start, idx))
    if in_band and len(mask_1d) - start >= min_len:
        bands.append((start, len(mask_1d)))
    return bands


def process_molecules_sheet(src: Path, out_dir: Path) -> dict[str, tuple[int, int]]:
    results: dict[str, tuple[int, int]] = {}
    with Image.open(src) as im:
        arr = np.asarray(im.convert("RGBA"))

    h, w, _ = arr.shape
    non_white = (arr[:, :, :3] < 235).any(axis=2) & (arr[:, :, 3] > 20)

    # Detect all horizontal content bands and keep the 4 tallest (= the 4 icon rows, excluding thin text rows)
    row_bands = find_contiguous_bands(non_white.sum(axis=1) > 8, min_len=6)
    icon_rows = sorted(
        sorted(row_bands, key=lambda b: b[1] - b[0], reverse=True)[:4],
        key=lambda b: b[0],
    )
    if len(icon_rows) != 4:
        # Fallback to uniform 4 rows if band detection ever disagrees
        step = h // 4
        icon_rows = [(r * step, (r + 1) * step) for r in range(4)]

    col_w = w // 3

    grid_specs = [
        (0, 0, "spr_lactate.png", (26, 26), 32, False, False),
        (0, 1, "spr_atp.png", (20, 20), 32, False, False),
        (0, 2, "spr_glucose.png", (26, 26), 32, False, False),
        (1, 0, "spr_pyruvate.png", (22, 22), 32, False, True),
        (1, 1, "spr_h_plus.png", (18, 18), 32, False, False),
        (1, 2, "spr_nad_plus.png", (20, 30), 32, False, False),
        (2, 0, "spr_nadh.png", (20, 30), 36, True, False),
        (2, 1, "spr_rbc.png", (24, 16), 32, False, False),
        (2, 2, "spr_heart.png", (56, 56), 32, False, False),
        (3, 0, "spr_liver.png", (56, 48), 32, False, False),
    ]

    for r, c, name, (tw, th), tol, clean_aura, clear_center in grid_specs:
        ry0, ry1 = icon_rows[r]
        y0 = max(0, ry0 - 6)
        y1 = min(h, ry1 + 6)
        x0 = c * col_w
        x1 = (c + 1) * col_w if c < 2 else w
        cell = arr[y0:y1, x0:x1].copy()

        if not has_existing_transparency(cell):
            cell = flood_fill_white(cell, tol=tol)
        if clean_aura:
            cell = remove_soft_cyan_aura(cell)

        # In case a tiny text line still slipped inside margin, keep only the tallest vertical band
        cell_bands = find_contiguous_bands((cell[:, :, 3] > 20).sum(axis=1) > 0, min_len=4)
        if len(cell_bands) >= 2:
            main_y0, main_y1 = max(cell_bands, key=lambda b: b[1] - b[0])
            cell = cell[main_y0:main_y1, :, :]

        if clear_center:
            # Clear interior white triangle of spr_pyruvate
            ch, cw, _ = cell.shape
            cy, cx = int(ch * 0.56), cw // 2
            seeds = []
            for dy in range(-ch // 8, ch // 8 + 1, 4):
                for dx in range(-cw // 8, cw // 8 + 1, 4):
                    py, px = cy + dy, cx + dx
                    if 0 <= py < ch and 0 <= px < cw:
                        pr, pg, pb, pa = cell[py, px]
                        if pa > 20 and pr >= 225 and pg >= 225 and pb >= 225:
                            seeds.append((px, py))
            if seeds:
                cell = flood_fill_white(cell, tol=32, seeds=seeds)

        out_im = trim_and_polish_sprite(cell, tw, th, force_square=False, colors=28)
        out_path = out_dir / name
        out_im.save(out_path, format="PNG", optimize=True)
        results[name] = out_im.size

    return results


def draw_checkerboard(
    canvas: Image.Image,
    x0: int,
    y0: int,
    w: int,
    h: int,
    tile: int = 12,
) -> None:
    draw = ImageDraw.Draw(canvas)
    c1 = (0x13, 0x1B, 0x2E, 255)
    c2 = (0x1B, 0x26, 0x40, 255)
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            col = c1 if ((x // tile) + (y // tile)) % 2 == 0 else c2
            draw.rectangle(
                [x0 + x, y0 + y, min(x0 + x + tile - 1, x0 + w - 1), min(y0 + y + tile - 1, y0 + h - 1)],
                fill=col,
            )


def render_contact_sheet(out_dir: Path, preview_path: Path, dims: dict[str, tuple[int, int]]) -> None:
    """Render every output PNG upscaled 4x (NEAREST) on #0A0E1A + checkerboard with labels."""
    bg_names = ["bg_macro_arm.png", "bg_muscle_cutaway.png"]
    sprite_names = [n for n in dims if n not in bg_names]

    pad = 24
    label_h = 34
    cell_w = 380
    cell_h = 380 + label_h
    cols = 4
    rows = (len(sprite_names) + cols - 1) // cols

    # Top section: 14 sprites upscaled 4x (NEAREST)
    sprites_w = cols * cell_w + (cols + 1) * pad
    sprites_h = rows * cell_h + (rows + 1) * pad

    # Bottom section: 2 backgrounds upscaled 4x (NEAREST -> 1080x1920 each)
    bg_w = 270 * 4
    bg_h = 480 * 4
    bg_total_w = 2 * bg_w + 3 * pad
    bg_total_h = bg_h + label_h + 2 * pad

    total_w = max(sprites_w, bg_total_w)
    total_h = 64 + sprites_h + bg_total_h

    sheet = Image.new("RGBA", (total_w, total_h), (0x0A, 0x0E, 0x1A, 255))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("consola.ttf", 20)
        title_font = ImageFont.truetype("consolab.ttf", 28)
    except OSError:
        font = ImageFont.load_default()
        title_font = font

    draw.text(
        (pad, 18),
        "ELITE BALL KNOWLEDGE — PIXEL SPRITES PREVIEW (4x NEAREST)",
        fill=(0xFF, 0xD2, 0x3F, 255),
        font=title_font,
    )

    # Place 14 sprites
    for idx, name in enumerate(sprite_names):
        r = idx // cols
        c = idx % cols
        x0 = pad + c * (cell_w + pad)
        y0 = 64 + pad + r * (cell_h + pad)
        box_h = cell_h - label_h
        draw_checkerboard(sheet, x0, y0, cell_w, box_h, tile=16)
        draw.rectangle([x0, y0, x0 + cell_w - 1, y0 + box_h - 1], outline=(0x38, 0xBD, 0xF8, 255), width=2)

        with Image.open(out_dir / name) as im:
            up = im.convert("RGBA").resize((im.width * 4, im.height * 4), resample=Image.Resampling.NEAREST)
            px = x0 + (cell_w - up.width) // 2
            py = y0 + (box_h - up.height) // 2
            sheet.alpha_composite(up, (px, py))

        w, h = dims[name]
        draw.text((x0 + 6, y0 + box_h + 6), f"{name}  ({w}x{h})", fill=(0xF8, 0xFA, 0xFC, 255), font=font)

    # Place 2 backgrounds upscaled 4x (NEAREST)
    bg_y0 = 64 + sprites_h + pad
    for idx, name in enumerate(bg_names):
        if name not in dims:
            continue
        x0 = pad + idx * (bg_w + pad)
        draw_checkerboard(sheet, x0, bg_y0, bg_w, bg_h, tile=24)
        with Image.open(out_dir / name) as im:
            up = im.convert("RGBA").resize((im.width * 4, im.height * 4), resample=Image.Resampling.NEAREST)
            sheet.alpha_composite(up, (x0, bg_y0))
        draw.rectangle([x0, bg_y0, x0 + bg_w - 1, bg_y0 + bg_h - 1], outline=(0xFF, 0xD2, 0x3F, 255), width=3)
        w, h = dims[name]
        draw.text((x0 + 8, bg_y0 + bg_h + 8), f"{name}  ({w}x{h} -> 4x NEAREST)", fill=(0xF8, 0xFA, 0xFC, 255), font=font)

    sheet.save(preview_path, format="PNG", optimize=True)


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    roles = discover_raw_files(RAW_DIR)
    print("Detected raw inputs:", json.dumps({k: v.name for k, v in roles.items()}, indent=2))

    all_dims: dict[str, tuple[int, int]] = {}

    if "raw_macro_arm" in roles:
        all_dims["bg_macro_arm.png"] = process_background(roles["raw_macro_arm"], OUT_DIR / "bg_macro_arm.png", colors=32)
    if "raw_muscle_cutaway" in roles:
        all_dims["bg_muscle_cutaway.png"] = process_background(roles["raw_muscle_cutaway"], OUT_DIR / "bg_muscle_cutaway.png", colors=32)
    if "raw_ldh_parts" in roles:
        all_dims.update(process_ldh_sheet(roles["raw_ldh_parts"], OUT_DIR))
    if "raw_molecules_sheet" in roles:
        all_dims.update(process_molecules_sheet(roles["raw_molecules_sheet"], OUT_DIR))

    render_contact_sheet(OUT_DIR, PREVIEW_PATH, all_dims)

    manifest_path = OUT_DIR / "_prep_report.json"
    manifest_path.write_text(
        json.dumps(
            {
                "inputs": {k: str(v) for k, v in roles.items()},
                "outputs": {k: list(v) for k, v in all_dims.items()},
                "preview": str(PREVIEW_PATH),
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    print(f"Exported {len(all_dims)} sprites to {OUT_DIR}")
    for k, (w, h) in all_dims.items():
        print(f"  {k:26s} {w}x{h}")
    print(f"Preview contact sheet: {PREVIEW_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
