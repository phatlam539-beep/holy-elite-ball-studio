#!/usr/bin/env python3
"""Strict 1:1 native pixel-crispness post-processor for Ep 02 v3.

Reuses ONLY existing high-res raw Nano Banana PNGs in assets/sprites_raw/ep02_v3/
and real AI organic receptor_lock.png. ZERO new image-generator calls, ZERO procedural sprites.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
RAW_V3 = ROOT / "assets" / "sprites_raw" / "ep02_v3"
CLEAN_V3 = ROOT / "assets" / "sprites_clean" / "ep02_v3"
PUB_V3 = ROOT / "engine" / "public" / "sprites" / "ep02_v3"
FONT_PATH = ROOT / "assets" / "fonts" / "PressStart2P-Regular.ttf"

INK = (9, 12, 20)
GOLD = (255, 215, 0)
CYAN = (0, 240, 255)


def sharpen_and_quantize_rgb(im: Image.Image, target_size: tuple[int, int], colors: int = 16) -> Image.Image:
    """Edge-preserving sharpen + nearest downsample + tight flat dither=NONE quantization."""
    rgb = im.convert("RGB")
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.5)
    rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
    small = rgb.resize(target_size, Image.Resampling.NEAREST)
    q = small.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    # Snap near-black muddy pixels to crisp brand INK (#090C14)
    px = q.load()
    w, h = q.size
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if r < 24 and g < 26 and b < 36:
                px[x, y] = INK
    return q


def crop_aspect_center(im: Image.Image, cx_frac: float, cy_frac: float, zoom: float, out_aspect: float = 180 / 320) -> Image.Image:
    """Crop high-res image around normalized (cx_frac, cy_frac) at given zoom maintaining out_aspect."""
    w, h = im.size
    cw = min(w, int(round(w / zoom)))
    ch = int(round(cw / out_aspect))
    if ch > h:
        ch = h
        cw = int(round(ch * out_aspect))
    cx = int(round(w * cx_frac))
    cy = int(round(h * cy_frac))
    x0 = max(0, min(w - cw, cx - cw // 2))
    y0 = max(0, min(h - ch, cy - ch // 2))
    return im.crop((x0, y0, x0 + cw, y0 + ch))


def warm_match_shot1b(im: Image.Image) -> Image.Image:
    """Subtly warm Shot 1B's cool dark-blue wall slightly toward Shot 1A sunrise ambience."""
    out = im.convert("RGB").copy()
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            # Only nudge dark navy wall tones (leave skin, hair, cyan sparks, coffee untouched)
            if b > r + 15 and r < 65 and g < 75 and b < 115:
                px[x, y] = (min(255, r + 6), min(255, g + 4), max(0, b - 4))
    return out


def chroma_green_to_alpha(im: Image.Image) -> Image.Image:
    rgba = im.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if g > 130 and g > r * 1.35 and g > b * 1.35:
                px[x, y] = (0, 0, 0, 0)
            elif g > 110 and (g - max(r, b)) > 40:
                px[x, y] = (0, 0, 0, 0)
            elif g > max(r, b) and r < 70 and b < 80:
                px[x, y] = (INK[0], INK[1], INK[2], 255)
    return rgba


def quantize_sprite_rgba(im: Image.Image, target_w: int, target_h: int, colors: int = 12) -> Image.Image:
    """Crop tight alpha bbox, resize NEAREST preserving aspect inside target_w x target_h, flat palette dither=NONE."""
    bbox = im.getbbox()
    if not bbox:
        return Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    x0, y0, x1, y1 = bbox
    pad = max(2, min(x0, y0, im.width - x1, im.height - y1, 10))
    cropped = im.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad))
    cw, ch = cropped.size
    scale = min(target_w / cw, target_h / ch)
    nw = max(8, int(round(cw * scale)))
    nh = max(8, int(round(ch * scale)))
    resized = cropped.resize((nw, nh), Image.Resampling.NEAREST)

    rpx = resized.load()
    for y in range(nh):
        for x in range(nw):
            r, g, b, a = rpx[x, y]
            if a < 128 or (g > 115 and g > r + 40 and g > b + 40):
                rpx[x, y] = (0, 0, 0, 0)
            else:
                rpx[x, y] = (r, g, b, 255)

    rgb = Image.new("RGB", (nw, nh), (0, 0, 0))
    rgb.paste(resized, (0, 0), resized)
    q = rgb.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    qpx = q.load()
    out = Image.new("RGBA", (nw, nh), (0, 0, 0, 0))
    opx = out.load()
    for y in range(nh):
        for x in range(nw):
            if rpx[x, y][3] == 255:
                r, g, b = qpx[x, y]
                if r < 28 and g < 32 and b < 45:
                    opx[x, y] = (INK[0], INK[1], INK[2], 255)
                else:
                    opx[x, y] = (r, g, b, 255)
    return out


def process_receptor_from_real_ai() -> tuple[Image.Image, Image.Image, Image.Image]:
    """Post-process real AI-generated organic receptor_lock.png into gold closed, open-jaw, and dam-size sprites."""
    src = ROOT / "assets" / "sprites_raw" / "ep02_16bit" / "receptor_lock.png"
    im = Image.open(src).convert("RGBA")
    cropped = im.crop(im.getbbox())
    small = cropped.resize((72, 48), Image.Resampling.NEAREST)
    w, h = small.size
    px = small.load()

    gold_im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gpx = gold_im.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 128:
                continue
            if b > r + 15 and g > r + 15:
                lum = (r + g + b) / 3.0
                if lum > 155:
                    gpx[x, y] = (255, 243, 161, 255)
                elif lum > 110:
                    gpx[x, y] = (255, 215, 0, 255)
                elif lum > 65:
                    gpx[x, y] = (217, 119, 6, 255)
                else:
                    gpx[x, y] = (120, 53, 15, 255)
            elif r < 38 and g < 48 and b < 60:
                gpx[x, y] = (INK[0], INK[1], INK[2], 255)
            elif r > 120 and r > g + 30:
                lum = (r + g + b) / 3.0
                if lum > 140:
                    gpx[x, y] = (255, 107, 87, 255)
                elif lum > 95:
                    gpx[x, y] = (204, 72, 62, 255)
                else:
                    gpx[x, y] = (110, 24, 38, 255)
            else:
                gpx[x, y] = (INK[0], INK[1], INK[2], 255)

    # Open-arm variant (80x48)
    open_im = Image.new("RGBA", (w + 8, h), (0, 0, 0, 0))
    opx = open_im.load()
    mid = w // 2
    for y in range(h):
        for x in range(w):
            c = gpx[x, y]
            if c[3] == 0:
                continue
            if y < int(h * 0.52):
                dx = -3 if x < mid else 3
                nx = x + dx + 4
                if 0 <= nx < w + 8:
                    opx[nx, y] = c
            else:
                opx[x + 4, y] = c
    for y in range(int(h * 0.14), int(h * 0.46)):
        for x in range(mid + 1, mid + 7):
            if opx[x, y][3] == 0:
                opx[x, y] = (255, 77, 77, 255) if (y % 2 == 0) else (196, 40, 48, 255)

    # Exact 1:1 native dam-crest receptor (28x19) for Shot 5 (ZERO CSS scaling!)
    dam_im = gold_im.resize((28, 19), Image.Resampling.NEAREST)

    gold_im.save(CLEAN_V3 / "v3_receptor_gold.png", format="PNG")
    open_im.save(CLEAN_V3 / "v3_receptor_open.png", format="PNG")
    dam_im.save(CLEAN_V3 / "v3_receptor_dam.png", format="PNG")
    print(f"SPR receptors: gold={gold_im.size}, open={open_im.size}, dam={dam_im.size}")
    return gold_im, open_im, dam_im


def build_cover_hero(macro_bg: Image.Image, receptor: Image.Image, caf_crack: Image.Image, ad_sm: Image.Image, ad_md: Image.Image, ad_lg: Image.Image) -> Image.Image:
    """Compose clean native 180x225 cover hero background (NO baked stripes/text — badges added cleanly in make_ep.py)."""
    base = macro_bg.crop((0, 48, 180, 273)).convert("RGBA")
    base.alpha_composite(receptor, ((180 - receptor.width) // 2, 130))
    base.alpha_composite(caf_crack, ((180 - caf_crack.width) // 2, 90))
    base.alpha_composite(ad_lg, (76, 56))
    base.alpha_composite(ad_md, (42, 74))
    base.alpha_composite(ad_md, (112, 74))
    base.alpha_composite(ad_sm, (56, 52))
    base.alpha_composite(ad_sm, (108, 52))
    base.alpha_composite(ad_sm, (32, 102))
    base.alpha_composite(ad_sm, (132, 102))
    out_rgb = base.convert("RGB")
    out_rgb.save(CLEAN_V3 / "v3_cover_hero.png", format="PNG")
    print(f"COV v3_cover_hero.png: {out_rgb.size} (no horizontal stripes)")
    return out_rgb


def main() -> int:
    CLEAN_V3.mkdir(parents=True, exist_ok=True)
    PUB_V3.mkdir(parents=True, exist_ok=True)

    # 1. Shot 1A (clean 180x320, tight 18 colors dither=NONE)
    s1a_raw = Image.open(RAW_V3 / "v3_desk_shot1_a.png").convert("RGB")
    s1a = sharpen_and_quantize_rgb(s1a_raw, (180, 320), colors=18)
    s1a.save(CLEAN_V3 / "v3_desk_shot1_a.png", format="PNG")
    print(f"BG  v3_desk_shot1_a.png: {s1a_raw.size} -> {s1a.size} (18 colors)")

    # 2. Shot 1B (pre-cropped tight around character & cup directly from HIGH-RES raw — ZERO lamp, ZERO CSS scale!)
    s1b_raw = warm_match_shot1b(Image.open(RAW_V3 / "v3_desk_shot1_b.png"))
    # Crop x: ~25%..100% (1.33x zoom anchored right, slightly lower to keep entire iced cup & hair)
    s1b_crop = crop_aspect_center(s1b_raw, cx_frac=0.635, cy_frac=0.505, zoom=1.34)
    s1b = sharpen_and_quantize_rgb(s1b_crop, (180, 320), colors=18)
    s1b.save(CLEAN_V3 / "v3_desk_shot1_b.png", format="PNG")
    print(f"BG  v3_desk_shot1_b.png: crop {s1b_crop.size} -> {s1b.size} (18 colors, lamp removed at source)")

    # 3. Shot 2: 4 pre-baked stepped native 180x320 zoom frames (ZERO CSS scale!)
    fx_raw = Image.open(RAW_V3 / "v3_forehead_xray.png").convert("RGB")
    zooms = [1.0, 1.18, 1.38, 1.60]
    for idx, z in enumerate(zooms):
        zc = crop_aspect_center(fx_raw, cx_frac=0.50, cy_frac=0.48, zoom=z)
        zq = sharpen_and_quantize_rgb(zc, (180, 320), colors=16)
        name = f"v3_forehead_xray_z{idx}.png"
        zq.save(CLEAN_V3 / name, format="PNG")
        if idx == 0:
            zq.save(CLEAN_V3 / "v3_forehead_xray.png", format="PNG")
        print(f"BG  {name}: zoom={z:.2f} crop {zc.size} -> {zq.size} (16 colors)")

    # 4. Macro & Wide Synapse Cutaways (16 colors dither=NONE)
    macro_raw = Image.open(RAW_V3 / "v3_synapse_macro.png").convert("RGB")
    macro_bg = sharpen_and_quantize_rgb(macro_raw, (180, 320), colors=16)
    macro_bg.save(CLEAN_V3 / "v3_synapse_macro.png", format="PNG")
    print(f"BG  v3_synapse_macro.png: {macro_bg.size} (16 colors)")

    wide_raw = Image.open(RAW_V3 / "v3_synapse_wide.png").convert("RGB")
    wide_bg = sharpen_and_quantize_rgb(wide_raw, (180, 320), colors=16)
    wide_bg.save(CLEAN_V3 / "v3_synapse_wide.png", format="PNG")
    print(f"BG  v3_synapse_wide.png: {wide_bg.size} (16 colors)")

    # 5. Shot 4 Left & Right pre-cropped native 88x320 (ZERO CSS scale!)
    pumped_raw = Image.open(RAW_V3 / "v3_desk_pumped.png").convert("RGB")
    pumped_bg = sharpen_and_quantize_rgb(pumped_raw, (180, 320), colors=18)
    pumped_bg.save(CLEAN_V3 / "v3_desk_pumped.png", format="PNG")
    # Crop centered directly on energetic character (88x320 aspect = 0.275)
    p_left_hi = crop_aspect_center(pumped_raw, cx_frac=0.50, cy_frac=0.50, zoom=1.0, out_aspect=88 / 320)
    p_left = sharpen_and_quantize_rgb(p_left_hi, (88, 320), colors=18)
    p_left.save(CLEAN_V3 / "v3_desk_pumped_left.png", format="PNG")
    print(f"BG  v3_desk_pumped_left.png: {p_left_hi.size} -> {p_left.size} (18 colors)")

    m_right = macro_bg.crop((46, 0, 134, 320))
    m_right.save(CLEAN_V3 / "v3_synapse_macro_right.png", format="PNG")
    print(f"BG  v3_synapse_macro_right.png: {m_right.size}")

    # 6. Shot 8 Dusk Slump (18 colors dither=NONE)
    slump_raw = Image.open(RAW_V3 / "v3_desk_slump_clean.png").convert("RGB")
    slump_bg = sharpen_and_quantize_rgb(slump_raw, (180, 320), colors=18)
    slump_bg.save(CLEAN_V3 / "v3_desk_slump_clean.png", format="PNG")
    print(f"BG  v3_desk_slump_clean.png: {slump_bg.size} (18 colors)")

    # 7. Caffeine sprites — exact 1:1 native sizes for ALL shots (ZERO CSS scaling!)
    caf_raw = Image.open(RAW_V3 / "v3_caffeine_mol.png")
    caf_alpha = chroma_green_to_alpha(caf_raw)
    caf_lg = quantize_sprite_rgba(caf_alpha, 46, 36, colors=10)
    caf_md = quantize_sprite_rgba(caf_alpha, 32, 24, colors=10)
    caf_sm = quantize_sprite_rgba(caf_alpha, 20, 15, colors=10)
    caf_dam = quantize_sprite_rgba(caf_alpha, 18, 13, colors=10)
    caf_lg.save(CLEAN_V3 / "v3_caffeine_mol.png", format="PNG")
    caf_md.save(CLEAN_V3 / "v3_caffeine_mol_md.png", format="PNG")
    caf_sm.save(CLEAN_V3 / "v3_caffeine_mol_sm.png", format="PNG")
    caf_dam.save(CLEAN_V3 / "v3_caffeine_dam.png", format="PNG")
    print(f"SPR caffeine: lg={caf_lg.size}, md={caf_md.size}, sm={caf_sm.size}, dam={caf_dam.size}")

    crack_raw = Image.open(RAW_V3 / "v3_caffeine_crack.png")
    caf_crack = quantize_sprite_rgba(chroma_green_to_alpha(crack_raw), 50, 40, colors=12)
    caf_crack.save(CLEAN_V3 / "v3_caffeine_crack.png", format="PNG")
    print(f"SPR v3_caffeine_crack.png: {caf_crack.size}")

    # 8. Adenosine 3-cluster set (exact 1:1 native sizes)
    ad_raw = Image.open(RAW_V3 / "v3_adenosine_set.png")
    aw, ah = ad_raw.size
    ad_sm = quantize_sprite_rgba(chroma_green_to_alpha(ad_raw.crop((0, 0, int(aw * 0.33), ah))), 16, 16, colors=10)
    ad_md = quantize_sprite_rgba(chroma_green_to_alpha(ad_raw.crop((int(aw * 0.34), 0, int(aw * 0.62), ah))), 22, 22, colors=10)
    ad_lg = quantize_sprite_rgba(chroma_green_to_alpha(ad_raw.crop((int(aw * 0.64), 0, aw, ah))), 28, 28, colors=10)
    ad_sm.save(CLEAN_V3 / "v3_adenosine_sm.png", format="PNG")
    ad_md.save(CLEAN_V3 / "v3_adenosine_md.png", format="PNG")
    ad_lg.save(CLEAN_V3 / "v3_adenosine_lg.png", format="PNG")
    print(f"SPR adenosine: sm={ad_sm.size}, md={ad_md.size}, lg={ad_lg.size}")

    # 9. Receptors (gold, open, dam-crest)
    rec_gold, rec_open, rec_dam = process_receptor_from_real_ai()

    # 10. Clean Cover Hero (180x225, no stripes)
    build_cover_hero(macro_bg, rec_gold, caf_crack, ad_sm, ad_md, ad_lg)

    # 11. Sync all cleaned PNGs -> engine/public/sprites/ep02_v3/
    for old_p in PUB_V3.glob("*.png"):
        old_p.unlink()
    for p in sorted(CLEAN_V3.glob("*.png")):
        shutil.copy2(p, PUB_V3 / p.name)
    print(f"SYNCED {len(list(PUB_V3.glob('*.png')))} crisp PNGs -> engine/public/sprites/ep02_v3/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
