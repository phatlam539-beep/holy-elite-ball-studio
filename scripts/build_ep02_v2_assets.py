#!/usr/bin/env python3
"""Build vibrant native 16-bit SNES/GBA assets for Ep 02 v2 (21s vibrant 8-shot).

Upgrades over v1:
- NO `C` shield icon (reserved for Ep 04 Creatine). Uses glowing cyan hexagonal
  caffeine wedge/plug (`caffeine_plug.png` + `caffeine_plug_fade.png`).
- Vibrant flat-shaded warm coral/terracotta/crimson brain X-Ray walls (`bg_synapse.png`)
  with a clean 108px central #131D33 corridor (x: 36..144).
- Bright #FFD700 / #FFF3A1 morning light shafts on #131D33 room (`bg_desk_morning.png`).
- Vibrant gold A1/A2A adenosine receptor (`receptor_gold.png`, 108x52 wall-to-wall).
- High-contrast purple/amber adenosine orbs (`adenosine_blob.png`, 24x24).
- Iced coffee cup (`coffee_cup.png`, 28x36) for Shot 1 desk slam.
- Crisp split cover hero (`cover_hero_v2.png`) for 4:5 cover.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
SRC_CLEAN = ROOT / "assets" / "sprites_clean" / "ep02_16bit"
OUT_CLEAN = ROOT / "assets" / "sprites_clean" / "ep02_v2"
OUT_PUB = ROOT / "engine" / "public" / "sprites" / "ep02_v2"

INK = (9, 12, 20, 255)          # #090C14
PANEL = (19, 29, 51)            # #131D33
CYAN = (0, 240, 255, 255)       # #00F0FF
CYAN_MID = (0, 178, 212, 255)
CYAN_DK = (0, 118, 152, 255)
GOLD = (255, 215, 0, 255)       # #FFD700
AMBER = (217, 119, 6, 255)      # #D97706
AMBER_DK = (146, 64, 14, 255)
CREAM = (255, 243, 161, 255)    # #FFF3A1
RED = (255, 77, 77, 255)        # #FF4D4D
WHITE = (226, 232, 240, 255)    # #E2E8F0

# Coral / terracotta / crimson flat-shaded cutaway palette
CORAL_HI = (255, 138, 114)      # #FF8A72
CORAL_MID = (224, 90, 71)       # #E05A47
TERRACOTTA = (190, 56, 54)      # #BE3836
CRIMSON_DK = (124, 30, 42)      # #7C1E2A


def quantize_rgba(img: Image.Image, max_colors: int = 16) -> Image.Image:
    w, h = img.size
    px = img.load()
    coords, rgbs = [], []
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a >= 128:
                coords.append((x, y))
                rgbs.append((r, g, b))
    if not coords:
        return img
    strip = Image.new("RGB", (len(rgbs), 1))
    strip.putdata(rgbs)
    qs = strip.quantize(
        colors=max_colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    ).convert("RGB")
    qdata = list(
        qs.get_flattened_data() if hasattr(qs, "get_flattened_data") else qs.getdata()
    )
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    opx = out.load()
    for (x, y), (r, g, b) in zip(coords, qdata):
        opx[x, y] = (r, g, b, 255)
    return out


def add_1px_outline(img: Image.Image) -> Image.Image:
    w, h = img.size
    src = img.load()
    out = img.copy()
    dst = out.load()
    for y in range(h):
        for x in range(w):
            if src[x, y][3] < 128:
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < w and 0 <= ny < h and src[nx, ny][3] >= 128:
                        dst[x, y] = INK
                        break
    return out


def build_bg_morning() -> Image.Image:
    """Deep #131D33 navy room with vibrant #FFD700 / #FFF3A1 flat-shaded morning light shafts."""
    base = Image.open(SRC_CLEAN / "bg_desk_morning.png").convert("RGB")
    w, h = base.size
    px = base.load()
    out = base.copy()
    opx = out.load()

    # Warm up ONLY the bright cyan/blue glass panes strictly inside window frame (x: 36..72, y: 48..134)
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if 36 <= x <= 72 and 48 <= y <= 134:
                if b > r + 12 and g > 110:
                    opx[x, y] = (255, 243, 161) if g > 170 else (255, 215, 0)
            # Crisp flat-shaded diagonal morning sunbeams across upper room wall (zero blur!)
            if y < 194 and x >= 76:
                d = (x - 74) - int((y - 54) * 0.72)
                in_beam1 = -4 <= d <= 20 and y >= 50
                in_beam2 = 28 <= d <= 44 and y >= 62
                if (in_beam1 or in_beam2) and (r < 65 and g < 85 and b < 115):
                    opx[x, y] = (64, 70, 92) if in_beam1 else (48, 56, 80)
            # Brighten sunlit desk top patch slightly so desk pops
            elif 194 <= y <= 232 and 56 <= x <= 148:
                if r > g > b and r > 80:
                    opx[x, y] = (min(255, r + 24), min(255, g + 18), min(255, b + 6))

    return out.quantize(
        colors=28, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    ).convert("RGB")


def build_bg_dusk() -> Image.Image:
    """Rich moody 3 PM sunset room matching Shot 1 desk geometry for seamless loop."""
    base = Image.open(SRC_CLEAN / "bg_desk_dusk.png").convert("RGB")
    w, h = base.size
    px = base.load()
    out = base.copy()
    opx = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if 32 <= x <= 80 and 44 <= y <= 140 and r > 140 and r > b + 20:
                opx[x, y] = (255, 118, 72) if g > 100 else (217, 82, 54)
    return out.quantize(
        colors=28, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    ).convert("RGB")


def build_bg_synapse() -> Image.Image:
    """Vibrant flat-shaded coral/terracotta/crimson brain cutaway with clean 108px #131D33 corridor."""
    old = Image.open(SRC_CLEAN / "bg_synapse.png").convert("RGB")
    spx = old.load()
    img = Image.new("RGB", (180, 320), PANEL)
    px = img.load()

    # Remap tissue wall luminance to vibrant flat coral / terracotta / crimson palette
    for y in range(320):
        for x in range(180):
            if 37 <= x <= 142:
                px[x, y] = PANEL
                continue
            r, g, b = spx[x, y]
            # Preserve exact dark outlines
            if r < 30 and g < 30 and b < 40:
                px[x, y] = (9, 12, 20)
                continue
            # Corridor border edge check
            is_left_wall = x < 37
            edge_dist = (36 - x) if is_left_wall else (x - 143)
            if edge_dist == 0:
                px[x, y] = (9, 12, 20)
                continue
            # Quantize old wall brightness into 4 vibrant flat coral/terracotta bands
            lum = (r * 3 + g * 2 + b) // 6
            if lum >= 135:
                px[x, y] = CORAL_HI
            elif lum >= 95:
                px[x, y] = CORAL_MID
            elif lum >= 62:
                px[x, y] = TERRACOTTA
            else:
                px[x, y] = CRIMSON_DK

    # Add crisp 1px coral inner rim highlight right inside the dark corridor border
    for y in range(4, 316):
        if px[36, y] == (9, 12, 20) and px[35, y] != (9, 12, 20):
            if (y // 4) % 3 != 0:
                px[35, y] = CORAL_HI
        if px[143, y] == (9, 12, 20) and px[144, y] != (9, 12, 20):
            if ((y + 2) // 4) % 3 != 0:
                px[144, y] = CORAL_HI

    # Add subtle pixel-locked neural vein nodes inside both walls for depth (strictly outside x: 37..142)
    draw = ImageDraw.Draw(img)
    for ny in range(28, 300, 44):
        draw.rectangle((10, ny, 13, ny + 3), fill=(255, 215, 0), outline=(9, 12, 20))
        draw.rectangle((166, ny + 18, 169, ny + 21), fill=(0, 240, 255), outline=(9, 12, 20))

    # Guarantee 100% pure #131D33 central corridor x: 38..141 (104px wide!)
    for y in range(320):
        for x in range(38, 142):
            px[x, y] = PANEL

    return img.quantize(
        colors=24, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    ).convert("RGB")


def build_receptor_gold() -> Image.Image:
    """Wall-to-wall 108x52 gold A1/A2A adenosine receptor embedded in coral/crimson lipid bilayer."""
    w, h = 108, 52
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    head_hi = (255, 138, 114, 255)
    head_mid = (224, 90, 71, 255)
    head_dk = (168, 46, 52, 255)
    core_bg = (116, 28, 42, 255)

    # Lipid bilayer membrane spanning full 108px corridor
    draw.rectangle((0, 28, w - 1, 47), fill=core_bg)
    for x in range(0, w, 6):
        draw.rectangle((x + 1, 25, x + 4, 30), fill=head_mid, outline=INK)
        draw.point((x + 2, 26), fill=head_hi)
        draw.rectangle((x + 1, 44, x + 4, 49), fill=head_dk, outline=INK)
        draw.point((x + 2, 45), fill=head_mid)
        draw.line((x + 2, 31, x + 2, 43), fill=(190, 66, 68, 255))
        draw.line((x + 4, 31, x + 4, 43), fill=(148, 42, 52, 255))
    draw.line((0, 24, w - 1, 24), fill=INK)
    draw.line((0, 50, w - 1, 50), fill=INK)

    # Gold A1/A2A receptor cup/socket centered at x=54 (width 42px: x=33..75, y=4..42)
    # Left prong & right prong forming an unmistakable geometric docking cradle for the cyan wedge!
    # Base pedestal
    draw.rectangle((35, 22, 72, 39), fill=AMBER, outline=INK)
    draw.rectangle((37, 24, 70, 36), fill=GOLD)
    draw.rectangle((37, 33, 70, 37), fill=AMBER)
    # Anchoring feet into membrane
    draw.rectangle((30, 32, 36, 39), fill=AMBER_DK, outline=INK)
    draw.rectangle((71, 32, 77, 39), fill=AMBER_DK, outline=INK)
    draw.line((31, 33, 35, 33), fill=GOLD)
    draw.line((72, 33, 76, 33), fill=GOLD)
    # Left & right receptor arms (cradle jaws)
    draw.rectangle((33, 6, 44, 26), fill=GOLD, outline=INK)
    draw.rectangle((63, 6, 74, 26), fill=GOLD, outline=INK)
    # Bevel highlights on arms
    draw.line((35, 7, 42, 7), fill=CREAM)
    draw.line((35, 8, 35, 23), fill=CREAM)
    draw.line((65, 7, 72, 7), fill=CREAM)
    draw.line((72, 8, 72, 23), fill=AMBER)
    draw.line((42, 8, 42, 23), fill=AMBER)
    # Inner dark docking cavity (V-notch socket matching cyan caffeine wedge!)
    draw.polygon([(44, 7), (63, 7), (60, 24), (54, 29), (47, 24)], fill=INK)
    # Small glowing energy indicator dots on base
    draw.rectangle((42, 30, 44, 32), fill=CREAM, outline=INK)
    draw.rectangle((63, 30, 65, 32), fill=CREAM, outline=INK)

    return quantize_rgba(img, max_colors=16)


def build_caffeine_plugs() -> tuple[Image.Image, Image.Image]:
    """Glowing cyan hexagonal caffeine molecular wedge (NO 'C' shield!) + fading unbinding variant."""
    w, h = 36, 36
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Crisp hexagonal / diamond-tipped molecular wedge that physically slots into gold receptor!
    # Main outer crystal shape
    poly = [
        (11, 3), (24, 3),   # flat top crown
        (31, 10), (31, 18), # upper shoulders
        (24, 28), (18, 33), # lower wedge tip
        (11, 28), (4, 18),  # left wedge
        (4, 10),
    ]
    draw.polygon(poly, fill=CYAN_MID)
    # Inner bright cyan core facet
    inner = [
        (12, 6), (23, 6),
        (28, 11), (28, 17),
        (22, 25), (18, 29),
        (13, 25), (7, 17),
        (7, 11),
    ]
    draw.polygon(inner, fill=CYAN)
    # Right/bottom shading facet for 16-bit SNES crystal depth
    shade = [(22, 7), (28, 11), (28, 17), (22, 26), (18, 31), (18, 21), (22, 16)]
    draw.polygon(shade, fill=CYAN_DK)
    # Top-left cream specular glint
    draw.line((12, 6, 21, 6), fill=CREAM)
    draw.line((8, 11, 12, 7), fill=CREAM)
    draw.rectangle((10, 10, 13, 13), fill=CREAM)
    # Subtle inner hexagonal molecular ring (tiny pixel benzene-like ring — NO letter C!)
    ring = [(15, 12), (20, 12), (22, 16), (20, 20), (15, 20), (13, 16)]
    draw.polygon(ring, outline=INK)
    draw.line((16, 14, 19, 14), fill=WHITE)

    plug = add_1px_outline(img)
    plug = quantize_rgba(plug, max_colors=12)

    # Fading / unbinding variant (Shot 6 WEARS OFF: pixel-dithered/dissolving cyan-white plug!)
    fade = plug.copy()
    fpx = fade.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = fpx[x, y]
            if a < 128:
                continue
            # Checkerboard pixel dissolve around edges + pale white-cyan shift
            if (x + y) % 3 == 0 and (x < 10 or x > 25 or y < 8 or y > 26):
                fpx[x, y] = (0, 0, 0, 0)
            elif (r, g, b, a) != INK:
                fpx[x, y] = (min(255, r + 90), min(255, g + 40), 255, 255)
    return plug, quantize_rgba(fade, max_colors=10)


def build_adenosine_blob() -> Image.Image:
    """High-contrast purple/amber sleepy adenosine orb (24x24) that pops on #131D33 & coral."""
    w, h = 24, 24
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    purp_hi = (192, 132, 252, 255)   # #C084FC
    purp_mid = (147, 51, 234, 255)   # #9333EA
    purp_dk = (88, 28, 135, 255)     # #581C87

    # Plump sleepy droplet/orb silhouette
    draw.ellipse((3, 5, 20, 21), fill=purp_mid)
    draw.polygon([(12, 1), (17, 8), (7, 8)], fill=purp_mid)
    # Lower shadow crescent
    draw.pieslice((3, 5, 20, 21), 20, 165, fill=purp_dk)
    # Warm amber inner glow rim on upper-left so it reads purple/amber!
    draw.arc((5, 7, 18, 19), 195, 285, fill=AMBER, width=2)
    draw.point((8, 9), fill=CREAM)
    draw.point((9, 8), fill=CREAM)
    draw.point((12, 4), fill=purp_hi)
    # Half-closed sleepy eyes + tiny drowsy frown
    draw.line((7, 13, 10, 13), fill=INK)
    draw.point((8, 14), fill=GOLD)
    draw.line((14, 13, 17, 13), fill=INK)
    draw.point((15, 14), fill=GOLD)
    draw.line((10, 17, 13, 17), fill=INK)

    return quantize_rgba(add_1px_outline(img), max_colors=12)


def build_coffee_cup() -> Image.Image:
    """Crisp 16-bit iced coffee cup (28x36) with straw & ice cubes for Shot 1 desk slam."""
    w, h = 28, 36
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Cyan straw sticking out top-right
    draw.polygon([(16, 2), (19, 2), (17, 11), (14, 11)], fill=CYAN)
    # Dome lid
    draw.rectangle((5, 9, 22, 13), fill=WHITE)
    draw.line((7, 10, 20, 10), fill=CREAM)
    # Cup body (iced coffee amber + cream milk swirl)
    draw.polygon([(6, 13), (21, 13), (19, 33), (8, 33)], fill=AMBER)
    draw.polygon([(14, 14), (20, 14), (18, 32), (14, 32)], fill=AMBER_DK)
    # Cream milk band & ice cubes
    draw.rectangle((8, 15, 19, 18), fill=CREAM)
    draw.rectangle((9, 19, 12, 22), fill=WHITE)
    draw.rectangle((14, 21, 17, 24), fill=WHITE)
    # Cup sleeve band
    draw.rectangle((7, 24, 20, 28), fill=(19, 29, 51, 255))
    draw.line((9, 26, 18, 26), fill=GOLD)

    return quantize_rgba(add_1px_outline(img), max_colors=12)


def build_cover_hero(
    char_tired: Image.Image,
    receptor: Image.Image,
    plug: Image.Image,
    blob: Image.Image,
) -> Image.Image:
    """Composite crisp 160x104 cover hero: tired lifter/student LEFT | cyan plug jamming gold receptor RIGHT."""
    w, h = 160, 104
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Left half: tired character (76x76)
    img.paste(char_tired, (2, 16), char_tired)

    # Crisp diagonal lightning divider between left character & right mechanism
    draw.line((82, 8, 76, 96), fill=INK, width=4)
    draw.line((82, 8, 76, 96), fill=CYAN, width=2)

    # Right half: gold receptor cropped cleanly to fit + cyan caffeine plug jamming in + 2 adenosine dots blocked!
    rec_crop = receptor.crop((18, 0, 90, 52))  # 72x52 centered on gold receptor
    img.paste(rec_crop, (86, 48), rec_crop)
    img.paste(plug, (104, 28), plug)
    img.paste(blob, (86, 6), blob)
    img.paste(blob, (132, 10), blob)

    return img


def main() -> int:
    OUT_CLEAN.mkdir(parents=True, exist_ok=True)
    OUT_PUB.mkdir(parents=True, exist_ok=True)

    bg_m = build_bg_morning()
    bg_d = build_bg_dusk()
    bg_syn = build_bg_synapse()
    rec_gold = build_receptor_gold()
    plug, plug_fade = build_caffeine_plugs()
    blob = build_adenosine_blob()
    cup = build_coffee_cup()

    # Reuse crisp existing 16-bit character sprites
    char_names = ("char_tired.png", "char_chug.png", "char_overdrive.png", "char_crash.png")
    chars = {name: Image.open(SRC_CLEAN / name).convert("RGBA") for name in char_names}
    cover_hero = build_cover_hero(chars["char_tired.png"], rec_gold, plug, blob)

    assets: dict[str, Image.Image] = {
        "bg_desk_morning.png": bg_m,
        "bg_desk_dusk.png": bg_d,
        "bg_synapse.png": bg_syn,
        "receptor_gold.png": rec_gold,
        "caffeine_plug.png": plug,
        "caffeine_plug_fade.png": plug_fade,
        "adenosine_blob.png": blob,
        "coffee_cup.png": cup,
        "cover_hero_v2.png": cover_hero,
        **chars,
    }
    for name, im in assets.items():
        clean_p = OUT_CLEAN / name
        pub_p = OUT_PUB / name
        im.save(clean_p, format="PNG")
        shutil.copy2(clean_p, pub_p)
        print(f"OK  {name:24s} {im.width}x{im.height} mode={im.mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
