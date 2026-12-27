#!/usr/bin/env python3
"""Build cohesive native 16-bit SNES/GBA assets for Ep 02 (`ep02-caffeine`).

Idempotent: reads legacy originals from assets/sprites_raw/ep02_16bit_v4/_old_backup/
and fresh Nano Banana v4 SNES art from assets/sprites_raw/ep02_16bit_v4/.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
NB_DIR = ROOT / "assets" / "sprites_raw" / "ep02_16bit_v4"
OLD_BACKUP = NB_DIR / "_old_backup"
OUT_CLEAN = ROOT / "assets" / "sprites_clean" / "ep02_16bit"
OUT_PUB = ROOT / "engine" / "public" / "sprites" / "ep02_16bit"

INK = (9, 12, 20, 255)        # #090C14
PANEL = (19, 29, 51)          # #131D33
CYAN = (0, 240, 255, 255)     # #00F0FF
CYAN_DK = (0, 146, 176, 255)
GOLD = (255, 215, 0, 255)     # #FFD700
AMBER = (217, 119, 6, 255)    # #D97706
CREAM = (255, 243, 161, 255)  # #FFF3A1
RED = (255, 77, 77, 255)      # #FF4D4D
RED_DK = (153, 27, 27, 255)
WHITE = (226, 232, 240, 255)  # #E2E8F0


def chroma_remove_magenta(img: Image.Image) -> Image.Image:
    out = img.convert("RGBA")
    w, h = out.size
    px = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if r > 150 and b > 140 and g < min(r, b) - 70:
                px[x, y] = (0, 0, 0, 0)
            elif r > 90 and b > 85 and g < 45 and (r + b) > g * 5 + 140:
                px[x, y] = (0, 0, 0, 0)
    return out


def strip_magenta_tint_on_edges(img: Image.Image) -> Image.Image:
    out = img.copy()
    w, h = out.size
    px = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < 128:
                px[x, y] = (0, 0, 0, 0)
                continue
            has_trans = any(
                0 <= x + dx < w and 0 <= y + dy < h and px[x + dx, y + dy][3] < 128
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))
            )
            if has_trans and r > g + 35 and b > g + 30:
                px[x, y] = INK
    return out


def downsample_clean(
    img: Image.Image, tw: int, th: int, crop_bbox: bool = True, align_bottom: bool = False
) -> Image.Image:
    src = img.convert("RGBA")
    if crop_bbox:
        bb = src.getbbox()
        if bb:
            src = src.crop(bb)
    target_ar = tw / th
    cur_ar = src.width / max(1, src.height)
    if cur_ar > target_ar:
        pw = src.width
        ph = max(src.height, int(round(src.width / target_ar)))
    else:
        ph = src.height
        pw = max(src.width, int(round(src.height * target_ar)))
    canvas = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    ox = (pw - src.width) // 2
    oy = (ph - src.height) if align_bottom else (ph - src.height) // 2
    canvas.paste(src, (ox, oy))

    w, h = canvas.size
    px = canvas.load()
    dst = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    dpx = dst.load()
    for gy in range(th):
        y0 = int(gy * h / th)
        y1 = max(y0 + 1, int((gy + 1) * h / th))
        for gx in range(tw):
            x0 = int(gx * w / tw)
            x1 = max(x0 + 1, int((gx + 1) * w / tw))
            rs = gs = bs = oc = tc = 0
            for y in range(y0, min(y1, h)):
                for x in range(x0, min(x1, w)):
                    r, g, b, a = px[x, y]
                    tc += 1
                    if a >= 128:
                        rs += r
                        gs += g
                        bs += b
                        oc += 1
            if tc > 0 and (oc * 2 >= tc) and oc > 0:
                dpx[gx, gy] = (rs // oc, gs // oc, bs // oc, 255)
    return dst


def quantize_sprite(img: Image.Image, max_colors: int = 16) -> Image.Image:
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


def build_backgrounds() -> tuple[Image.Image, Image.Image, Image.Image]:
    raw_m = Image.open(NB_DIR / "bg_desk_morning_nb.jpg").convert("RGB")
    small_m = raw_m.resize((180, 320), Image.Resampling.BOX)
    bg_m = small_m.quantize(
        colors=28, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    ).convert("RGB")

    # Pixel-identical moody 3 PM purple-orange sunset lighting swap
    w, h = bg_m.size
    bg_d = Image.new("RGB", (w, h))
    mpx = bg_m.load()
    dpx = bg_d.load()
    for y in range(h):
        for x in range(w):
            r, g, b = mpx[x, y]
            if b > r + 40 and g > 130 and b > 170:
                nr, ng, nb = min(255, int(b * 1.02)), min(255, int(g * 0.66)), max(18, int(r * 0.58 + 38))
            elif b > r + 15 and g > 60 and y < 194:
                nr, ng, nb = min(255, int(b * 0.92)), min(255, int(g * 0.56)), min(255, int(b * 0.62))
            elif r > g + 20 and 190 <= y < 245:
                nr, ng, nb = max(18, int(r * 0.88)), max(14, int(g * 0.72)), max(14, int(b * 0.82))
            elif b >= r and b >= g and y >= 245:
                nr, ng, nb = min(255, int(r * 1.18 + 8)), max(10, int(g * 0.78)), max(16, int(b * 0.88))
            else:
                nr, ng, nb = min(255, int(r * 1.25 + 6)), max(9, int(g * 0.82)), max(18, int(b * 0.96))
            dpx[x, y] = (nr, ng, nb)
    bg_d = bg_d.quantize(
        colors=28, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    ).convert("RGB")

    # Wide 108px-corridor bg_synapse.png (x: 36..144)
    old_syn = Image.open(OLD_BACKUP / "bg_synapse.png").convert("RGB")
    spx = old_syn.load()
    new_syn = Image.new("RGB", (180, 320), PANEL)
    npx = new_syn.load()
    for y in range(320):
        for x in range(36):
            src_x = min(old_syn.width - 1, x + 2)
            r, g, b = spx[src_x, y]
            wiggle = (y * 7) % 13
            edge_x = 31 + (1 if wiggle < 4 else 2 if wiggle < 9 else 3)
            if x > edge_x:
                npx[x, y] = PANEL
            elif x == edge_x:
                npx[x, y] = (9, 12, 20)
            else:
                npx[x, y] = (r, g, b) if r > 55 else (82, 22, 34)
        for x in range(144, 180):
            rx = x - 144
            src_x = max(0, old_syn.width - 38 + rx)
            r, g, b = spx[src_x, y]
            wiggle = (y * 11 + 5) % 13
            edge_rx = 4 - (1 if wiggle < 4 else 2 if wiggle < 9 else 3)
            if rx < edge_rx:
                npx[x, y] = PANEL
            elif rx == edge_rx:
                npx[x, y] = (9, 12, 20)
            else:
                npx[x, y] = (r, g, b) if r > 55 else (82, 22, 34)

    for y in range(4, 316, 18):
        npx[34, y] = (200, 92, 82)
        npx[35, y] = (9, 12, 20)
        npx[34, y - 1] = (9, 12, 20)
        npx[34, y + 1] = (9, 12, 20)
        y2 = (y + 9) % 312 + 4
        npx[145, y2] = (200, 92, 82)
        npx[144, y2] = (9, 12, 20)
        npx[145, y2 - 1] = (9, 12, 20)
        npx[145, y2 + 1] = (9, 12, 20)

    new_syn = new_syn.quantize(
        colors=24, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    ).convert("RGB")
    qpx = new_syn.load()
    for y in range(320):
        for x in range(37, 143):
            qpx[x, y] = PANEL
    return bg_m, bg_d, new_syn


def build_shields() -> tuple[Image.Image, Image.Image]:
    raw_sh = Image.open(NB_DIR / "caffeine_shield_nb.jpg").convert("RGBA")
    keyed = strip_magenta_tint_on_edges(chroma_remove_magenta(raw_sh))
    sh = downsample_clean(keyed, 44, 44, crop_bbox=True)
    sh = quantize_sprite(sh, max_colors=12)

    # Tighten shoulder symmetry (upper y < 14 only so C stays intact)
    spx = sh.load()
    for y in range(0, 14):
        for x in range(0, 22):
            mx = 43 - x
            l_px = spx[x, y]
            if l_px[3] >= 128 and spx[mx, y][3] < 128:
                r, g, b, _ = l_px
                spx[mx, y] = AMBER if (r > 220 and g > 200) else l_px
            elif l_px[3] < 128 and spx[mx, y][3] >= 128:
                spx[mx, y] = (0, 0, 0, 0)

    # Silhouette-locked strained crimson-amber cracked shield (clean dark fissures, sparse hot glints!)
    cr = sh.copy()
    cpx = cr.load()
    for y in range(44):
        for x in range(44):
            r, g, b, a = cpx[x, y]
            if a < 128:
                continue
            if r < 40 and g < 40 and b < 45:
                cpx[x, y] = INK
            elif b > r + 40:
                cpx[x, y] = RED if g > 200 else RED_DK
            elif r > 180 and g > 140:
                cpx[x, y] = (255, 198, 70, 255) if g > 225 else (238, 118, 28, 255)
            else:
                cpx[x, y] = (140, 30, 20, 255)

    # Clean sharp branching dark pixel cracks (NO vertical white stripe!)
    crack_main = [
        (23, 6), (22, 7), (22, 8), (21, 9), (20, 10), (20, 11), (21, 12), (22, 13),
        (23, 14), (22, 15), (21, 16), (20, 17), (19, 18), (20, 19), (21, 20), (22, 21),
        (23, 22), (24, 23), (23, 24), (22, 25), (21, 26), (21, 27), (22, 28), (23, 29),
        (22, 30), (21, 31), (21, 32), (22, 33), (22, 34),
    ]
    crack_branches = [
        [(20, 10), (18, 11), (17, 11), (15, 12), (14, 13)],
        [(22, 13), (24, 13), (25, 12), (27, 11), (29, 11)],
        [(19, 18), (17, 19), (16, 20), (14, 20), (13, 21)],
        [(23, 22), (25, 22), (27, 23), (28, 24), (30, 24)],
        [(21, 26), (19, 27), (17, 28), (16, 29)],
        [(23, 29), (25, 30), (27, 30), (29, 31)],
    ]
    # Sparse 1px hot-cream stress spark ONLY at 4 main crack bends
    for hx, hy in ((21, 10), (24, 14), (20, 19), (24, 23), (22, 27)):
        if cpx[hx, hy][3] >= 128 and cpx[hx, hy] != INK:
            cpx[hx, hy] = CREAM
    # Draw crisp dark cracks
    for pts in [crack_main, *crack_branches]:
        for cx, cy in pts:
            if 0 <= cx < 44 and 0 <= cy < 44 and cpx[cx, cy][3] >= 128:
                cpx[cx, cy] = INK
    # Small notched chip missing on top-right shoulder rim
    for chip in ((31, 6), (32, 6), (32, 7)):
        cpx[chip[0], chip[1]] = (0, 0, 0, 0)
    return sh, cr


def draw_bolt(draw: ImageDraw.ImageDraw, px, ox: int, oy: int, flip_x: bool = False) -> None:
    """Chunky 16-bit SNES arcade lightning bolt with crisp 1px #090C14 outline."""
    pts = [
        (3, 0), (4, 0), (5, 0),
        (2, 1), (3, 1), (4, 1),
        (1, 2), (2, 2), (3, 2), (4, 2),
        (0, 3), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3),
        (2, 4), (3, 4), (4, 4),
        (1, 5), (2, 5), (3, 5),
        (0, 6), (1, 6), (2, 6),
        (0, 7), (1, 7),
    ]
    mapped = [((5 - bx if flip_x else bx) + ox, by + oy) for bx, by in pts]
    mset = set(mapped)
    for x, y in mapped:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) not in mset and 0 <= nx < 76 and 0 <= ny < 76:
                px[nx, ny] = INK
    for x, y in mapped:
        if 0 <= x < 76 and 0 <= y < 76:
            px[x, y] = CREAM if (y - oy) <= 2 else GOLD


def build_characters() -> tuple[Image.Image, Image.Image, Image.Image, Image.Image]:
    raw_t = Image.open(NB_DIR / "char_tired_nb.jpg").convert("RGBA")
    keyed_t = strip_magenta_tint_on_edges(chroma_remove_magenta(raw_t))
    tired = downsample_clean(keyed_t, 76, 76, crop_bbox=True, align_bottom=True)
    tired = quantize_sprite(tired, max_colors=18)

    tpx = tired.load()
    skin = tpx[38, 30] if tpx[38, 30][3] >= 128 else (218, 165, 118, 255)

    # 2. char_chug.png: Natural wide SNES shocked eyes + raised brows + open shout mouth + chunky gold lightning!
    chug = tired.copy()
    cpx = chug.load()
    dc = ImageDraw.Draw(chug)
    # Clear old brows & tired purple bags cleanly (exact coords from ASCII map!)
    dc.rectangle((27, 21, 35, 31), fill=skin)
    dc.rectangle((40, 21, 48, 31), fill=skin)
    # Raised shocked eyebrows (1px curved)
    dc.line((28, 22, 33, 21), fill=INK)
    dc.line((42, 21, 47, 22), fill=INK)
    # Rounded natural SNES wide eyes (NOT boxy rectangles!)
    for ex in (28, 41):
        dc.rectangle((ex + 1, 25, ex + 5, 29), fill=WHITE)
        dc.line((ex + 1, 25, ex + 5, 25), fill=INK)
        dc.line((ex + 1, 29, ex + 5, 29), fill=INK)
        dc.line((ex, 26, ex, 28), fill=INK)
        dc.line((ex + 6, 26, ex + 6, 28), fill=INK)
        # Centered sharp iris + white catchlight + cyan caffeine spark
        dc.rectangle((ex + 2, 26, ex + 4, 28), fill=INK)
        cpx[ex + 2, 26] = (255, 255, 255, 255)
        cpx[ex + 4, 27] = CYAN
    # Energetic open "O/A" mouth
    dc.rectangle((34, 37, 42, 42), fill=skin)
    dc.rectangle((35, 38, 41, 41), fill=INK)
    dc.rectangle((36, 39, 40, 40), fill=(185, 62, 62, 255))
    dc.line((36, 38, 40, 38), fill=WHITE)
    # Chunky gold pixel lightning bolts flanking face
    draw_bolt(dc, cpx, 8, 19, flip_x=False)
    draw_bolt(dc, cpx, 62, 19, flip_x=True)

    # 3. char_overdrive.png: Locked-in fierce focus + cyan/gold speed ticks + hunched +2px + clean energy aura!
    over = tired.copy()
    opx = over.load()
    do = ImageDraw.Draw(over)
    do.rectangle((27, 21, 35, 31), fill=skin)
    do.rectangle((40, 21, 48, 31), fill=skin)
    for ex, is_left in ((28, True), (41, False)):
        do.rectangle((ex + 1, 27, ex + 5, 29), fill=WHITE)
        do.line((ex, 26, ex + 6, 26), fill=INK)
        do.line((ex, 29, ex + 6, 29), fill=INK)
        opx[ex, 27] = INK
        opx[ex, 28] = INK
        opx[ex + 6, 27] = INK
        opx[ex + 6, 28] = INK
        do.rectangle((ex + 3, 27, ex + 4, 28), fill=INK)
        opx[ex + 2, 27] = CYAN
        if is_left:
            do.line((ex, 24, ex + 6, 26), fill=INK, width=1)
            do.line((ex, 25, ex + 6, 27), fill=INK, width=1)
        else:
            do.line((ex, 26, ex + 6, 24), fill=INK, width=1)
            do.line((ex, 27, ex + 6, 25), fill=INK, width=1)
    # Fierce grit grin
    do.rectangle((33, 37, 43, 42), fill=skin)
    do.rectangle((34, 38, 42, 40), fill=INK)
    do.line((35, 39, 41, 39), fill=WHITE)
    # Subtle focused blush ticks
    do.line((26, 32, 28, 32), fill=AMBER)
    do.line((47, 32, 49, 32), fill=AMBER)
    # Crisp energy speed bursts (outlined so they pop against light & dark!)
    for (sx, sy, dx, dy, col) in (
        (10, 17, 16, 21, GOLD),
        (65, 17, 59, 21, GOLD),
        (6, 29, 13, 30, CYAN),
        (69, 29, 62, 30, CYAN),
        (10, 41, 16, 38, CREAM),
        (65, 41, 59, 38, CREAM),
    ):
        do.line((sx, sy + 1, dx, dy + 1), fill=INK, width=2)
        do.line((sx, sy, dx, dy), fill=col, width=2)
    hunched = Image.new("RGBA", (76, 76), (0, 0, 0, 0))
    hunched.paste(over, (0, 2))
    over = hunched

    # 4. char_crash.png: Desk-FREE slumped guy + 1 empty white mug (ZERO stray brown table slivers!)
    old_cr = Image.open(OLD_BACKUP / "char_crash.png").convert("RGBA")
    ow, oh = old_cr.size
    cr_px = old_cr.load()
    clean_cr = Image.new("RGBA", (ow, oh), (0, 0, 0, 0))
    ncpx = clean_cr.load()
    for y in range(oh):
        for x in range(ow):
            r, g, b, a = cr_px[x, y]
            if a < 128:
                continue
            # Hard clip everything below desk surface except the foreground hanging hand (x:33..45, y<=55)
            if y >= 39 and not (33 <= x <= 44 and y <= 55):
                continue
            # Strip left wooden table edge strictly (x < 30 and y >= 33)
            if x < 28 and y >= 33:
                continue
            # Strip right wooden table corner strictly (x > 73 and y >= 28)
            if x > 74 and y >= 29:
                continue
            # Keep white empty mug (x: 61..75, y: 22..38)
            is_mug = (61 <= x <= 75 and 22 <= y <= 38)
            # Strip flat brown wooden plank pixels (keep bright warm skin & grey shirt & dark hair!)
            is_wood = (
                y >= 29
                and not is_mug
                and r < 190
                and r > 90
                and (r - b) > 36
                and (r - g) > 20
            )
            if is_wood:
                continue
            # Strip wood strip wedged between right forearm & mug (x: 56..63, y: 31..39)
            if 57 <= x <= 62 and 31 <= y <= 39 and not (r > 195 and g > 175):
                continue
            ncpx[x, y] = (r, g, b, 255)

    # Remove isolated 1-2px specks
    c2 = clean_cr.copy()
    c2px = c2.load()
    for y in range(1, oh - 1):
        for x in range(1, ow - 1):
            if ncpx[x, y][3] >= 128:
                nbrs = sum(1 for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)) if ncpx[x + dx, y + dy][3] >= 128)
                if nbrs == 0:
                    c2px[x, y] = (0, 0, 0, 0)
    # Crisp 1px #090C14 outline along transparent edges
    out_cr = c2.copy()
    opx_cr = out_cr.load()
    for y in range(1, oh - 1):
        for x in range(1, ow - 1):
            if c2px[x, y][3] < 128:
                if any(c2px[x + dx, y + dy][3] >= 128 for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1))):
                    opx_cr[x, y] = INK
    bb = out_cr.getbbox()
    final_cr = Image.new("RGBA", (84, 64), (0, 0, 0, 0))
    if bb:
        crop = out_cr.crop(bb)
        ox = (84 - crop.width) // 2
        oy = 64 - crop.height
        final_cr.paste(crop, (ox, max(0, oy)), crop)

    return tired, chug, over, quantize_sprite(final_cr, max_colors=18)


def build_receptor() -> Image.Image:
    """Full-corridor 108x52 receptor_lock.png with razor-sharp cyan keyhole & wall-to-wall pink lipid membrane!"""
    w, h = 108, 52
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    head_hi = (244, 134, 146, 255)
    head_mid = (214, 92, 112, 255)
    head_dk = (146, 52, 74, 255)
    core_bg = (112, 36, 56, 255)

    draw.rectangle((0, 29, w - 1, 47), fill=core_bg)
    for x in range(0, w, 6):
        draw.rectangle((x + 1, 26, x + 4, 31), fill=head_mid, outline=INK)
        draw.point((x + 2, 27), fill=head_hi)
        draw.rectangle((x + 1, 44, x + 4, 49), fill=head_dk, outline=INK)
        draw.point((x + 2, 45), fill=head_mid)
        draw.line((x + 2, 32, x + 2, 43), fill=(168, 72, 92, 255))
        draw.line((x + 4, 32, x + 4, 43), fill=(140, 56, 76, 255))
    draw.line((0, 25, w - 1, 25), fill=INK)
    draw.line((0, 50, w - 1, 50), fill=INK)

    # Crisp chunky pixel sci-fi keyhole receptor socket dead-center (x: 34..74, y: 2..38)
    # Outer cyan turret shoulders + dark ink border
    draw.rectangle((38, 12, 69, 36), fill=CYAN_DK, outline=INK)
    draw.rectangle((40, 14, 67, 34), fill=CYAN)
    # Rounded top dome cap
    draw.rectangle((43, 6, 64, 18), fill=CYAN, outline=INK)
    draw.rectangle((46, 3, 61, 8), fill=CYAN, outline=INK)
    # Clean flat interior top lip where caffeine shield lands
    draw.line((46, 4, 61, 4), fill=WHITE)
    draw.line((44, 7, 46, 7), fill=WHITE)
    # Deep #090C14 keyhole cavity center (unmistakable lock silhouette!)
    draw.ellipse((48, 9, 59, 19), fill=INK)
    draw.polygon([(51, 17), (56, 17), (58, 29), (49, 29)], fill=INK)
    # Inner bevel shading along right side & bottom feet anchoring solidly into lipid membrane
    draw.rectangle((63, 14, 66, 34), fill=CYAN_DK)
    draw.rectangle((33, 30, 39, 36), fill=CYAN_DK, outline=INK)
    draw.rectangle((68, 30, 74, 36), fill=CYAN_DK, outline=INK)
    draw.line((34, 31, 38, 31), fill=CYAN)
    draw.line((69, 31, 73, 31), fill=CYAN)
    draw.line((38, 36, 69, 36), fill=INK)

    return quantize_sprite(img, max_colors=16)


def build_blob() -> Image.Image:
    old_b = Image.open(OLD_BACKUP / "adenosine_blob.png").convert("RGBA")
    bpx = old_b.load()
    out = Image.new("RGBA", old_b.size, (0, 0, 0, 0))
    opx = out.load()
    w, h = old_b.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = bpx[x, y]
            if a < 128:
                continue
            if r < 65 and g < 35 and b < 55:
                opx[x, y] = INK
            else:
                opx[x, y] = (min(255, r + 10), g, min(255, b + 8), 255)
    if opx[9, 10][3] >= 128:
        opx[9, 10] = (255, 165, 185, 255)
    if opx[10, 9][3] >= 128:
        opx[10, 9] = (255, 165, 185, 255)
    return quantize_sprite(out, max_colors=12)


def main() -> int:
    OUT_CLEAN.mkdir(parents=True, exist_ok=True)
    OUT_PUB.mkdir(parents=True, exist_ok=True)

    bg_m, bg_d, bg_syn = build_backgrounds()
    sh, sh_cr = build_shields()
    tired, chug, over, crash = build_characters()
    rec = build_receptor()
    blob = build_blob()

    assets = {
        "bg_desk_morning.png": bg_m,
        "bg_desk_dusk.png": bg_d,
        "bg_synapse.png": bg_syn,
        "caffeine_shield.png": sh,
        "caffeine_shield_cracked.png": sh_cr,
        "char_tired.png": tired,
        "char_chug.png": chug,
        "char_overdrive.png": over,
        "char_crash.png": crash,
        "receptor_lock.png": rec,
        "adenosine_blob.png": blob,
    }
    for name, im in assets.items():
        clean_p = OUT_CLEAN / name
        pub_p = OUT_PUB / name
        im.save(clean_p, format="PNG")
        shutil.copy2(clean_p, pub_p)
        print(f"OK  {name:28s} {im.width}x{im.height} mode={im.mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
