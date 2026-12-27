#!/usr/bin/env python3
"""Build crisp 270x480 (64-color) 16-bit SNES plates for Ep 04 Shots 4 & 5.

- Shot 4 (ep04_shot4_vagus_heart_plate.png): Real Nano Banana non-symmetrical brain
  gyri (from ep03_shot5_brain_eye_plate_v2.png) seated cleanly above a 4x-supersampled
  side-profile neck & chest ribcage cutaway with ONE thick golden-amber curving vagus
  nerve cable, a retro red-and-brass mechanical brake lever switch, and a detailed
  16-bit crimson-plum heart. Upper third (y < 156) stays empty dark #090C14 navy.
- Shot 5A (ep04_shot5_jay_dizzy.png): Pixel-exact character edit of Jay from cleaned
  Shot 1 Frame 0 (same cornrows, eyebrow slit, earrings, chains, puffer jacket, tiles,
  amber bulb), transformed into startled woozy vagus-shock expression with cooler pale
  flush, wide dizzy eyes, stunned gasp mouth showing icy grillz, sweat beads, and
  subtle indigo corner dim.
- Shot 5B (ep04_shot5_jay_chill.png): Quantized 270x480 (64c) plate from Nano Banana
  shot5_jay_chill_raw.png.
"""

from __future__ import annotations

import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT_PIXEL = ROOT / "assets" / "flow_pixel"
OUT_PUB = ROOT / "engine" / "public" / "ep04"
RAW_PLATES = ROOT / "tmp" / "ep04_plates"
SS = 4

INK = (9, 12, 20)
NAVY = (9, 12, 20)


def S(v: float) -> int:
    return int(round(v * SS))


def cubic_pts(p0, p1, p2, p3, n: int = 36) -> list[tuple[int, int]]:
    out = []
    for i in range(n + 1):
        u = i / n
        m = 1.0 - u
        x = m**3 * p0[0] + 3 * m**2 * u * p1[0] + 3 * m * u**2 * p2[0] + u**3 * p3[0]
        y = m**3 * p0[1] + 3 * m**2 * u * p1[1] + 3 * m * u**2 * p2[1] + u**3 * p3[1]
        out.append((S(x), S(y)))
    return out


def spline_poly(segments: list[tuple], n: int = 16) -> list[tuple[int, int]]:
    pts: list[tuple[int, int]] = []
    for seg in segments:
        pts.extend(cubic_pts(seg[0], seg[1], seg[2], seg[3], n=n)[:-1])
    return pts


def quantize_64(img: Image.Image, colors: int = 64) -> Image.Image:
    rgb = img.convert("RGB")
    q = rgb.quantize(colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    return q.convert("RGB")


def build_shot4_vagus_heart() -> Image.Image:
    """270x480 side-profile head/brain (Nano Banana asymmetric) + neck + vagus brake + heart."""
    W, H = 270, 480
    base = Image.new("RGB", (S(W), S(H)), NAVY)
    bd = ImageDraw.Draw(base)

    # Subtle ambient slate-navy glow ONLY in lower two-thirds behind anatomy (keep upper third solid #090C14!)
    glow_layer = Image.new("RGB", (S(W), S(H)), NAVY)
    gd = ImageDraw.Draw(glow_layer)
    gd.ellipse((S(20), S(190), S(252), S(490)), fill=(13, 18, 34))
    gd.ellipse((S(62), S(245), S(226), S(476)), fill=(17, 23, 44))
    # Tiny crisp stars ONLY in lower half behind contour
    for sx, sy, col in (
        (24, 210, (52, 62, 102)), (242, 232, (64, 76, 122)),
        (16, 360, (44, 54, 90)), (250, 326, (58, 70, 114)),
        (238, 440, (48, 58, 96)), (28, 452, (42, 52, 88)),
    ):
        gd.rectangle((S(sx), S(sy), S(sx + 1), S(sy + 1)), fill=col)
    base.paste(glow_layer, (0, S(160)))
    # Actually copy only below y=160 so upper third is 100% pure #090C14
    base.paste(Image.new("RGB", (S(W), S(160)), NAVY), (0, 0))
    bd = ImageDraw.Draw(base)

    # --- 1. Lower torso / chest / back / neck cutaway silhouette (facing right) ---
    SKIN_SH = (26, 33, 56)
    SKIN_MD = (38, 48, 80)
    SKIN_HI = (66, 80, 124)
    CAVITY = (16, 20, 38)

    torso_poly = spline_poly([
        # Back of neck descending down spine/upper back
        ((58, 304), (50, 336), (36, 362), (24, 396)),
        ((24, 396), (14, 428), (12, 458), (12, 488)),
        # Bottom edge across chest
        ((12, 488), (100, 488), (176, 488), (222, 488)),
        # Front sternum / ribcage curving up from chest bottom toward neck
        ((222, 488), (224, 446), (220, 404), (206, 376)),
        ((206, 376), (190, 348), (154, 336), (142, 322)),
        ((142, 322), (138, 314), (140, 302), (146, 294)),
        ((146, 294), (110, 294), (80, 294), (58, 304)),
    ], n=14)

    bd.polygon(torso_poly, fill=INK, outline=INK, width=S(8))
    torso_mask = Image.new("L", (S(W), S(H)), 0)
    ImageDraw.Draw(torso_mask).polygon(torso_poly, fill=255)

    tlayer = Image.new("RGB", (S(W), S(H)), SKIN_MD)
    td = ImageDraw.Draw(tlayer)
    # Rear shadow band
    td.polygon(
        [(S(0), S(290)), (S(102), S(290)), (S(86), S(488)), (S(0), S(488))],
        fill=SKIN_SH,
    )
    # Subtle chest inner thoracic cavity cutout
    cav_poly = spline_poly([
        ((88, 346), (134, 340), (194, 360), (204, 406)),
        ((204, 406), (210, 444), (204, 476), (196, 488)),
        ((196, 488), (130, 488), (94, 488), (74, 488)),
        ((74, 488), (68, 434), (72, 382), (88, 346)),
    ], n=12)
    td.polygon(cav_poly, fill=CAVITY, outline=INK, width=S(4))

    # Cervical/thoracic spine vertebrae descending along left back side (aligned to head crop brainstem ~x=98)
    spine_pts = cubic_pts((98, 286), (86, 336), (68, 404), (58, 486), n=24)
    td.line(spine_pts, fill=INK, width=S(13))
    td.line(spine_pts, fill=(84, 92, 134), width=S(7))
    td.line([(x + S(1), y) for x, y in spine_pts], fill=(138, 146, 192), width=S(2))
    for k in range(8):
        u = k / 7.5
        vx = int(round((1 - u) ** 2 * 96 + 2 * (1 - u) * u * 78 + u**2 * 58))
        vy = int(round(308 + u * 162))
        td.rounded_rectangle(
            (S(vx - 11), S(vy - 6), S(vx + 7), S(vy + 6)),
            radius=S(2),
            fill=(96, 102, 142),
            outline=INK,
            width=S(2),
        )
        td.rectangle((S(vx - 8), S(vy - 4), S(vx + 4), S(vy - 2)), fill=(142, 150, 194))

    # Curved open bone rib arcs framing the thoracic cavity behind heart
    rib_specs = [
        ((74, 368), (126, 362), (176, 372), (196, 388)),
        ((70, 392), (128, 386), (186, 396), (206, 412)),
        ((68, 418), (128, 412), (188, 422), (208, 438)),
        ((68, 444), (126, 438), (182, 448), (202, 464)),
    ]
    for p0, p1, p2, p3 in rib_specs:
        rp = cubic_pts(p0, p1, p2, p3, n=18)
        td.line(rp, fill=INK, width=S(10))
        td.line(rp, fill=(68, 76, 118), width=S(5))
        td.line([(x, y - S(1)) for x, y in rp], fill=(108, 118, 166), width=S(1))

    # Subtle front chest cel rim highlight
    front_rim = cubic_pts((206, 378), (218, 404), (222, 444), (220, 484), n=16)
    td.line(front_rim, fill=SKIN_HI, width=S(3))

    base.paste(tlayer, (0, 0), torso_mask)

    # --- 2. Paste real Nano Banana non-symmetrical head + brain gyri from ep03_shot5_brain_eye_plate_v2.png ---
    brain_src = Image.open(OUT_PIXEL / "ep03_shot5_brain_eye_plate_v2.png").convert("RGB")
    # Crop head + brain + cerebellum + jaw + upper neck (x: 10..260, y: 168..432 -> 250x264)
    crop = brain_src.crop((10, 168, 260, 432))
    # Remove dark navy background smoothly via simple color-key mask (keep skull outline!)
    carr = np.asarray(crop)
    # Flood-fill from outer corners to find background (pure dark #090C14..#121A2E)
    lum = 0.299 * carr[:, :, 0] + 0.587 * carr[:, :, 1] + 0.114 * carr[:, :, 2]
    is_bg_cand = (lum < 28) & (carr[:, :, 2] < 48)
    # Keep pixels that are connected to image border (top/left/right)
    h_c, w_c = is_bg_cand.shape
    mask_bg = np.zeros((h_c, w_c), dtype=bool)
    stack = []
    for x in range(w_c):
        if is_bg_cand[0, x]:
            stack.append((0, x))
        if x < 45 or x > w_c - 30:
            if is_bg_cand[h_c - 1, x]:
                stack.append((h_c - 1, x))
    for y in range(h_c):
        if is_bg_cand[y, 0]:
            stack.append((y, 0))
        if is_bg_cand[y, w_c - 1]:
            stack.append((y, w_c - 1))
    while stack:
        yy, xx = stack.pop()
        if mask_bg[yy, xx]:
            continue
        mask_bg[yy, xx] = True
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = yy + dy, xx + dx
            if 0 <= ny < h_c and 0 <= nx < w_c and not mask_bg[ny, nx] and is_bg_cand[ny, nx]:
                stack.append((ny, nx))

    alpha = (~mask_bg).astype(np.uint8) * 255
    # Also softly trim bottom edge of neck into clean fade so it melds seamlessly into our torso cutaway
    for y in range(h_c - 18, h_c):
        if y >= h_c - 6:
            alpha[y, :] = 0
    head_rgba = Image.fromarray(np.dstack([carr, alpha]), mode="RGBA")
    # Scale head cleanly to fit lower two-thirds (top of skull ~y=158, jaw ~y=302)
    tw, th = 160, 169
    head_sm = head_rgba.resize((tw, th), Image.Resampling.NEAREST)
    head_hi = head_sm.resize((S(tw), S(th)), Image.Resampling.NEAREST)
    base.paste(head_hi, (S(40), S(150)), head_hi)

    # Refresh draw handle on full canvas for crisp foreground heart + vagus cable + brake switch!
    d = ImageDraw.Draw(base)

    # --- 3. Detailed stylized 16-bit crimson-plum anatomical HEART inside lower ribcage ---
    # Center roughly at (154, 422)
    # Great vessels stubs (dark red/blue ascending aorta & vena cava peeking above heart)
    ao_pts = cubic_pts((148, 392), (144, 370), (156, 360), (170, 366), n=12)
    d.line(ao_pts, fill=INK, width=S(14))
    d.line(ao_pts, fill=(154, 36, 58), width=S(8))
    d.line([(x, y - S(1)) for x, y in ao_pts], fill=(214, 72, 92), width=S(2))

    vc_pts = cubic_pts((136, 396), (132, 378), (126, 370), (122, 364), n=10)
    d.line(vc_pts, fill=INK, width=S(11))
    d.line(vc_pts, fill=(52, 82, 134), width=S(6))

    heart_poly = spline_poly([
        # Base top-left atrium
        ((126, 404), (120, 386), (142, 378), (154, 392)),
        # Right upper chamber shoulder
        ((154, 392), (168, 378), (188, 388), (188, 408)),
        # Right ventricular sweeping outer wall down to apex
        ((188, 408), (188, 428), (172, 448), (152, 456)),
        # Apex pointing slightly left-down -> left ventricular wall up
        ((152, 456), (136, 448), (126, 428), (126, 404)),
    ], n=14)
    d.polygon(heart_poly, fill=INK, outline=INK, width=S(7))
    h_mask = Image.new("L", (S(W), S(H)), 0)
    ImageDraw.Draw(h_mask).polygon(heart_poly, fill=255)

    hl = Image.new("RGB", (S(W), S(H)), (168, 38, 66))
    hd = ImageDraw.Draw(hl)
    # Deep plum shadow right/bottom
    hd.ellipse((S(142), S(396), S(202), S(466)), fill=(110, 22, 48))
    # Bright crimson muscular midtone
    hd.ellipse((S(126), S(382), S(178), S(440)), fill=(196, 48, 76))
    # Hot cel highlight top-left ventricle
    hd.ellipse((S(134), S(392), S(156), S(416)), fill=(238, 108, 118))
    hd.ellipse((S(138), S(396), S(148), S(406)), fill=(255, 198, 194))
    # Diagonal coronary vessel across front of heart
    cor1 = cubic_pts((150, 392), (156, 410), (162, 426), (154, 448), n=12)
    hd.line(cor1, fill=(76, 16, 36), width=S(4))
    hd.line(cor1, fill=(242, 134, 128), width=S(1))
    cor2 = cubic_pts((156, 414), (168, 418), (176, 424), (182, 434), n=10)
    hd.line(cor2, fill=(76, 16, 36), width=S(3))
    base.paste(hl, (0, 0), h_mask)

    # Subtle outer heart crisp rim
    d.line(heart_poly + [heart_poly[0]], fill=INK, width=S(3))

    # --- 4. Thick golden-amber curving VAGUS NERVE cable (brainstem -> brake switch -> heart) ---
    # Exact path mirrored in Ep04ToiletSyncope.tsx NeuralPulseOverlay!
    vagus_top = cubic_pts((105, 258), (104, 290), (124, 306), (130, 336), n=24)
    vagus_bot = cubic_pts((130, 358), (132, 376), (144, 388), (154, 404), n=20)
    vagus_all = vagus_top + vagus_bot

    d.line(vagus_all, fill=INK, width=S(11))
    d.line(vagus_all, fill=(148, 86, 18), width=S(7))
    d.line(vagus_all, fill=(246, 174, 44), width=S(4))
    d.line([(x - S(1), y) for x, y in vagus_all], fill=(255, 232, 118), width=S(1))

    # Brass plug socket where vagus cable connects into the top of the heart
    d.rounded_rectangle((S(146), S(396), S(162), S(409)), radius=S(2), fill=INK, outline=INK, width=S(2))
    d.rounded_rectangle((S(148), S(398), S(160), S(407)), radius=S(1), fill=(196, 138, 42))
    d.rectangle((S(150), S(399), S(158), S(402)), fill=(252, 214, 108))

    # --- 5. Retro 16-bit mechanical RED-AND-BRASS BRAKE LEVER SWITCH mounted on vagus cable ---
    # Centered around (130, 347), crisp readable silhouette, ZERO text!
    bx0, by0, bx1, by1 = 112, 334, 152, 360
    # Brass mounting housing with rivets
    d.rounded_rectangle((S(bx0), S(by0), S(bx1), S(by1)), radius=S(3), fill=INK, outline=INK, width=S(4))
    d.rounded_rectangle((S(bx0 + 1), S(by0 + 1), S(bx1 - 1), S(by1 - 1)), radius=S(2), fill=(182, 128, 38))
    d.rectangle((S(bx0 + 3), S(by0 + 2), S(bx1 - 3), S(by0 + 5)), fill=(244, 206, 98))
    d.rectangle((S(bx0 + 3), S(by1 - 5), S(bx1 - 3), S(by1 - 2)), fill=(116, 74, 20))
    # Corner brass rivets
    for rx, ry in ((bx0 + 4, by0 + 4), (bx1 - 4, by0 + 4), (bx0 + 4, by1 - 4), (bx1 - 4, by1 - 4)):
        d.ellipse((S(rx - 1.4), S(ry - 1.4), S(rx + 1.4), S(ry + 1.4)), fill=INK)
        d.rectangle((S(rx - 0.8), S(ry - 0.8), S(rx + 0.5), S(ry + 0.5)), fill=(255, 232, 138))
    # Dark vertical mechanical gate slot
    d.rectangle((S(125), S(338), S(137), S(356)), fill=(18, 22, 36), outline=INK, width=S(2))
    # Steel lever arm pulled DOWN/RIGHT + big bright red cylindrical brake handle knob!
    d.line([(S(131), S(347)), (S(160), S(335))], fill=INK, width=S(8))
    d.line([(S(131), S(347)), (S(160), S(335))], fill=(188, 200, 220), width=S(4))
    # Red brake knob
    d.ellipse((S(156), S(325), S(176), S(345)), fill=INK, outline=INK, width=S(3))
    d.ellipse((S(158), S(327), S(174), S(343)), fill=(224, 42, 62))
    d.ellipse((S(161), S(329), S(168), S(335)), fill=(255, 148, 148))
    # Tiny glowing status indicator dot on left of box (amber/red brake engaged)
    d.ellipse((S(117), S(343), S(123), S(349)), fill=INK)
    d.ellipse((S(118), S(344), S(122), S(348)), fill=(255, 74, 74))

    # Downsample crisp NEAREST to 270x480 and lock 64-color palette
    out = quantize_64(base.resize((W, H), Image.Resampling.NEAREST), colors=64)
    # Force pure upper-third #090C14 sky uniformity
    px = np.asarray(out).copy()
    px[:148, :, :] = [9, 12, 20]
    out = Image.fromarray(px, mode="RGB")

    OUT_PIXEL.mkdir(parents=True, exist_ok=True)
    OUT_PUB.mkdir(parents=True, exist_ok=True)
    out.save(OUT_PIXEL / "ep04_shot4_vagus_heart_plate.png", format="PNG")
    out.save(OUT_PUB / "ep04_shot4_vagus_heart_plate.png", format="PNG")
    print(f"OK ep04_shot4_vagus_heart_plate.png {out.size}")
    return out


def build_shot5_jay_dizzy() -> Image.Image:
    """Clean seamless pixel-exact edit of chill Jay base -> startled dizzy vagus-hit face."""
    W, H = 270, 480
    # Start from the clean smooth un-wrinkled chill base (zero double sweat, zero angry frown seams!)
    chill_src = RAW_PLATES / "shot5_jay_chill_raw.png"
    base_hi = Image.open(chill_src).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)

    # Sample exact smooth flat cheek/forehead skin RGB before tinting
    b_arr = np.asarray(base_hi).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W]
    # Smooth soft skin-only cool pale vagus-shock shift (uniform, ZERO blotches!)
    face_oval = (((xx - 135) / 42.0) ** 2 + ((yy - 242) / 52.0) ** 2) <= 1.0
    r, g, b = b_arr[:, :, 0], b_arr[:, :, 1], b_arr[:, :, 2]
    skin_mask = face_oval & (r > 95) & (r > g * 1.15) & (g > b * 1.08)
    # Soft pale cool-plum shock shift
    b_arr[skin_mask, 0] = np.clip(r[skin_mask] * 0.88 + 18, 0, 255)
    b_arr[skin_mask, 1] = np.clip(g[skin_mask] * 0.88 + 16, 0, 255)
    b_arr[skin_mask, 2] = np.clip(b[skin_mask] * 0.92 + 30, 0, 255)

    # Subtle deep-indigo Bayer corner vignette (vagus dimming)
    dist = np.hypot((xx - 135.0) / 140.0, (yy - 240.0) / 248.0)
    vig = np.clip((dist - 0.72) / 0.55, 0.0, 1.0)
    bayer = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], dtype=np.float32) / 16.0
    bt = bayer[yy & 3, xx & 3]
    vig_mask = vig > bt * 0.95 + 0.14
    b_arr[vig_mask] = b_arr[vig_mask] * 0.34 + np.array([10, 14, 34]) * 0.66
    face_clean = Image.fromarray(np.clip(b_arr, 0, 255).astype(np.uint8), mode="RGB")

    # Sample exact flat forehead/cheek & chin tones directly from tinted image so patches are INVISIBLE!
    f_arr = np.asarray(face_clean)
    def sample_median(x0: int, y0: int, x1: int, y1: int) -> tuple[int, int, int]:
        patch = f_arr[y0:y1, x0:x1].reshape(-1, 3)
        med = np.median(patch, axis=0)
        return (int(med[0]), int(med[1]), int(med[2]))

    SKIN_TOP = sample_median(120, 206, 150, 218)   # Exact lower forehead tone
    SKIN_EYE = sample_median(108, 245, 124, 254)   # Cheek/under-eye tone
    SKIN_MTH = sample_median(110, 254, 124, 264)   # Brighter flat lower cheek matching mouth surroundings!
    SKIN_SH = tuple(max(0, c - 34) for c in SKIN_EYE)

    hi = face_clean.resize((S(W), S(H)), Image.Resampling.NEAREST)
    d = ImageDraw.Draw(hi)

    # Seamlessly blend out closed chill eyes & smirk using organic curved face-matched patches!
    # Left & right brow/eye regions (exact forehead/midface skin match — zero box seam!)
    d.ellipse((S(98), S(214), S(130), S(250)), fill=SKIN_TOP)
    d.ellipse((S(140), S(214), S(172), S(250)), fill=SKIN_TOP)
    # Soft mid-cheek feather under eyes
    d.ellipse((S(100), S(238), S(129), S(252)), fill=SKIN_EYE)
    d.ellipse((S(141), S(238), S(170), S(252)), fill=SKIN_EYE)
    # Soft oval mouth erase over chill smirk (slightly narrower vertically so jaw contour stays crisp!)
    d.ellipse((S(112), S(264), S(158), S(286)), fill=SKIN_MTH)
    # Subtle soft lower chin shade line
    d.arc((S(118), S(284), S(152), S(296)), 20, 160, fill=SKIN_SH, width=S(2))

    # High raised worried/shocked eyebrows (inner corners lifted high, crisp #090C14 pixel stroke!)
    d.line(cubic_pts((102, 224), (109, 218), (119, 216), (127, 218), n=10), fill=INK, width=S(4))
    # Right brow with Jay's signature left eyebrow slit gap!
    d.line(cubic_pts((142, 218), (149, 216), (156, 218), (159, 220), n=8), fill=INK, width=S(4))
    d.line(cubic_pts((162, 222), (165, 223), (167, 224), (168, 225), n=4), fill=INK, width=S(4))

    # Hilarious wide startled woozy eyes (uneven pupils = comedic vagus brake shock!)
    for (cx, cy, rx, ry, px_off, py_off, pr) in (
        (114, 236, 11.0, 8.2, -2.0, -1.6, 2.3),
        (155, 236, 12.0, 9.2, 2.3, 1.8, 2.8),
    ):
        d.ellipse((S(cx - rx), S(cy - ry), S(cx + rx), S(cy + ry)), fill=(238, 246, 252), outline=INK, width=S(3))
        d.arc((S(cx - rx), S(cy - ry + 2), S(cx + rx), S(cy + ry + 3)), 18, 162, fill=SKIN_SH, width=S(2))
        d.ellipse(
            (S(cx + px_off - pr), S(cy + py_off - pr), S(cx + px_off + pr), S(cy + py_off + pr)),
            fill=INK,
        )
        d.rectangle((S(cx + px_off - pr + 0.5), S(cy + py_off - pr + 0.5), S(cx + px_off - 0.5), S(cy + py_off - 0.5)), fill=(255, 255, 255))

    # Open stunned "O" gasp mouth with icy silver grillz bar peeking cleanly at top
    d.ellipse((S(120), S(266), S(150), S(286)), fill=INK)
    d.ellipse((S(122), S(268), S(148), S(284)), fill=(62, 18, 30))
    d.ellipse((S(126), S(278), S(144), S(284)), fill=(162, 58, 72))  # Tiny tongue highlight
    d.rounded_rectangle((S(124), S(268), S(146), S(273)), radius=S(1), fill=(218, 232, 246), outline=INK, width=S(1))
    for tx in (129, 135, 141):
        d.line([(S(tx), S(268)), (S(tx), S(273))], fill=(120, 136, 162), width=S(1))
    # Subtle soft lower lip arc
    d.arc((S(124), S(281), S(146), S(290)), 18, 162, fill=SKIN_SH, width=S(2))

    # Clean single set of cyan-white pixel sweat drops (NO doubles!)
    for sx, sy, sh in ((99, 206, 7), (168, 211, 8), (161, 198, 5)):
        d.ellipse((S(sx - 2), S(sy), S(sx + 2), S(sy + sh)), fill=(156, 234, 255), outline=INK, width=S(1))
        d.rectangle((S(sx - 1), S(sy + 1), S(sx), S(sy + 3)), fill=(255, 255, 255))

    # Crisp 16-bit dizzy swirls off the temples (cyan & warm amber)
    for (cx, cy, col) in ((74, 208, (112, 232, 255)), (196, 212, (255, 214, 88))):
        pts = []
        for k in range(28):
            ang = k * 0.45
            rad = 1.5 + k * 0.34
            pts.append((S(cx + math.cos(ang) * rad), S(cy + math.sin(ang) * rad * 0.85)))
        d.line(pts, fill=INK, width=S(4))
        d.line(pts, fill=col, width=S(2))

    # Cool silver chain crispness boost before 64c quantize
    out = quantize_64(hi.resize((W, H), Image.Resampling.NEAREST), colors=64)
    out.save(OUT_PIXEL / "ep04_shot5_jay_dizzy.png", format="PNG")
    out.save(OUT_PUB / "ep04_shot5_jay_dizzy.png", format="PNG")
    print(f"OK ep04_shot5_jay_dizzy.png {out.size}")
    return out


def build_shot5_jay_chill() -> Image.Image:
    """Quantize Nano Banana shot5_jay_chill_raw.png to 270x480 (64 colors, crisp silver chains)."""
    W, H = 270, 480
    src = RAW_PLATES / "shot5_jay_chill_raw.png"
    im = Image.open(src).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    # Clean matte black jacket + crisp warm bulb + silver highlight using FASTOCTREE (zero camo blotching!)
    q = im.quantize(colors=64, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE).convert("RGB")
    q.save(OUT_PIXEL / "ep04_shot5_jay_chill.png", format="PNG")
    q.save(OUT_PUB / "ep04_shot5_jay_chill.png", format="PNG")
    print(f"OK ep04_shot5_jay_chill.png {q.size}")
    return q


def main() -> int:
    OUT_PIXEL.mkdir(parents=True, exist_ok=True)
    OUT_PUB.mkdir(parents=True, exist_ok=True)
    build_shot4_vagus_heart()
    build_shot5_jay_dizzy()
    build_shot5_jay_chill()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
