#!/usr/bin/env python3
"""Build polished 16-bit Pixel-Cinema plates for Ep 03 Shots 2, 4, 5, 6.

Uses 4x supersampling + masked layers + smooth cubic splines + bold #090C14 outlines,
flat 3-tone cel-shading, and <=56-color quantization matching Shot 1's indie-pixel craft.
"""

from __future__ import annotations

import math
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT_FLOW = ROOT / "assets" / "flow_pixel"
OUT_PUB = ROOT / "engine" / "public" / "ep03"
SS = 4

INK = (9, 12, 20)
NAVY = (13, 19, 36)       # #0D1324
STAR_LO = (68, 78, 126)
STAR_HI = (182, 198, 240)
STAR_GOLD = (255, 224, 132)


def S(v: float) -> int:
    return int(round(v * SS))


def pts_S(pts: list[tuple[float, float]]) -> list[tuple[int, int]]:
    return [(S(x), S(y)) for x, y in pts]


def cubic_pts(p0, p1, p2, p3, n: int = 28) -> list[tuple[int, int]]:
    out = []
    for i in range(n + 1):
        u = i / n
        m = 1.0 - u
        x = m**3 * p0[0] + 3 * m**2 * u * p1[0] + 3 * m * u**2 * p2[0] + u**3 * p3[0]
        y = m**3 * p0[1] + 3 * m**2 * u * p1[1] + 3 * m * u**2 * p2[1] + u**3 * p3[1]
        out.append((S(x), S(y)))
    return out


def spline_poly(segments: list[tuple], n: int = 18) -> list[tuple[int, int]]:
    pts: list[tuple[int, int]] = []
    for seg in segments:
        pts.extend(cubic_pts(seg[0], seg[1], seg[2], seg[3], n=n)[:-1])
    return pts


def finalize(hi: Image.Image, tw: int, th: int, colors: int = 56) -> Image.Image:
    small = hi.resize((tw, th), Image.Resampling.NEAREST)
    return small.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")


def draw_stars(d: ImageDraw.ImageDraw, w: int, h: int, seed: int = 13) -> None:
    rng_val = seed * 1103515245 + 12345
    def rnd():
        nonlocal rng_val
        rng_val = (rng_val * 1103515245 + 12345) & 0x7FFFFFFF
        return rng_val / 0x7FFFFFFF

    for _ in range(48):
        sx = int(rnd() * w)
        sy = int(rnd() * h)
        col = STAR_GOLD if rnd() > 0.86 else (STAR_HI if rnd() > 0.45 else STAR_LO)
        sz = 2 if rnd() > 0.82 else 1
        d.rectangle((S(sx), S(sy), S(sx + sz) - 1, S(sy + sz) - 1), fill=col)


def build_shot2_body_plate() -> Image.Image:
    """270x620 tall translucent purple-lavender anatomical silhouette (clean mask, no seams)."""
    W, H = 270, 620
    bg = Image.new("RGB", (S(W), S(H)), NAVY)
    bd = ImageDraw.Draw(bg)
    # Subtle atmospheric vertical nebula halo behind body
    for r, col in ((220, (16, 22, 44)), (150, (22, 24, 52)), (96, (28, 28, 62))):
        bd.ellipse((S(135 - r), S(290 - r * 1.3), S(135 + r), S(290 + r * 1.3)), fill=col)
    draw_stars(bd, W, H, seed=21)

    cx = 135
    BODY_SH = (62, 46, 108)
    BODY_MD = (98, 72, 160)
    BODY_HI = (148, 118, 214)
    BODY_RIM = (192, 168, 242)

    # Smooth symmetric half-body contour mirrored cleanly
    right_half = [
        ((cx, 72), (cx + 26, 72), (cx + 38, 96), (cx + 36, 126)),
        ((cx + 36, 126), (cx + 34, 152), (cx + 20, 162), (cx + 16, 174)),
        ((cx + 16, 174), (cx + 18, 186), (cx + 48, 192), (cx + 64, 212)),
        ((cx + 64, 212), (cx + 76, 228), (cx + 80, 276), (cx + 82, 326)),
        ((cx + 82, 326), (cx + 85, 344), (cx + 76, 358), (cx + 66, 356)),
        ((cx + 66, 356), (cx + 60, 350), (cx + 60, 328), (cx + 56, 266)),
        ((cx + 56, 266), (cx + 52, 248), (cx + 46, 248), (cx + 44, 286)),
        ((cx + 44, 286), (cx + 40, 328), (cx + 46, 372), (cx + 48, 404)),
        ((cx + 48, 404), (cx + 48, 456), (cx + 44, 528), (cx + 40, 586)),
        ((cx + 40, 586), (cx + 48, 598), (cx + 46, 608), (cx + 18, 608)),
        ((cx + 18, 608), (cx + 12, 606), (cx + 12, 582), (cx + 12, 514)),
        ((cx + 12, 514), (cx + 10, 444), (cx + 8, 402), (cx, 400)),
    ]
    r_pts = spline_poly(right_half, n=12)
    l_pts = [(S(2 * cx) - x, y) for x, y in reversed(r_pts)]
    body_poly = r_pts + l_pts

    # Build silhouette mask so shading stays 100% clipped inside the body!
    mask = Image.new("L", (S(W), S(H)), 0)
    md = ImageDraw.Draw(mask)
    md.polygon(body_poly, fill=255)

    # Outer thick #090C14 outline on bg
    bd.polygon(body_poly, fill=INK, outline=INK, width=S(8))

    layer = Image.new("RGB", (S(W), S(H)), BODY_MD)
    ld = ImageDraw.Draw(layer)
    # Right-side cel shadow band
    ld.rectangle((S(cx + 8), 0, S(W), S(H)), fill=BODY_SH)
    # Inner soft core glow gradient
    ld.ellipse((S(cx - 38), S(194), S(cx + 38), S(374)), fill=(82, 58, 138))
    # Left rim cel highlight
    ld.polygon(pts_S([(cx - 88, 68), (cx - 14, 68), (cx - 32, 610), (cx - 88, 610)]), fill=BODY_HI)
    ld.line(pts_S([(cx - 60, 218), (cx - 72, 240), (cx - 76, 324)]), fill=BODY_RIM, width=S(3))
    ld.line(pts_S([(cx - 30, 84), (cx - 34, 118), (cx - 24, 148)]), fill=BODY_RIM, width=S(3))

    # Translucent cranial cavity (for head dimming overlay in Shot 2)
    ld.ellipse((S(cx - 26), S(86), S(cx + 26), S(138)), fill=(68, 56, 128), outline=(146, 126, 224), width=S(2))

    # Clean ribcage curves (subtle anatomical translucency)
    for ry, hw in ((220, 32), (236, 34), (252, 32), (268, 28)):
        for side in (-1, 1):
            x0, x1 = (cx + 8, cx + hw) if side == 1 else (cx - hw, cx - 8)
            ld.arc((S(x0), S(ry - 6), S(x1), S(ry + 12)), -45 if side == 1 else 135, 65 if side == 1 else 225,
                   fill=(136, 112, 206), width=S(2))

    # Internal vascular tree (smoothly connected crimson base channels)
    ves_ink = (48, 16, 40)
    ves_mid = (128, 34, 66)
    ves_hi = (176, 56, 88)
    branches = [
        # Carotids
        cubic_pts((cx - 8, 118), (cx - 10, 152), (cx - 10, 186), (cx - 4, 218)),
        cubic_pts((cx + 8, 118), (cx + 10, 152), (cx + 10, 186), (cx + 4, 218)),
        # Descending aorta
        cubic_pts((cx, 220), (cx - 3, 272), (cx + 3, 336), (cx, 386)),
        # Iliac -> femoral legs
        cubic_pts((cx, 384), (cx - 20, 410), (cx - 25, 496), (cx - 26, 588)),
        cubic_pts((cx, 384), (cx + 20, 410), (cx + 25, 496), (cx + 26, 588)),
        # Arms
        cubic_pts((cx - 10, 214), (cx - 50, 216), (cx - 66, 260), (cx - 72, 338)),
        cubic_pts((cx + 10, 214), (cx + 50, 216), (cx + 66, 260), (cx + 72, 338)),
    ]
    for pts in branches:
        ld.line(pts, fill=ves_ink, width=S(8))
    for pts in branches:
        ld.line(pts, fill=ves_mid, width=S(4))
    for pts in branches:
        ld.line(pts, fill=ves_hi, width=S(1))

    # Seamless stylized heart (solid fill painted over single outline — NO bisecting seam!)
    h_poly = spline_poly([
        ((cx, 220), (cx - 14, 206), (cx - 24, 224), (cx - 14, 236)),
        ((cx - 14, 236), (cx - 6, 246), (cx - 2, 250), (cx, 254)),
        ((cx, 254), (cx + 2, 250), (cx + 6, 246), (cx + 14, 236)),
        ((cx + 14, 236), (cx + 24, 224), (cx + 14, 206), (cx, 220)),
    ], n=10)
    ld.polygon(h_poly, fill=INK, outline=INK, width=S(5))
    ld.polygon(h_poly, fill=(172, 42, 72))
    ld.ellipse((S(cx - 12), S(218), S(cx - 2), S(228)), fill=(224, 96, 118))

    bg.paste(layer, (0, 0), mask)
    out = finalize(bg, W, H, colors=52)
    out.save(OUT_FLOW / "ep03_shot2_body_plate.png", format="PNG")
    shutil.copy2(OUT_FLOW / "ep03_shot2_body_plate.png", OUT_PUB / "ep03_shot2_body_plate.png")
    print("OK ep03_shot2_body_plate.png", out.size)
    return out


def build_shot4_chest_bg() -> Image.Image:
    """270x480 deep thoracic cutaway with graceful open rib arcs (NO stacked donut ovals!)."""
    W, H = 270, 480
    im = Image.new("RGB", (S(W), S(H)), (10, 14, 28))
    d = ImageDraw.Draw(im)

    # Outer muscular wall + deep pleural cavity
    d.ellipse((S(-42), S(78), S(W + 42), S(462)), fill=(24, 18, 44), outline=INK, width=S(5))
    d.ellipse((S(-10), S(110), S(W + 10), S(434)), fill=(16, 14, 34))

    # Subtle spine column dimly visible behind heart
    d.rectangle((S(116), S(104), S(154), S(450)), fill=(22, 22, 48))
    for vy in range(118, 440, 26):
        d.rounded_rectangle((S(120), S(vy), S(150), S(vy + 18)), radius=S(4), fill=(30, 32, 64), outline=(14, 16, 32), width=S(2))

    # Graceful sweeping curved rib arcs entering from left/right (NO closed donuts!)
    rib_rows = [(168, 76), (212, 86), (258, 90), (304, 84), (348, 74)]
    for ry, reach in rib_rows:
        for side in (-1, 1):
            if side == -1:
                pts = cubic_pts((-12, ry - 18), (22, ry - 10), (reach - 10, ry + 14), (reach, ry + 36))
            else:
                pts = cubic_pts((W + 12, ry - 18), (W - 22, ry - 10), (W - reach + 10, ry + 14), (W - reach, ry + 36))
            d.line(pts, fill=INK, width=S(17))
            d.line(pts, fill=(44, 48, 86), width=S(11))
            hi = [(x, y - S(2)) for x, y in pts]
            d.line(hi, fill=(76, 84, 134), width=S(3))

    # Subtle diaphragm dome anchor at bottom
    dia = cubic_pts((-10, 412), (68, 372), (202, 372), (W + 10, 412))
    dia_poly = dia + [(S(W + 10), S(490)), (S(-10), S(490))]
    d.polygon(dia_poly, fill=(38, 22, 48), outline=INK, width=S(4))
    d.line(dia, fill=(76, 38, 68), width=S(3))

    draw_stars(d, W, H, seed=44)
    out = finalize(im, W, H, colors=36)
    out.save(OUT_FLOW / "ep03_shot4_chest_bg.png", format="PNG")
    shutil.copy2(OUT_FLOW / "ep03_shot4_chest_bg.png", OUT_PUB / "ep03_shot4_chest_bg.png")
    print("OK ep03_shot4_chest_bg.png", out.size)
    return out


def build_shot5_brain_eye_plate() -> Image.Image:
    """270x480 smooth curved side-profile head/brain/eye cutaway plate with optic tract."""
    W, H = 270, 480
    bg = Image.new("RGB", (S(W), S(H)), NAVY)
    bd = ImageDraw.Draw(bg)
    for r, col in ((180, (16, 22, 44)), (120, (22, 26, 54))):
        bd.ellipse((S(134 - r), S(284 - r), S(134 + r), S(284 + r)), fill=col)
    draw_stars(bd, W, H, seed=55)

    SKIN_SH = (38, 44, 78)
    SKIN_MD = (58, 68, 118)
    SKIN_HI = (94, 108, 168)
    BRAIN_DK = (50, 44, 98)
    BRAIN_MD = (84, 76, 156)
    BRAIN_HI = (128, 118, 208)

    # Smooth spline side-profile head facing right (clean natural forehead, nose, lips, chin, neck)
    head_poly = spline_poly([
        ((52, 486), (52, 430), (54, 386), (62, 356)),
        ((62, 356), (40, 326), (34, 272), (46, 226)),
        ((46, 226), (62, 184), (104, 164), (150, 168)),
        ((150, 168), (190, 174), (216, 202), (222, 236)),
        ((222, 236), (226, 250), (220, 260), (224, 268)),
        # Nose bridge -> tip -> philtrum -> lips -> chin -> jaw -> front neck
        ((224, 268), (234, 286), (242, 300), (234, 308)),
        ((234, 308), (224, 310), (226, 320), (222, 326)),
        ((222, 326), (228, 334), (224, 342), (216, 346)),
        ((216, 346), (222, 358), (218, 372), (198, 376)),
        ((198, 376), (174, 380), (156, 378), (152, 396)),
        ((152, 396), (148, 432), (152, 460), (156, 486)),
        ((156, 486), (120, 486), (80, 486), (52, 486)),
    ], n=14)

    mask = Image.new("L", (S(W), S(H)), 0)
    ImageDraw.Draw(mask).polygon(head_poly, fill=255)
    bd.polygon(head_poly, fill=INK, outline=INK, width=S(8))

    layer = Image.new("RGB", (S(W), S(H)), SKIN_MD)
    ld = ImageDraw.Draw(layer)
    # Rear neck/backhead shadow
    ld.polygon(pts_S([(0, 486), (0, 310), (96, 360), (112, 486)]), fill=SKIN_SH)
    # Forehead & nose cel rim highlight
    ld.line(cubic_pts((150, 172), (188, 178), (214, 204), (220, 236)), fill=SKIN_HI, width=S(3))
    ld.line(cubic_pts((222, 270), (232, 286), (238, 298), (232, 306)), fill=SKIN_HI, width=S(2))

    # Brainstem & spinal cord
    stem_poly = spline_poly([
        ((86, 486), (88, 410), (92, 360), (104, 326)),
        ((104, 326), (116, 314), (128, 316), (134, 336)),
        ((134, 336), (136, 378), (132, 430), (130, 486)),
        ((130, 486), (114, 486), (98, 486), (86, 486)),
    ], n=10)
    ld.polygon(stem_poly, fill=INK, outline=INK, width=S(6))
    ld.polygon(stem_poly, fill=BRAIN_DK)
    ld.line(pts_S([(108, 328), (104, 478)]), fill=BRAIN_MD, width=S(5))

    # Cerebellum
    ld.ellipse((S(58), S(296), S(108), S(342)), fill=BRAIN_DK, outline=INK, width=S(4))
    for cy in (306, 316, 326, 334):
        ld.arc((S(62), S(cy - 6), S(104), S(cy + 6)), 10, 170, fill=BRAIN_MD, width=S(2))

    # Cerebral cortex polygon (clean organic brain shape inside skull)
    cortex_poly = spline_poly([
        ((56, 266), (48, 232), (68, 198), (112, 188)),
        ((112, 188), (156, 182), (194, 200), (202, 238)),
        ((202, 238), (204, 268), (186, 294), (152, 298)),
        ((152, 298), (128, 300), (112, 290), (96, 302)),
        ((96, 302), (72, 304), (60, 290), (56, 266)),
    ], n=14)
    c_mask = Image.new("L", (S(W), S(H)), 0)
    ImageDraw.Draw(c_mask).polygon(cortex_poly, fill=255)
    ld.polygon(cortex_poly, fill=INK, outline=INK, width=S(7))

    cortex_tex = Image.new("RGB", (S(W), S(H)), BRAIN_MD)
    # Reuse SOLID brain gyri walls from Ep 02 v3_synapse_wide.png (zero center hole!), tinted muted indigo
    raw_brain_path = ROOT / "assets" / "sprites_clean" / "ep02_v3" / "v3_synapse_wide.png"
    if raw_brain_path.exists():
        rw = Image.open(raw_brain_path).convert("RGB")
        # Tile left wall (x:0..32) + mirrored copy horizontally across 160px width so zero dark cavity appears
        strip_w = rw.crop((0, 12, 34, 152))
        tiled = Image.new("RGB", (170, 140))
        for k in range(5):
            piece = strip_w.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if k % 2 == 1 else strip_w
            tiled.paste(piece, (k * 34, 0))
        rb = tiled.resize((S(160), S(124)), Image.Resampling.NEAREST)
        rpx = rb.load()
        for yy in range(rb.height):
            for xx in range(rb.width):
                r, g, b = rpx[xx, yy]
                lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
                if lum < 0.20:
                    rpx[xx, yy] = INK
                elif lum < 0.36:
                    rpx[xx, yy] = (46, 40, 96)
                elif lum < 0.56:
                    rpx[xx, yy] = (86, 76, 158)
                else:
                    rpx[xx, yy] = (138, 126, 218)
        cortex_tex.paste(rb, (S(46), S(182)))
    cd = ImageDraw.Draw(cortex_tex)
    # Subtle soft occipital visual cortex highlight
    cd.ellipse((S(58), S(248), S(96), S(288)), fill=(122, 124, 218))
    layer.paste(cortex_tex, (0, 0), c_mask)
    # Crisp outer brain contour outline on top so silhouette stays sharp
    ld.line(cortex_poly + [cortex_poly[0]], fill=INK, width=S(4))

    # Optic tract connecting visual cortex (76,272) -> thalamus (124,276) -> optic nerve -> recessed eyeball (204,268)
    optic_pts = cubic_pts((74, 272), (116, 286), (156, 278), (200, 268), n=32)
    ld.line(optic_pts, fill=INK, width=S(8))
    ld.line(optic_pts, fill=(44, 126, 162), width=S(4))
    ld.line(optic_pts, fill=(116, 218, 244), width=S(1))

    # Recessed eye socket cavity + eyeball neatly tucked behind eyelids!
    ld.ellipse((S(192), S(252), S(222), S(284)), fill=INK)
    ld.ellipse((S(194), S(254), S(220), S(282)), fill=(228, 234, 246), outline=INK, width=S(3))
    ld.ellipse((S(206), S(258), S(219), S(277)), fill=(42, 168, 198), outline=INK, width=S(2))
    ld.ellipse((S(211), S(262), S(218), S(273)), fill=INK)
    ld.rectangle((S(210), S(260), S(213), S(263)), fill=(255, 252, 236))

    bg.paste(layer, (0, 0), mask)
    out = finalize(bg, W, H, colors=56)
    out.save(OUT_FLOW / "ep03_shot5_brain_eye_plate.png", format="PNG")
    shutil.copy2(OUT_FLOW / "ep03_shot5_brain_eye_plate.png", OUT_PUB / "ep03_shot5_brain_eye_plate.png")
    print("OK ep03_shot5_brain_eye_plate.png", out.size)
    return out


def build_shot6_eye_plate() -> Image.Image:
    """270x480 clean stylized teal-amber eye close-up with MASKED sclera shadow & curved eyelid folds."""
    W, H = 270, 480
    SKIN_DK = (156, 102, 72)
    SKIN_MD = (196, 136, 96)
    SKIN_HI = (232, 174, 128)

    im = Image.new("RGB", (S(W), S(H)), SKIN_MD)
    d = ImageDraw.Draw(im)

    # Organic curved brow/cheek cel shading (NO horizontal stripes or sausage ovals!)
    d.ellipse((S(-36), S(-48), S(306), S(156)), fill=SKIN_DK)
    d.ellipse((S(-28), S(124), S(298), S(346)), fill=SKIN_MD)
    d.ellipse((S(-22), S(326), S(292), S(518)), fill=SKIN_DK)

    # Smooth almond eye polygon (centered at 135, 240)
    cx, cy = 135, 240
    eye_poly = spline_poly([
        ((18, 242), (62, 174), (208, 174), (252, 242)),
        ((252, 242), (208, 306), (62, 306), (18, 242)),
    ], n=22)

    eye_mask = Image.new("L", (S(W), S(H)), 0)
    ImageDraw.Draw(eye_mask).polygon(eye_poly, fill=255)

    # Paint sclera + upper lid shadow + iris strictly INSIDE eye_mask (zero cheek overflow!)
    eye_tex = Image.new("RGB", (S(W), S(H)), (240, 244, 250))
    ed = ImageDraw.Draw(eye_tex)
    ed.ellipse((S(8), S(150), S(262), S(234)), fill=(192, 202, 222))

    ed.ellipse((S(cx - 56), S(cy - 56), S(cx + 56), S(cy + 56)), fill=(20, 92, 114), outline=INK, width=S(6))
    ed.ellipse((S(cx - 48), S(cy - 48), S(cx + 48), S(cy + 48)), fill=(38, 152, 172))
    ed.ellipse((S(cx - 44), S(cy - 28), S(cx + 44), S(cy + 44)), fill=(58, 184, 198))
    for k in range(18):
        ang = (k / 18.0) * math.pi * 2
        col = (255, 198, 72) if k % 3 == 0 else (112, 226, 232) if k % 2 == 0 else (24, 112, 134)
        ed.line([(S(cx + math.cos(ang) * 20), S(cy + math.sin(ang) * 20)),
                 (S(cx + math.cos(ang) * 46), S(cy + math.sin(ang) * 46))], fill=col, width=S(3))
    ed.ellipse((S(cx - 30), S(cy - 30), S(cx + 30), S(cy + 30)), fill=(238, 166, 56))
    ed.ellipse((S(cx - 22), S(cy - 22), S(cx + 22), S(cy + 22)), fill=INK)
    ed.ellipse((S(cx - 28), S(cy - 32), S(cx - 9), S(cy - 13)), fill=(255, 252, 240))
    ed.ellipse((S(cx + 15), S(cy + 14), S(cx + 26), S(cy + 25)), fill=(214, 246, 255))

    im.paste(eye_tex, (0, 0), eye_mask)

    # Bold tapered upper eyelid lash & crisp crease fold strictly ABOVE sclera!
    upper_lash = cubic_pts((14, 242), (62, 168), (208, 168), (256, 242), n=28)
    d.line(upper_lash, fill=INK, width=S(10))
    d.line(cubic_pts((42, 192), (82, 154), (188, 154), (228, 192), n=22), fill=(116, 70, 50), width=S(3))
    d.line(cubic_pts((22, 246), (68, 306), (202, 306), (248, 246), n=28), fill=INK, width=S(5))
    d.line(cubic_pts((68, 316), (118, 326), (168, 325), (206, 314), n=16), fill=(142, 92, 66), width=S(2))

    # Tapered dark eyebrow matching Shot 1 character
    brow_poly = spline_poly([
        ((16, 150), (62, 126), (168, 124), (250, 144)),
        ((250, 144), (246, 156), (166, 144), (16, 162)),
        ((16, 162), (14, 156), (14, 152), (16, 150)),
    ], n=14)
    d.polygon(brow_poly, fill=(24, 26, 34), outline=INK, width=S(4))

    out = finalize(im, W, H, colors=48)
    out.save(OUT_FLOW / "ep03_shot6_eye_plate.png", format="PNG")
    shutil.copy2(OUT_FLOW / "ep03_shot6_eye_plate.png", OUT_PUB / "ep03_shot6_eye_plate.png")
    print("OK ep03_shot6_eye_plate.png", out.size)
    return out


def main() -> int:
    OUT_FLOW.mkdir(parents=True, exist_ok=True)
    OUT_PUB.mkdir(parents=True, exist_ok=True)
    build_shot2_body_plate()
    build_shot4_chest_bg()
    build_shot5_brain_eye_plate()
    build_shot6_eye_plate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
