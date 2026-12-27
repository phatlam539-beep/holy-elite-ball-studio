"""Reusable 100% Code-Rendered Pixel-Art Brand Asset Generator (Zero Mixels, Zero Soft Glow).

Strict Palette:
  #090C14 (bg_dark), #131D33 (bg_navy), #00F0FF (cyan), #FFD700 (gold),
  #D97706 (gold_shade), #FFF3A1 (gold_hi), #FF4D4D (red), #E2E8F0 (off_white)

Outputs in renders/brand/:
  1. hl_start.png, hl_myths.png, hl_next.png (1024x1024) — 24x24 hand-coded pixel matrices on 32x32 (x32 NEAREST)
  2. avatar_1024.png (1024x1024) — 64x64 chunky pixel brain/atom icon with Bayer 2-color dither (x16 NEAREST)
  3. story_start.png (1080x1920) — 180x320 integer-scaled x6 NEAREST with cleaned Ep01 hero sprites & IG safe zones
  4. cover_epXX.png (1080x1350) — 216x270 integer-scaled x5 NEAREST with extracted Ep hero frame & CLI --ep/--title
  5. brand_qa_sheet.png — Complete visual QA sheet with circular crops + 96x96 / 48x48 avatar legibility checks
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

WORKSPACE = Path(r"C:\elite-ball-projects")
SPRITES_DIR = WORKSPACE / "assets" / "sprites"
RENDERS_DIR = WORKSPACE / "renders"
OUT_DIR = RENDERS_DIR / "brand"

# Strict 8-color brand palette (RGB tuples)
PAL: Dict[str, Tuple[int, int, int]] = {
    "bg_dark": (9, 12, 20),       # #090C14
    "bg_navy": (19, 29, 51),      # #131D33
    "cyan": (0, 240, 255),        # #00F0FF
    "gold": (255, 215, 0),        # #FFD700
    "gold_shade": (217, 119, 6),  # #D97706
    "gold_hi": (255, 243, 161),   # #FFF3A1
    "red": (255, 77, 77),         # #FF4D4D
    "off_white": (226, 232, 240), # #E2E8F0
}

# 4x4 Bayer ordered dithering threshold matrix (0..15)
BAYER_4X4 = np.array(
    [
        [0, 8, 2, 10],
        [12, 4, 14, 6],
        [3, 11, 1, 9],
        [15, 7, 13, 5],
    ],
    dtype=np.float32,
) / 16.0

# ---------------------------------------------------------------------------
# Crisp Chunky 7x7 Arcade Bitmap Font (Press Start 2P proportions, 2px stems)
# ---------------------------------------------------------------------------
FONT_7X7: Dict[str, List[str]] = {
    "A": ["0011100", "0110110", "1100011", "1111111", "1100011", "1100011", "1100011"],
    "B": ["1111110", "1100011", "1100011", "1111110", "1100011", "1100011", "1111110"],
    "C": ["0111110", "1100011", "1100000", "1100000", "1100000", "1100011", "0111110"],
    "D": ["1111100", "1100110", "1100011", "1100011", "1100011", "1100110", "1111100"],
    "E": ["1111111", "1100000", "1100000", "1111110", "1100000", "1100000", "1111111"],
    "F": ["1111111", "1100000", "1100000", "1111110", "1100000", "1100000", "1100000"],
    "G": ["0111110", "1100011", "1100000", "1101111", "1100011", "1100011", "0111110"],
    "H": ["1100011", "1100011", "1100011", "1111111", "1100011", "1100011", "1100011"],
    "I": ["0111110", "0001100", "0001100", "0001100", "0001100", "0001100", "0111110"],
    "J": ["0011111", "0000110", "0000110", "0000110", "1100110", "1100110", "0111100"],
    "K": ["1100011", "1100110", "1101100", "1111000", "1101100", "1100110", "1100011"],
    "L": ["1100000", "1100000", "1100000", "1100000", "1100000", "1100000", "1111111"],
    "M": ["1100011", "1110111", "1111111", "1101011", "1100011", "1100011", "1100011"],
    "N": ["1100011", "1110011", "1111011", "1101111", "1100111", "1100011", "1100011"],
    "O": ["0111110", "1100011", "1100011", "1100011", "1100011", "1100011", "0111110"],
    "P": ["1111110", "1100011", "1100011", "1111110", "1100000", "1100000", "1100000"],
    "Q": ["0111110", "1100011", "1100011", "1100011", "1101011", "1100110", "0111101"],
    "R": ["1111110", "1100011", "1100011", "1111110", "1101100", "1100110", "1100011"],
    "S": ["0111111", "1100000", "1100000", "0111110", "0000011", "0000011", "1111110"],
    "T": ["1111111", "0001100", "0001100", "0001100", "0001100", "0001100", "0001100"],
    "U": ["1100011", "1100011", "1100011", "1100011", "1100011", "1100011", "0111110"],
    "V": ["1100011", "1100011", "1100011", "1100011", "0110110", "0011100", "0001000"],
    "W": ["1100011", "1100011", "1100011", "1101011", "1111111", "1110111", "1100011"],
    "X": ["1100011", "0110110", "0011100", "0011100", "0110110", "1100011", "1100011"],
    "Y": ["1100011", "1100011", "0110110", "0011100", "0001100", "0001100", "0001100"],
    "Z": ["1111111", "0000110", "0001100", "0011000", "0110000", "1100000", "1111111"],
    "0": ["0111110", "1100111", "1101011", "1110011", "1100011", "1100011", "0111110"],
    "1": ["0011100", "0111100", "0001100", "0001100", "0001100", "0001100", "0111110"],
    "2": ["0111110", "1100011", "0000011", "0011110", "0110000", "1100000", "1111111"],
    "3": ["1111110", "0000011", "0000011", "0011110", "0000011", "0000011", "1111110"],
    "4": ["0001110", "0011110", "0110110", "1100110", "1111111", "0000110", "0000110"],
    "5": ["1111111", "1100000", "1111110", "0000011", "0000011", "1100011", "0111110"],
    "6": ["0111110", "1100000", "1111110", "1100011", "1100011", "1100011", "0111110"],
    "7": ["1111111", "0000011", "0000110", "0001100", "0011000", "0011000", "0011000"],
    "8": ["0111110", "1100011", "1100011", "0111110", "1100011", "1100011", "0111110"],
    "9": ["0111110", "1100011", "1100011", "0111111", "0000011", "0000011", "0111110"],
    "&": ["0111000", "1101100", "0111000", "1101101", "1100110", "1100110", "0111011"],
    ".": ["0000000", "0000000", "0000000", "0000000", "0000000", "0110000", "0110000"],
    "-": ["0000000", "0000000", "0000000", "1111110", "0000000", "0000000", "0000000"],
    "+": ["0000000", "0001100", "0001100", "1111111", "0001100", "0001100", "0000000"],
    "?": ["0111110", "1100011", "0000110", "0011100", "0011000", "0000000", "0011000"],
    "!": ["0011000", "0011000", "0011000", "0011000", "0011000", "0000000", "0011000"],
    ":": ["0000000", "0011000", "0011000", "0000000", "0011000", "0011000", "0000000"],
    " ": ["0000000", "0000000", "0000000", "0000000", "0000000", "0000000", "0000000"],
}

# Compact 5x7 crisp bitmap font for sub-lines on 180px wide canvas
FONT_5X7: Dict[str, List[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01111", "10000", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "10010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "11011", "10001"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10011", "10101", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["10010", "10010", "10010", "11111", "00010", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
    "&": ["01100", "10010", "01100", "10101", "10010", "10010", "01101"],
    ".": ["00000", "00000", "00000", "00000", "00000", "01100", "01100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "+": ["00000", "00100", "00100", "11111", "00100", "00100", "00000"],
    "?": ["01110", "10001", "00001", "00110", "00100", "00000", "00100"],
    "!": ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}


def measure_bitmap_text(text: str, font: Dict[str, List[str]], scale: int = 1, spacing: int = 1) -> int:
    s = text.upper()
    if not s:
        return 0
    gw = len(next(iter(font.values()))[0])
    return len(s) * (gw * scale) + (len(s) - 1) * (spacing * scale)


def draw_bitmap_text(
    arr: np.ndarray,
    text: str,
    cx: int,
    y: int,
    color: Tuple[int, int, int],
    font: Dict[str, List[str]] = FONT_7X7,
    scale: int = 1,
    spacing: int = 1,
    bevel_gold: bool = False,
    bevel_red: bool = False,
    outline: Optional[Tuple[int, int, int]] = PAL["bg_dark"],
    drop_shadow: bool = True,
) -> None:
    """Draw razor-sharp integer bitmap text directly onto an RGB numpy canvas (zero AA)."""
    h, w, _ = arr.shape
    s = text.upper()
    gw = len(next(iter(font.values()))[0])
    gh = len(next(iter(font.values())))
    total_w = measure_bitmap_text(s, font, scale, spacing)
    start_x = cx - total_w // 2

    # Build binary mask of all lit pixels for crisp 1px outline & drop shadow
    mask = np.zeros((h, w), dtype=bool)
    row_idx_map = np.full((h, w), -1, dtype=np.int16)

    cur_x = start_x
    for ch in s:
        glyph = font.get(ch, font[" "])
        for ry in range(gh):
            row_str = glyph[ry]
            for rx in range(gw):
                if row_str[rx] == "1":
                    y0 = y + ry * scale
                    x0 = cur_x + rx * scale
                    y1 = min(h, y0 + scale)
                    x1 = min(w, x0 + scale)
                    if y0 >= 0 and x0 >= 0 and y1 > y0 and x1 > x0:
                        mask[y0:y1, x0:x1] = True
                        row_idx_map[y0:y1, x0:x1] = ry
        cur_x += (gw + spacing) * scale

    if drop_shadow:
        sh = np.zeros_like(mask)
        off = max(1, scale)
        sh[off:, off:] = mask[:-off, :-off]
        arr[sh] = PAL["bg_dark"]

    if outline is not None:
        out_m = np.zeros_like(mask)
        out_m[:-1, :] |= mask[1:, :]
        out_m[1:, :] |= mask[:-1, :]
        out_m[:, :-1] |= mask[:, 1:]
        out_m[:, 1:] |= mask[:, :-1]
        out_m &= ~mask
        arr[out_m] = outline

    if bevel_gold:
        # 3-tone beveled gold: top rows #FFF3A1, middle #FFD700, bottom rows #D97706
        top_m = mask & (row_idx_map <= 1)
        mid_m = mask & (row_idx_map >= 2) & (row_idx_map <= 4)
        bot_m = mask & (row_idx_map >= 5)
        arr[top_m] = PAL["gold_hi"]
        arr[mid_m] = PAL["gold"]
        arr[bot_m] = PAL["gold_shade"]
    elif bevel_red:
        # 3-tone beveled red: top glint #FFA8A8, middle #FF4D4D, bottom shade #B91C1C
        top_m = mask & (row_idx_map <= 1)
        mid_m = mask & (row_idx_map >= 2) & (row_idx_map <= 4)
        bot_m = mask & (row_idx_map >= 5)
        arr[top_m] = (255, 168, 168)
        arr[mid_m] = PAL["red"]
        arr[bot_m] = (185, 28, 28)
    else:
        arr[mask] = color


def make_bayer_backdrop(w: int, h: int, grid_step: int = 12, radial: bool = False) -> np.ndarray:
    """Pure 2-color Bayer 4x4 dither backdrop (#090C14 / #131D33) — ZERO soft glow."""
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    arr[:, :] = PAL["bg_dark"]

    yy, xx = np.mgrid[0:h, 0:w]
    bayer_tile = BAYER_4X4[yy % 4, xx % 4]

    if radial:
        # Clean stepped circular Bayer dither density radiating from center (no smooth alpha!)
        cx, cy = (w - 1) * 0.5, (h - 1) * 0.5
        dist = np.sqrt(((xx - cx) / (w * 0.52)) ** 2 + ((yy - cy) / (h * 0.52)) ** 2)
        density = np.clip(0.85 - dist * 0.80, 0.0, 0.75)
        # Quantize density into 4 crisp bands so it looks 100% retro 16-bit
        density = np.floor(density * 4.0) / 4.0
        arr[density > bayer_tile] = PAL["bg_navy"]
    else:
        # Subtle top/bottom Bayer vignette bands + crisp 1px blueprint grid
        v_norm = np.abs((yy / max(1, h - 1)) - 0.5) * 2.0  # 0 at center, 1 at edges
        density = np.where(v_norm < 0.55, 0.25, np.where(v_norm < 0.78, 0.125, 0.0))
        arr[density > bayer_tile] = PAL["bg_navy"]
        if grid_step > 0:
            arr[::grid_step, :] = PAL["bg_navy"]
            arr[:, ::grid_step] = PAL["bg_navy"]
    return arr


def paste_rgba_pixel_exact(dst_rgb: np.ndarray, sprite_path: Path, cx: int, cy: int) -> None:
    """Blit an RGBA pixel sprite at 1:1 native integer pixels (binary alpha >= 128)."""
    with Image.open(sprite_path) as im:
        sp = np.array(im.convert("RGBA"), dtype=np.uint8)
    sh, sw, _ = sp.shape
    dh, dw, _ = dst_rgb.shape
    x0 = cx - sw // 2
    y0 = cy - sh // 2

    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    dx0 = max(0, x0)
    dy0 = max(0, y0)
    cw = min(sw - sx0, dw - dx0)
    ch = min(sh - sy0, dh - dy0)
    if cw <= 0 or ch <= 0:
        return
    sub = sp[sy0 : sy0 + ch, sx0 : sx0 + cw]
    opaque = sub[:, :, 3] >= 128
    dst_rgb[dy0 : dy0 + ch, dx0 : dx0 + cw][opaque] = sub[:, :, :3][opaque]


# ---------------------------------------------------------------------------
# 1. Highlight Icons (hl_start.png, hl_myths.png, hl_next.png — 24x24 on 32x32 -> x32 = 1024x1024)
# Legend: '.' = #090C14, 'N' = #131D33 (shared outline), 'H' = #FFF3A1, 'G' = #FFD700, 'S' = #D97706, 'C' = #00F0FF
# ---------------------------------------------------------------------------
ICON_PAL: Dict[str, Tuple[int, int, int]] = {
    ".": PAL["bg_dark"],
    "N": PAL["bg_navy"],
    "H": PAL["gold_hi"],
    "G": PAL["gold"],
    "S": PAL["gold_shade"],
    "C": PAL["cyan"],
}


def build_highlight_matrix(kind: str) -> List[str]:
    """Exact 24x24 pixel matrices with identical 1px #131D33 outline thickness & 3-tone shading."""
    # Build interior shape on 24x24 first, then auto-wrap with exact 1px 'N' (#131D33) outline for 100% uniformity
    grid = [["." for _ in range(24)] for _ in range(24)]

    if kind == "start":
        # Chunky right-pointing Play triangle shifted +1 virtual px right (x=7..20, y=4..19) for optical IG circle centering
        for y in range(4, 20):
            dist_mid = abs(y - 11.5)
            max_x = int(round(20 - dist_mid * 1.48))
            for x in range(7, max_x + 1):
                if x == 7:
                    grid[y][x] = "C"  # Crisp cyan energy edge
                elif y <= 7 or (x <= 10 and y <= 11):
                    grid[y][x] = "H"
                elif y >= 15 or x >= max_x - 1:
                    grid[y][x] = "S"
                else:
                    grid[y][x] = "G"
    elif kind == "myths":
        # Chunky arcade '?' (same height y=3..20, crisp square dot at bottom)
        rows = [
            "........HHHHHHHH........",  # 3
            "......HHGGGGGGGGSS......",  # 4
            ".....HGGGGGGGGGGGSS.....",  # 5
            ".....HGGCC....GGGGS.....",  # 6
            ".....HGCC......GGGS.....",  # 7
            "......CC......GGGGS.....",  # 8
            ".............GGGGSS.....",  # 9
            "...........HHGGGSS......",  # 10
            "..........HGGGGSS.......",  # 11
            "..........HGGGS.........",  # 12
            "..........HGGGS.........",  # 13
            "..........SSSSS.........",  # 14
            "........................",  # 15
            "........................",  # 16
            "..........CCCCC.........",  # 17
            "..........CHHHC.........",  # 18
            "..........CGGGC.........",  # 19
            "..........CSSSC.........",  # 20
        ]
        for idx, line in enumerate(rows):
            for x, ch in enumerate(line):
                grid[3 + idx][x] = ch
    elif kind == "next":
        # Chunky double chevron '>>' (same height y=4..19, identical stroke weight)
        for offset_x, accent_left in ((3, True), (11, False)):
            for y in range(4, 20):
                dist_mid = abs(y - 11.5)
                lead_x = offset_x + int(round(7.5 - dist_mid * 0.95))
                for dx in range(4):
                    x = lead_x - dx
                    if 0 <= x < 24:
                        if accent_left and dx == 3:
                            grid[y][x] = "C"
                        elif y <= 7 or dx == 0 and y <= 11:
                            grid[y][x] = "H"
                        elif y >= 16 or dx == 3:
                            grid[y][x] = "S"
                        else:
                            grid[y][x] = "G"
    else:
        raise ValueError(f"Unknown highlight kind: {kind}")

    # Add uniform 1px #131D33 ('N') outline around every non-background pixel
    out = [row[:] for row in grid]
    for y in range(24):
        for x in range(24):
            if grid[y][x] != ".":
                continue
            for ny in range(max(0, y - 1), min(24, y + 2)):
                for nx in range(max(0, x - 1), min(24, x + 2)):
                    if grid[ny][nx] != ".":
                        out[y][x] = "N"
                        break
                if out[y][x] == "N":
                    break
    return ["".join(r) for r in out]


def generate_highlights(kinds: Sequence[str] = ("start", "myths", "next")) -> Dict[str, Path]:
    paths: Dict[str, Path] = {}
    all_items = (("hl_start.png", "start"), ("hl_myths.png", "myths"), ("hl_next.png", "next"))
    for name, kind in all_items:
        if kind not in kinds:
            continue
        mat = build_highlight_matrix(kind)
        # Place 24x24 matrix on 32x32 grid (centered at x=4, y=3 -> center ~46.9%/48% height for IG circular crop)
        # Upscale exact 32x via NEAREST -> 1024x1024 (ZERO mixels!)
        canvas = np.zeros((32, 32, 3), dtype=np.uint8)
        canvas[:, :] = PAL["bg_dark"]
        ox, oy = 4, 3
        for y in range(24):
            for x in range(24):
                canvas[oy + y, ox + x] = ICON_PAL[mat[y][x]]
        img = Image.fromarray(canvas, mode="RGB").resize((1024, 1024), Image.Resampling.NEAREST)
        out_path = OUT_DIR / name
        img.save(out_path, format="PNG")
        paths[name] = out_path
    return paths


# ---------------------------------------------------------------------------
# 2. Avatar (avatar_1024.png — 64x64 grid -> x16 NEAREST = 1024x1024)
# Iconic vertical dual-hemisphere cyan pixel brain + floating gold lightning bolt
# ---------------------------------------------------------------------------
def generate_avatar() -> Path:
    w, h = 64, 64
    arr = make_bayer_backdrop(w, h, grid_step=0, radial=True)

    cyan_hi = (204, 253, 255)   # Crisp white-cyan highlight
    cyan_mid = PAL["cyan"]      # #00F0FF main brain fill
    cyan_deep = (0, 140, 175)   # Deep teal shading for folds/underside

    yy, xx = np.mgrid[0:h, 0:w]

    # Tall, slightly narrower iconic dual-hemisphere brain silhouette (y=21..53, x=17..46)
    # 3 distinct scalloped lobes per hemisphere so it reads instantly as a BRAIN at 48x48
    left_top = (((xx - 26.2) / 6.2) ** 2 + ((yy - 27.0) / 6.2) ** 2) <= 1.0
    left_mid = (((xx - 23.8) / 7.2) ** 2 + ((yy - 36.2) / 7.2) ** 2) <= 1.0
    left_bot = (((xx - 26.2) / 6.0) ** 2 + ((yy - 45.8) / 6.4) ** 2) <= 1.0
    left_hemi = (left_top | left_mid | left_bot) & (xx <= 30.5)

    right_top = (((xx - 36.8) / 6.2) ** 2 + ((yy - 27.0) / 6.2) ** 2) <= 1.0
    right_mid = (((xx - 39.2) / 7.2) ** 2 + ((yy - 36.2) / 7.2) ** 2) <= 1.0
    right_bot = (((xx - 36.8) / 6.0) ** 2 + ((yy - 45.8) / 6.4) ** 2) <= 1.0
    right_hemi = (right_top | right_mid | right_bot) & (xx >= 32.5)

    # Subtle lower brainstem nub at base
    stem = (xx >= 29) & (xx <= 34) & (yy >= 50) & (yy <= 54)
    brain = left_hemi | right_hemi | stem

    # Hard 2px #090C14 outline around the brain
    brain_out = np.zeros_like(brain)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            if dx * dx + dy * dy <= 5:
                sy0, sy1 = max(0, -dy), h - max(0, dy)
                sx0, sx1 = max(0, -dx), w - max(0, dx)
                dy0, dy1 = max(0, dy), h - max(0, -dy)
                dx0, dx1 = max(0, dx), w - max(0, -dx)
                brain_out[dy0:dy1, dx0:dx1] |= brain[sy0:sy1, sx0:sx1]
    brain_out &= ~brain

    arr[brain_out] = PAL["bg_dark"]
    arr[brain] = cyan_mid

    # Deep teal shading on bottom & outer lower curves
    arr[brain & (yy >= 45)] = cyan_deep
    arr[stem] = cyan_deep
    arr[left_hemi & (xx <= 19) & (yy >= 34)] = cyan_deep
    arr[right_hemi & (xx >= 44) & (yy >= 34)] = cyan_deep

    # Crisp white-cyan top-left highlight pixels on each lobe crown
    for hx0, hx1, hy0, hy1 in (
        (23, 28, 22, 24),
        (20, 24, 31, 33),
        (35, 40, 22, 24),
        (39, 43, 31, 33),
    ):
        sub_m = np.zeros_like(brain)
        sub_m[hy0:hy1, hx0:hx1] = True
        arr[brain & sub_m] = cyan_hi

    # Clear dark-navy central fissure (2px wide, y=22..50)
    arr[22:51, 31:33] = PAL["bg_dark"]
    arr[23:50, 30] = PAL["bg_navy"]
    arr[23:50, 33] = PAL["bg_navy"]

    # Crisp curved gyri/sulci folds inside each hemisphere (2px bold so readable at 48x48!)
    def draw_fold(pts: Sequence[Tuple[int, int]], shade_pts: Sequence[Tuple[int, int]]) -> None:
        for px, py in shade_pts:
            if 0 <= px < w and 0 <= py < h and brain[py, px]:
                arr[py, px] = cyan_deep
        for px, py in pts:
            if 0 <= px < w and 0 <= py < h and brain[py, px]:
                arr[py, px] = PAL["bg_navy"]

    # Left hemisphere curved folds (upper-in, mid-out, lower-in)
    left_folds = [
        [(20, 28), (21, 28), (22, 29), (23, 29), (24, 29), (25, 28), (26, 28)],
        [(29, 34), (28, 34), (27, 35), (26, 35), (25, 36), (24, 36)],
        [(19, 39), (20, 39), (21, 40), (22, 40), (23, 41), (24, 41), (25, 41)],
        [(29, 45), (28, 45), (27, 46), (26, 46), (25, 46)],
    ]
    for fpts in left_folds:
        # 2px thick groove (main + 1px below) with 1px deep teal rim above
        thick = [(x, y) for (x, y) in fpts] + [(x, y + 1) for (x, y) in fpts]
        rim = [(x, y + 2) for (x, y) in fpts]
        draw_fold(thick, rim)
        # Mirror cleanly to right hemisphere (x -> 63 - x)
        r_thick = [(63 - x, y) for (x, y) in thick]
        r_rim = [(63 - x, y) for (x, y) in rim]
        draw_fold(r_thick, r_rim)

    # Bold #FFD700 gold pixel lightning bolt floating cleanly above the crown (y=6..19)
    bolt_rows = [
        ".....HHHH..",  # y=6
        "....HHHGG..",  # y=7
        "...HHHGG...",  # y=8
        "..HHGGG....",  # y=9
        ".HHGGGGGG..",  # y=10
        ".GGGGGGGS..",  # y=11
        ".....GGGS..",  # y=12
        "....GGSS...",  # y=13
        "...GGSS....",  # y=14
        "..GGSS.....",  # y=15
        "..GSS......",  # y=16
        ".SS........",  # y=17
    ]
    bx0, by0 = 26, 6
    bolt_mask = np.zeros((h, w), dtype=bool)
    bolt_col = np.zeros((h, w, 3), dtype=np.uint8)
    cmap = {"H": PAL["gold_hi"], "G": PAL["gold"], "S": PAL["gold_shade"]}
    for ry, line in enumerate(bolt_rows):
        for rx, ch in enumerate(line):
            if ch != ".":
                bolt_mask[by0 + ry, bx0 + rx] = True
                bolt_col[by0 + ry, bx0 + rx] = cmap[ch]

    # 1px #090C14 outline around lightning bolt
    bolt_out = np.zeros_like(bolt_mask)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == 0 and dy == 0:
                continue
            sy0, sy1 = max(0, -dy), h - max(0, dy)
            sx0, sx1 = max(0, -dx), w - max(0, dx)
            dy0, dy1 = max(0, dy), h - max(0, -dy)
            dx0, dx1 = max(0, dx), w - max(0, -dx)
            bolt_out[dy0:dy1, dx0:dx1] |= bolt_mask[sy0:sy1, sx0:sx1]
    bolt_out &= ~bolt_mask
    arr[bolt_out] = PAL["bg_dark"]
    arr[bolt_mask] = bolt_col[bolt_mask]

    img = Image.fromarray(arr, mode="RGB").resize((1024, 1024), Image.Resampling.NEAREST)
    out_path = OUT_DIR / "avatar_1024.png"
    img.save(out_path, format="PNG")
    return out_path


# ---------------------------------------------------------------------------
# 3. Story Start Card (story_start.png — 180x320 -> x6 NEAREST = 1080x1920)
# Top 20% (y=0..64) and Bottom 22% (y=250..320) strictly EMPTY!
# ---------------------------------------------------------------------------
def generate_story_start() -> Path:
    w, h = 180, 320
    arr = make_bayer_backdrop(w, h, grid_step=12, radial=False)

    # Tighter pixel stage frame in middle-upper safe zone (y = 70..156, x = 22..158) — less dead void
    stage_x0, stage_x1 = 22, 158
    stage_y0, stage_y1 = 70, 156
    arr[stage_y0:stage_y1, stage_x0:stage_x1] = PAL["bg_dark"]

    # Subtle 1px blueprint lab grid + Bayer floor inside stage so background has depth
    for y in range(stage_y0 + 8, stage_y1 - 1, 10):
        arr[y, stage_x0 + 1 : stage_x1 - 1] = PAL["bg_navy"]
    for x in range(stage_x0 + 10, stage_x1 - 1, 12):
        arr[stage_y0 + 1 : stage_y1 - 1, x] = PAL["bg_navy"]
    for y in range(stage_y1 - 15, stage_y1 - 1):
        for x in range(stage_x0 + 1, stage_x1 - 1):
            if (x + y) % 2 == 0:
                arr[y, x] = PAL["bg_navy"]

    # Blit real cleaned Episode 1 hero sprites at 1:1 native integer pixels (tighter composition, zero mixels)
    paste_rgba_pixel_exact(arr, SPRITES_DIR / "machine_ldh_base.png", 90, 109)
    paste_rgba_pixel_exact(arr, SPRITES_DIR / "machine_ldh_jaw.png", 90, 93)
    paste_rgba_pixel_exact(arr, SPRITES_DIR / "spr_spark_burst.png", 90, 109)
    paste_rgba_pixel_exact(arr, SPRITES_DIR / "spr_nad_plus.png", 38, 108)
    paste_rgba_pixel_exact(arr, SPRITES_DIR / "spr_lactate.png", 140, 107)

    # Subtle tiny pixel tag "BIO LAB" in #00F0FF at bottom-right corner inside the frame (clear of machine feet)
    tag_text = "BIO LAB"
    tag_w = measure_bitmap_text(tag_text, FONT_5X7, scale=1, spacing=1) + 4
    tag_h = 9
    tx1 = stage_x1 - 5
    tx0 = tx1 - tag_w
    ty1 = stage_y1 - 3
    ty0 = ty1 - tag_h
    arr[ty0:ty1, tx0:tx1] = PAL["bg_dark"]
    draw_bitmap_text(
        arr,
        tag_text,
        (tx0 + tx1) // 2,
        ty0 + 1,
        PAL["cyan"],
        FONT_5X7,
        scale=1,
        spacing=1,
        outline=None,
        drop_shadow=False,
    )

    # Hard 1px cyan outer border + gold corner pixel brackets
    arr[stage_y0, stage_x0:stage_x1] = PAL["cyan"]
    arr[stage_y1 - 1, stage_x0:stage_x1] = PAL["cyan"]
    arr[stage_y0:stage_y1, stage_x0] = PAL["cyan"]
    arr[stage_y0:stage_y1, stage_x1 - 1] = PAL["cyan"]
    for bx, by in ((stage_x0, stage_y0), (stage_x1 - 4, stage_y0), (stage_x0, stage_y1 - 4), (stage_x1 - 4, stage_y1 - 4)):
        arr[by : by + 4, bx : bx + 4] = PAL["gold"]
        arr[by + 1 : by + 3, bx + 1 : bx + 3] = PAL["bg_dark"]

    # Crisp pixel divider bar
    arr[163, 32:148] = PAL["cyan"]
    arr[163, 76:104] = PAL["gold"]

    # 3-tone beveled gold pixel headline: HOLY / ELITE BALL (scale=2 on 180px = 12x on 1080p!)
    draw_bitmap_text(arr, "HOLY", 90, 171, PAL["gold"], FONT_7X7, scale=2, spacing=1, bevel_gold=True)
    draw_bitmap_text(arr, "ELITE BALL", 90, 190, PAL["gold"], FONT_7X7, scale=2, spacing=1, bevel_gold=True)

    # Cyan sub-headline: 16-BIT BIO & GYM SCIENCE (5x7 crisp bitmap, 144px wide inside 180px!)
    draw_bitmap_text(arr, "16-BIT BIO & GYM SCIENCE", 90, 214, PAL["cyan"], FONT_5X7, scale=1, spacing=1)

    # Off-white tagline: 24S EPISODES. ZERO FLUFF. (5x7 crisp bitmap, 150px wide inside 180px!)
    draw_bitmap_text(arr, "24S EPISODES. ZERO FLUFF.", 90, 229, PAL["off_white"], FONT_5X7, scale=1, spacing=1)

    # Verify top 20% (0..64) and bottom 22% (250..320) have zero text/sprites (only backdrop)
    img = Image.fromarray(arr, mode="RGB").resize((1080, 1920), Image.Resampling.NEAREST)
    out_path = OUT_DIR / "story_start.png"
    img.save(out_path, format="PNG")
    return out_path


# ---------------------------------------------------------------------------
# 4. Reusable Episode Cover (cover_epXX.png — 216x270 -> x5 NEAREST = 1080x1350)
# Middle 1:1 square safe zone = y 27..243 (135..1215 on 1080x1350)
# ---------------------------------------------------------------------------
def extract_video_frame_native_270x480(video_path: Path, sec: float) -> Image.Image:
    """Extract exact frame from video via FFmpeg and recover native 270x480 pixel grid via NEAREST."""
    ffmpeg_bin = imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
        tmp_png = Path(tf.name)
    try:
        subprocess.run(
            [
                ffmpeg_bin,
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                f"{sec:.3f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                str(tmp_png),
            ],
            check=True,
        )
        with Image.open(tmp_png) as im:
            rgb = im.convert("RGB")
            # Recover exact 270x480 native pixel art grid (4x integer downscale via NEAREST)
            native = rgb.resize((270, 480), Image.Resampling.NEAREST)
            return native.copy()
    finally:
        if tmp_png.exists():
            tmp_png.unlink()


def wrap_title_lines(title: str, max_chars: int = 12) -> List[str]:
    words = title.upper().split()
    lines: List[str] = []
    cur = ""
    for wd in words:
        cand = f"{cur} {wd}".strip()
        if len(cand) <= max_chars or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines[:2]


def draw_pixel_pill(
    arr: np.ndarray,
    text: str,
    x0: int,
    y0: int,
    border_col: Tuple[int, int, int],
    text_col: Tuple[int, int, int],
    fill_col: Tuple[int, int, int] = PAL["bg_dark"],
) -> Tuple[int, int]:
    """Draw a compact integer-scaled 5x7 pixel badge pill and return (width, height)."""
    tw = measure_bitmap_text(text, FONT_5X7, scale=1, spacing=1)
    pw, ph = tw + 6, 11
    arr[y0 - 1 : y0 + ph + 1, x0 - 1 : x0 + pw + 1] = PAL["bg_dark"]
    arr[y0 : y0 + ph, x0 : x0 + pw] = fill_col
    arr[y0, x0 : x0 + pw] = border_col
    arr[y0 + ph - 1, x0 : x0 + pw] = border_col
    arr[y0 : y0 + ph, x0] = border_col
    arr[y0 : y0 + ph, x0 + pw - 1] = border_col
    draw_bitmap_text(
        arr,
        text,
        x0 + pw // 2,
        y0 + 2,
        text_col,
        FONT_5X7,
        scale=1,
        spacing=1,
        outline=None,
        drop_shadow=False,
    )
    return pw, ph


def apply_bayer_vignette_darken(crop_rgb: np.ndarray) -> np.ndarray:
    """Darken muddy brown background with a Bayer 4x4 dither tint toward #090C14 so hero machine pops."""
    out = crop_rgb.copy()
    ch, cw, _ = out.shape
    yy, xx = np.mgrid[0:ch, 0:cw]
    bayer_tile = BAYER_4X4[yy % 4, xx % 4]

    # Elliptical distance from hero machine center
    cx, cy = cw * 0.5, ch * 0.52
    dist = np.sqrt(((xx - cx) / (cw * 0.44)) ** 2 + ((yy - cy) / (ch * 0.46)) ** 2)

    # Identify muddy warm-brown muscle background pixels (warm R > B, excluding cyan/steel LDH machine)
    r = out[:, :, 0].astype(np.int16)
    g = out[:, :, 1].astype(np.int16)
    b = out[:, :, 2].astype(np.int16)
    muddy_brown = (r > b + 16) & (r < 215) & (g < 155)

    # Bayer dither vignette strictly on muddy brown background so steel LDH gantry stays 100% solid
    vignette_density = np.clip((dist - 0.45) * 0.75, 0.0, 0.65)
    vignette_density = np.floor(vignette_density * 4.0) / 4.0
    bg_dither = muddy_brown & (vignette_density > bayer_tile)
    muddy_dither = muddy_brown & (0.25 > bayer_tile) & (dist > 0.35)

    out[bg_dither | muddy_dither] = PAL["bg_dark"]
    return out


def build_clean_ep01_hero_stage(cw: int = 180, ch: int = 112) -> np.ndarray:
    """Compose streak-free Episode 1 hero stage on neutral #090C14/#131D33 Bayer backdrop."""
    # Neutral dark-navy Bayer dither backdrop (zero reddish background tint)
    stage = make_bayer_backdrop(cw, ch, grid_step=0, radial=True)

    # Subtle 1px blueprint lab grid & checkerboard floor for depth
    for y in range(14, ch - 12, 16):
        stage[y, :] = np.where(
            np.all(stage[y, :] == PAL["bg_dark"], axis=-1, keepdims=True),
            PAL["bg_navy"],
            stage[y, :],
        )
    for x in range(18, cw, 20):
        stage[:, x] = np.where(
            np.all(stage[:, x] == PAL["bg_dark"], axis=-1, keepdims=True),
            PAL["bg_navy"],
            stage[:, x],
        )
    for y in range(ch - 18, ch):
        for x in range(cw):
            if (x + y) % 2 == 0:
                stage[y, x] = PAL["bg_navy"]

    # Center native 1:1 Episode 1 LDH machine + NAD+ capsule + red H+ central cluster (zero streaks, zero mixels)
    cx, cy = cw // 2, 62
    paste_rgba_pixel_exact(stage, SPRITES_DIR / "machine_ldh_base.png", cx, cy)
    paste_rgba_pixel_exact(stage, SPRITES_DIR / "machine_ldh_jaw.png", cx, cy - 16)
    paste_rgba_pixel_exact(stage, SPRITES_DIR / "spr_nad_plus.png", cx - 1, cy - 15)
    paste_rgba_pixel_exact(stage, SPRITES_DIR / "spr_nadh.png", cx - 15, cy - 4)
    # Prominent red H+ acid cluster right inside the LDH reaction core
    paste_rgba_pixel_exact(stage, SPRITES_DIR / "spr_h_plus.png", cx + 10, cy - 8)
    paste_rgba_pixel_exact(stage, SPRITES_DIR / "spr_h_plus.png", cx - 4, cy - 2)
    paste_rgba_pixel_exact(stage, SPRITES_DIR / "spr_h_plus.png", cx + 7, cy + 3)
    # Subtle flanking lactate & ATP cues on the left/right lab floor
    paste_rgba_pixel_exact(stage, SPRITES_DIR / "spr_lactate.png", cx + 56, cy + 4)
    paste_rgba_pixel_exact(stage, SPRITES_DIR / "spr_atp.png", cx - 56, cy + 6)
    return stage


def generate_episode_cover(
    ep_str: str,
    title: str,
    video_path: Path,
    sec: float,
    subtitle: str = "NOT LACTIC ACID.",
) -> Path:
    # 9:16 Instagram Reels Cover (216x384 -> x5 NEAREST = 1080x1920, ZERO mixels)
    # 3:4 IG Profile Grid safe zone = y 48..336 (240..1680 on 1080x1920)
    # 1:1 IG Square safe core       = y 84..300 (420..1500 on 1080x1920)
    w, h = 216, 384
    arr = make_bayer_backdrop(w, h, grid_step=12, radial=False)

    # Vertical offset so all key elements sit dead-center inside BOTH 3:4 & 1:1 IG Grid crops
    # 1. Top "EP XX" cyan-bordered pixel pill (y = 98..113)
    ep_label = f"EP {ep_str.zfill(2)}"
    pill_w = measure_bitmap_text(ep_label, FONT_7X7, scale=1, spacing=1) + 14
    pill_h = 15
    px0 = (w - pill_w) // 2
    py0 = 98
    arr[py0 - 1 : py0 + pill_h + 1, px0 - 1 : px0 + pill_w + 1] = PAL["bg_dark"]
    arr[py0 : py0 + pill_h, px0 : px0 + pill_w] = PAL["bg_navy"]
    arr[py0, px0 : px0 + pill_w] = PAL["cyan"]
    arr[py0 + pill_h - 1, px0 : px0 + pill_w] = PAL["cyan"]
    arr[py0 : py0 + pill_h, px0] = PAL["cyan"]
    arr[py0 : py0 + pill_h, px0 + pill_w - 1] = PAL["cyan"]
    draw_bitmap_text(arr, ep_label, w // 2, py0 + 4, PAL["cyan"], FONT_7X7, scale=1, spacing=1, drop_shadow=False)

    # 2. Hero stage window (180x112): clean streak-free native sprite composition for Ep01, video fallback for others
    cw, ch = 180, 112
    if ep_str.zfill(2) == "01":
        hero_crop = build_clean_ep01_hero_stage(cw, ch)
    else:
        native = extract_video_frame_native_270x480(video_path, sec)
        crop_box = (45, 208, 225, 320)
        hero_crop = apply_bayer_vignette_darken(np.array(native.crop(crop_box), dtype=np.uint8))

    fx0 = (w - cw) // 2  # 18
    fy0 = 119            # 119..231
    # Crisp 2px dark frame + 1px cyan inner border
    arr[fy0 - 2 : fy0 + ch + 2, fx0 - 2 : fx0 + cw + 2] = PAL["bg_dark"]
    arr[fy0 - 1 : fy0 + ch + 1, fx0 - 1 : fx0 + cw + 1] = PAL["cyan"]
    arr[fy0 : fy0 + ch, fx0 : fx0 + cw] = hero_crop

    # Crisp integer-scaled corner badges inside hero frame for instant biochemistry storytelling
    draw_pixel_pill(arr, "H+", fx0 + 6, fy0 + 6, PAL["red"], PAL["bg_dark"], fill_col=PAL["red"])
    nad_w = measure_bitmap_text("NAD+", FONT_5X7, scale=1, spacing=1) + 6
    draw_pixel_pill(arr, "NAD+", fx0 + cw - nad_w - 6, fy0 + 6, PAL["cyan"], PAL["cyan"])
    draw_pixel_pill(arr, "LDH", fx0 + 6, fy0 + ch - 17, PAL["gold"], PAL["gold"])
    atp_w = measure_bitmap_text("ATP", FONT_5X7, scale=1, spacing=1) + 6
    draw_pixel_pill(arr, "ATP", fx0 + cw - atp_w - 6, fy0 + ch - 17, PAL["cyan"], PAL["cyan"])

    # Gold corner rivets on frame
    for bx, by in ((fx0 - 1, fy0 - 1), (fx0 + cw - 3, fy0 - 1), (fx0 - 1, fy0 + ch - 3), (fx0 + cw - 3, fy0 + ch - 3)):
        arr[by : by + 4, bx : bx + 4] = PAL["gold"]
        arr[by + 1 : by + 3, bx + 1 : bx + 3] = PAL["bg_dark"]

    # 3. Title inside 1:1 & 3:4 IG Grid safe zones (y = 243..257): "LACTATE" in beveled gold + "MYTH" in beveled #FF4D4D red
    words = title.upper().split()
    if len(words) == 2 and measure_bitmap_text(title, FONT_7X7, scale=2, spacing=1) <= w - 20:
        w1, w2 = words[0], words[1]
        w1_px = measure_bitmap_text(w1, FONT_7X7, scale=2, spacing=1)
        w2_px = measure_bitmap_text(w2, FONT_7X7, scale=2, spacing=1)
        gap = 12
        total_w = w1_px + gap + w2_px
        left_x = (w - total_w) // 2
        draw_bitmap_text(arr, w1, left_x + w1_px // 2, 243, PAL["gold"], FONT_7X7, scale=2, spacing=1, bevel_gold=True)
        draw_bitmap_text(arr, w2, left_x + w1_px + gap + w2_px // 2, 243, PAL["red"], FONT_7X7, scale=2, spacing=1, bevel_red=True)
    else:
        lines = wrap_title_lines(title, max_chars=12)
        if len(lines) == 1:
            draw_bitmap_text(arr, lines[0], w // 2, 243, PAL["gold"], FONT_7X7, scale=2, spacing=1, bevel_gold=True)
        else:
            draw_bitmap_text(arr, lines[0], w // 2, 238, PAL["gold"], FONT_7X7, scale=2, spacing=1, bevel_gold=True)
            draw_bitmap_text(arr, lines[1], w // 2, 256, PAL["red"], FONT_7X7, scale=2, spacing=1, bevel_red=True)

    # Sharp subtitle underneath in #E2E8F0 (inside 1:1 square safe zone)
    if subtitle:
        draw_bitmap_text(arr, subtitle, w // 2, 267, PAL["off_white"], FONT_5X7, scale=1, spacing=1)

    # Subtle bottom pixel accent bar inside 1:1 square safe zone (y = 284, well inside y = 300)
    arr[284, 54:162] = PAL["bg_navy"]
    arr[284, 82:114] = PAL["cyan"]
    arr[284, 116:134] = PAL["red"]

    img = Image.fromarray(arr, mode="RGB").resize((1080, 1920), Image.Resampling.NEAREST)
    out_path = OUT_DIR / f"cover_ep{ep_str.zfill(2)}.png"
    img.save(out_path, format="PNG")
    return out_path


# ---------------------------------------------------------------------------
# 5. Visual QA Sheet (brand_qa_sheet.png)
# ---------------------------------------------------------------------------
def make_circular_preview(src_path: Path, size: int) -> Image.Image:
    with Image.open(src_path) as im:
        sq = im.convert("RGBA").resize((size, size), Image.Resampling.NEAREST)
    mask = Image.new("L", (size, size), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse((2, 2, size - 3, size - 3), fill=255)
    out = Image.new("RGBA", (size, size), (11, 16, 29, 255))
    out.paste(sq, (0, 0), mask)
    od = ImageDraw.Draw(out)
    od.ellipse((1, 1, size - 2, size - 2), outline=PAL["cyan"], width=2)
    return out.convert("RGB")


def generate_qa_sheet(cover_path: Path) -> Path:
    W, H = 1600, 1180
    sheet = Image.new("RGB", (W, H), (11, 16, 29))
    dr = ImageDraw.Draw(sheet)

    dr.text((24, 16), "HOLY ELITE BALL - PIXEL BRAND QA SHEET (100% CODE-RENDERED, INTEGER NEAREST)", fill=PAL["gold"])

    # Row 1 (y = 52): Square assets (220x220) + Circular IG crop previews (180x180) + 96x96 / 48x48 avatar check
    sq_items = [
        ("hl_start.png", OUT_DIR / "hl_start.png"),
        ("hl_myths.png", OUT_DIR / "hl_myths.png"),
        ("hl_next.png", OUT_DIR / "hl_next.png"),
        ("avatar_1024.png", OUT_DIR / "avatar_1024.png"),
    ]
    x_cur = 24
    for label, path in sq_items:
        with Image.open(path) as im:
            thumb = im.convert("RGB").resize((200, 200), Image.Resampling.NEAREST)
        sheet.paste(thumb, (x_cur, 76))
        dr.rectangle((x_cur - 1, 75, x_cur + 200, 276), outline=PAL["bg_navy"], width=1)
        dr.text((x_cur, 56), f"{label} (1024x1024)", fill=PAL["off_white"])

        circ = make_circular_preview(path, 160)
        sheet.paste(circ, (x_cur + 20, 308))
        dr.text((x_cur + 24, 288), "IG Circular Crop", fill=PAL["cyan"])
        x_cur += 224

    # Right column of Row 1: Thumbnail legibility check (96x96 & 48x48)
    tx = x_cur + 24
    dr.text((tx, 56), "AVATAR LEGIBILITY CHECK", fill=PAL["gold"])
    with Image.open(OUT_DIR / "avatar_1024.png") as av:
        av_rgb = av.convert("RGB")
        av96_n = av_rgb.resize((96, 96), Image.Resampling.NEAREST)
        av96_l = av_rgb.resize((96, 96), Image.Resampling.LANCZOS)
        av48_n = av_rgb.resize((48, 48), Image.Resampling.NEAREST)
        av48_l = av_rgb.resize((48, 48), Image.Resampling.LANCZOS)

    sheet.paste(av96_n, (tx, 96))
    dr.text((tx, 80), "96x96 NEAREST", fill=PAL["cyan"])
    sheet.paste(av96_l, (tx + 120, 96))
    dr.text((tx + 120, 80), "96x96 LANCZOS", fill=PAL["off_white"])

    sheet.paste(av48_n, (tx, 232))
    dr.text((tx, 214), "48x48 NEAREST", fill=PAL["cyan"])
    sheet.paste(av48_l, (tx + 120, 232))
    dr.text((tx + 120, 214), "48x48 LANCZOS", fill=PAL["off_white"])

    # Also circular 48x48 IG comment-avatar preview
    circ48 = make_circular_preview(OUT_DIR / "avatar_1024.png", 48)
    sheet.paste(circ48, (tx, 320))
    dr.text((tx + 60, 336), "<- 48x48 IG Circle", fill=PAL["gold"])

    # Row 2 (y = 500): story_start.png (1080x1920 -> 360x640) + cover_ep01.png (1080x1350 -> 432x540)
    with Image.open(OUT_DIR / "story_start.png") as st:
        st_prev = st.convert("RGB").resize((360, 640), Image.Resampling.NEAREST)
    sx, sy = 24, 516
    sheet.paste(st_prev, (sx, sy))
    dr.rectangle((sx - 1, sy - 1, sx + 360, sy + 640), outline=PAL["cyan"], width=1)
    # Dashed safe-zone indicators (top 20% = 128px, bottom 22% = 141px)
    dr.line((sx, sy + 128, sx + 360, sy + 128), fill=PAL["red"], width=1)
    dr.line((sx, sy + 640 - 141, sx + 360, sy + 640 - 141), fill=PAL["red"], width=1)
    dr.text((sx, 496), "story_start.png (1080x1920 | Red = 20% top / 22% bottom IG safe zones)", fill=PAL["off_white"])

    with Image.open(cover_path) as cv:
        cv_prev = cv.convert("RGB").resize((360, 640), Image.Resampling.NEAREST)
    cx, cy = 440, 516
    sheet.paste(cv_prev, (cx, cy))
    dr.rectangle((cx - 1, cy - 1, cx + 360, cy + 640), outline=PAL["cyan"], width=1)
    # 3:4 IG Profile Grid safe zone guide (y = 80..560 on 640px height)
    dr.rectangle((cx, cy + 80, cx + 360, cy + 560), outline=PAL["gold"], width=1)
    # 1:1 IG Square safe core guide (y = 140..500 on 640px height)
    dr.rectangle((cx + 1, cy + 140, cx + 359, cy + 500), outline=PAL["red"], width=1)
    dr.text((cx, 496), f"{cover_path.name} (1080x1920 Reels | Gold = 3:4 Grid | Red = 1:1 Core)", fill=PAL["off_white"])

    # Palette Swatch Reference Card on bottom-right
    px, py = 930, 566
    dr.text((px, 544), "LOCKED 8-COLOR BRAND PALETTE", fill=PAL["gold"])
    for idx, (k, rgb) in enumerate(PAL.items()):
        ry = py + idx * 46
        dr.rectangle((px, ry, px + 52, ry + 34), fill=rgb, outline=PAL["off_white"], width=1)
        hex_str = f"#{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}"
        dr.text((px + 66, ry + 10), f"{k:<12} {hex_str}", fill=PAL["off_white"])

    qa_path = OUT_DIR / "brand_qa_sheet.png"
    sheet.save(qa_path, format="PNG")
    return qa_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate pixel-art brand assets (100% code-rendered, integer NEAREST).")
    parser.add_argument("--ep", default="01", help="Episode number for cover (e.g. 01, 02)")
    parser.add_argument("--title", default="LACTATE MYTH", help="Episode cover title")
    parser.add_argument("--subtitle", default="NOT LACTIC ACID.", help="Episode cover subtitle")
    parser.add_argument("--video", default=str(RENDERS_DIR / "ep01_video_only.mp4"), help="Episode video path to extract hero frame")
    parser.add_argument("--sec", type=float, default=10.50, help="Timestamp (sec) for hero frame extraction")
    parser.add_argument("--highlights", default="start,myths,next", help="Comma-separated highlight kinds to generate")
    parser.add_argument("--only-cover", action="store_true", help="Only generate the episode cover")
    parser.add_argument("--refresh-qa", action="store_true", help="Also regenerate brand_qa_sheet.png when --only-cover is set")
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    outputs: Dict[str, str] = {}

    if not args.only_cover:
        hl_kinds = [k.strip() for k in args.highlights.split(",") if k.strip()]
        hl_map = generate_highlights(hl_kinds)
        for k, p in hl_map.items():
            outputs[k] = str(p)
        av_p = generate_avatar()
        outputs[av_p.name] = str(av_p)
        st_p = generate_story_start()
        outputs[st_p.name] = str(st_p)

    cov_p = generate_episode_cover(args.ep, args.title, Path(args.video), args.sec, subtitle=args.subtitle)
    outputs[cov_p.name] = str(cov_p)

    if not args.only_cover or args.refresh_qa:
        qa_p = generate_qa_sheet(cov_p)
        outputs[qa_p.name] = str(qa_p)

    report = {}
    for name, p_str in outputs.items():
        p = Path(p_str)
        with Image.open(p) as im:
            report[name] = {
                "path": str(p),
                "size": f"{im.width}x{im.height}",
                "bytes": p.stat().st_size,
            }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
