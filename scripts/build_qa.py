#!/usr/bin/env python3
"""Reusable QA sheet builder for Holy Elite Ball (v4.3 270x480 @ 24fps + legacy 180x320).

Modes:
  --mode sprites     : stitch cleaned sprites on #131D33
  --mode keyframes   : stitch 8 stills into mandatory 4x2 grid + *_safe_qa.png
  --mode grid        : v4.3 landmark coordinate grid sheet (*_grid_qa.png) for exact
                       mouth/eye/organ (x, y) anchoring BEFORE setting callout/FX targets
  --mode props       : v4.3 side-by-side 0-cr Nano Banana Start/End plate continuity strip
                       with optional `prop_lock` hex swatches BEFORE spending Veo credits
  --mode transitions : v4.3 transition-edge frame strip around cut points (--cuts "24,48,72")
Use --from-mp4 <path> to extract frames directly from the final encoded MP4.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
ROOT = Path(__file__).resolve().parent.parent
INK_COLOR = (9, 12, 20)
BG_COLOR = (19, 29, 51)
CYAN = (0, 240, 255)
GOLD = (255, 215, 0)
WHITE = (226, 232, 240)
RED = (255, 77, 77)


def get_font(size: int) -> ImageFont.ImageFont:
    for name in ("Silkscreen-Bold.ttf", "PressStart2P-Regular.ttf"):
        fp = ROOT / "assets" / "fonts" / name
        if fp.exists():
            try:
                return ImageFont.truetype(str(fp), size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def build_sprite_qa(sprite_dir: Path, out_path: Path) -> int:
    pngs = sorted(p for p in sprite_dir.glob("*.png") if p.is_file())
    if not pngs:
        print(f"FAIL: no PNGs in {sprite_dir}")
        return 1
    cell_w, cell_h = 390, 410
    cols = 4
    rows = (len(pngs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell_w, rows * cell_h), INK_COLOR)
    draw = ImageDraw.Draw(sheet)
    f_lbl = get_font(12)

    for idx, p in enumerate(pngs):
        r, c = divmod(idx, cols)
        x0, y0 = c * cell_w, r * cell_h
        draw.rectangle((x0 + 4, y0 + 4, x0 + cell_w - 5, y0 + cell_h - 5), fill=BG_COLOR, outline=CYAN, width=2)
        im = Image.open(p).convert("RGBA")
        w, h = im.size
        scale = 1 if (w >= 160 and h >= 280) else max(1, min(6, min(340 // max(1, w), 320 // max(1, h))))
        scaled = im.resize((w * scale, h * scale), Image.Resampling.NEAREST)
        sheet.paste(scaled, (x0 + (cell_w - scaled.width) // 2, y0 + 22 + (330 - scaled.height) // 2), scaled)
        draw.text((x0 + 12, y0 + cell_h - 38), p.name, fill=GOLD, font=f_lbl)
        has_alpha = im.getchannel("A").getextrema()[0] < 255
        draw.text((x0 + 12, y0 + cell_h - 21), f"{w}x{h} ({scale}x) alpha={has_alpha}", fill=WHITE, font=f_lbl)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG")
    print(f"OK  {out_path} ({sheet.width}x{sheet.height}, {len(pngs)} sprites)")
    return 0


def extract_frames_from_mp4(mp4: Path, frame_nums: list[int], out_dir: Path, native_w: int, native_h: int) -> None:
    uniq_sorted = sorted(set(max(0, int(f)) for f in frame_nums))
    expr = "+".join(f"eq(n\\,{f})" for f in uniq_sorted)
    pattern = str(out_dir / "_ex_%03d.png")
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(mp4),
        "-vf", f"select='{expr}',scale={native_w}:{native_h}:flags=neighbor",
        "-fps_mode", "passthrough",
        pattern,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg frame extract failed: {res.stderr.strip()}")
    for idx, f in enumerate(uniq_sorted, start=1):
        src = out_dir / f"_ex_{idx:03d}.png"
        if src.exists():
            src.replace(out_dir / f"kf_{f:03d}.png")


def build_keyframe_qa(frames_dir: Path, frame_nums: list[int], out_path: Path, native_w: int, native_h: int) -> int:
    if len(frame_nums) < 8:
        print(f"WARN: expected 8 keyframes for 4x2 QA sheet, got {len(frame_nums)}")
    tw, th = 540, 960
    cols, rows = 4, 2
    sheet = Image.new("RGB", (cols * tw, rows * th), INK_COLOR)
    draw = ImageDraw.Draw(sheet)
    f_lbl = get_font(18)

    for idx, fn in enumerate(frame_nums[:8]):
        src = frames_dir / f"kf_{fn:03d}.png"
        if not src.exists():
            print(f"FAIL: missing keyframe {src}")
            return 1
        im = Image.open(src).convert("RGB")
        up = im.resize((tw, th), Image.Resampling.NEAREST)
        r, c = divmod(idx, cols)
        x0, y0 = c * tw, r * th
        sheet.paste(up, (x0, y0))

        draw.rectangle((x0 + 8, y0 + 8, x0 + 210, y0 + 38), fill=INK_COLOR, outline=CYAN, width=2)
        draw.text((x0 + 16, y0 + 13), f"S{idx + 1} f{fn:03d}", fill=CYAN, font=f_lbl)
        top_y, bot_y, rgt_x = int(th * 0.15), int(th * 0.76), int(tw * 0.86)
        for tx in (0, tw - 18):
            draw.line((x0 + tx, y0 + top_y, x0 + tx + 18, y0 + top_y), fill=RED, width=2)
            draw.line((x0 + tx, y0 + bot_y, x0 + tx + 18, y0 + bot_y), fill=RED, width=2)
        draw.line((x0 + rgt_x, y0, x0 + rgt_x, y0 + 18), fill=RED, width=2)
        draw.line((x0 + rgt_x, y0 + th - 18, x0 + rgt_x, y0 + th), fill=RED, width=2)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG")
    print(f"OK  {out_path} ({sheet.width}x{sheet.height}, {len(frame_nums[:8])} keyframes, native={native_w}x{native_h})")
    return 0


def _caption_contrast_warn(im: Image.Image, fn: int) -> str | None:
    w, h = im.size
    sx0, sx1 = int(round(18 * w / 270)), int(round(224 * w / 270))
    sy0, sy1 = int(round(72 * h / 480)), int(round(140 * h / 480))
    crop = im.crop((sx0, sy0, sx1, sy1)).convert("RGB")
    pixels = crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata()
    lums = sorted(0.2126 * (r / 255.0) + 0.7152 * (g / 255.0) + 0.0722 * (b / 255.0) for r, g, b in pixels)
    if not lums:
        return None
    bg = lums[len(lums) // 2]
    fg_dark = lums[int(len(lums) * 0.02)]
    fg_bright = lums[min(len(lums) - 1, int(len(lums) * 0.98))]
    r_dark = (max(fg_dark, bg) + 0.05) / (min(fg_dark, bg) + 0.05)
    r_bright = (max(fg_bright, bg) + 0.05) / (min(fg_bright, bg) + 0.05)
    ratio = r_dark if bg > 0.42 else r_bright
    fg_used = fg_dark if bg > 0.42 else fg_bright
    if ratio < 4.5:
        mode = "brightBg" if bg > 0.42 else "darkBg"
        return f"WARN: f{fn:03d} caption band [{mode}] contrast={ratio:.2f}:1 (bg_lum={bg:.2f}, fg_lum={fg_used:.2f}) — check polarity/scrim"
    return None


def build_safe_qa(frames_dir: Path, frame_nums: list[int], out_path: Path) -> list[str]:
    tw, th = 540, 960
    cols, rows = 4, 2
    sheet = Image.new("RGBA", (cols * tw, rows * th), (*INK_COLOR, 255))
    draw = ImageDraw.Draw(sheet, "RGBA")
    f_lbl = get_font(18)
    warns: list[str] = []

    for idx, fn in enumerate(frame_nums[:8]):
        src = frames_dir / f"kf_{fn:03d}.png"
        if not src.exists():
            continue
        im = Image.open(src).convert("RGB")
        warn = _caption_contrast_warn(im, fn)
        if warn:
            warns.append(warn)
            print(warn)
        up = im.resize((tw, th), Image.Resampling.NEAREST).convert("RGBA")
        r, c = divmod(idx, cols)
        x0, y0 = c * tw, r * th
        sheet.paste(up, (x0, y0))

        red_fill = (255, 77, 109, 78)
        draw.rectangle((x0, y0, x0 + tw, y0 + 110), fill=red_fill)             # top 0..220 px
        draw.rectangle((x0, y0 + 750, x0 + tw, y0 + th), fill=red_fill)       # bottom 1500..1920 px
        draw.rectangle((x0 + 465, y0 + 110, x0 + tw, y0 + 750), fill=red_fill)  # right 930..1080 px
        draw.rectangle((x0, y0 + 110, x0 + 32, y0 + 750), fill=red_fill)      # left 0..64 px
        # Safe overlay bounds (native x:18..224, y:65..365 -> 2x: x:36..448, y:130..730)
        draw.rectangle((x0 + 36, y0 + 130, x0 + 448, y0 + 730), outline=(92, 242, 176, 170), width=2)
        # Safe caption band outline (native x:18..224, y:72..140 -> 2x: x:36..448, y:144..280)
        draw.rectangle((x0 + 36, y0 + 144, x0 + 448, y0 + 280), outline=(63, 232, 255, 220), width=3)
        draw.line((x0 + 32, y0 + 290, x0 + 465, y0 + 290), fill=(255, 208, 67, 220), width=2)
        tag = f"S{idx + 1} f{fn:03d}" + (" !" if warn else "")
        draw.rectangle((x0 + 8, y0 + 8, x0 + 225, y0 + 38), fill=(*INK_COLOR, 225), outline=(255, 77, 109, 255) if warn else (*CYAN, 255), width=2)
        draw.text((x0 + 16, y0 + 13), tag, fill=(255, 208, 67, 255) if warn else (*CYAN, 255), font=f_lbl)

    safe_path = out_path.with_name(f"{out_path.stem}_safe_qa.png") if "_keyframe_qa" not in out_path.stem else out_path.with_name(out_path.stem.replace("_keyframe_qa", "_safe_qa") + ".png")
    safe_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(safe_path, format="PNG")
    print(f"OK  {safe_path} ({sheet.width}x{sheet.height}, {len(warns)} contrast warn(s))")
    return warns


def build_grid_qa(frames_dir: Path, frame_nums: list[int], out_path: Path, native_w: int, native_h: int) -> int:
    """v4.3 landmark coordinate grid (*_grid_qa.png) for exact mouth/eye/organ (x, y) anchoring."""
    scale = 2 if native_w == 270 else 3
    tw, th = native_w * scale, native_h * scale
    cols = min(4, max(1, len(frame_nums)))
    rows = (len(frame_nums) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * tw, rows * th), (*INK_COLOR, 255))
    draw = ImageDraw.Draw(sheet, "RGBA")
    f_lbl = get_font(16)
    f_tick = get_font(10)

    for idx, fn in enumerate(frame_nums):
        src = frames_dir / f"kf_{fn:03d}.png"
        if not src.exists():
            print(f"FAIL: missing grid frame {src}")
            return 1
        up = Image.open(src).convert("RGB").resize((tw, th), Image.Resampling.NEAREST).convert("RGBA")
        r, c = divmod(idx, cols)
        x0, y0 = c * tw, r * th
        sheet.paste(up, (x0, y0))

        # Minor 20px & major 40px native grid lines with exact native coordinate labels
        for gx in range(0, native_w + 1, 20):
            sx = x0 + gx * scale
            major = (gx % 40 == 0)
            col = (63, 232, 255, 165) if major else (255, 255, 255, 65)
            draw.line((sx, y0, sx, y0 + th), fill=col, width=1)
            if major and gx < native_w:
                draw.rectangle((sx + 1, y0 + 2, sx + 26, y0 + 14), fill=(*INK_COLOR, 210))
                draw.text((sx + 2, y0 + 3), str(gx), fill=(63, 232, 255, 255), font=f_tick)
        for gy in range(0, native_h + 1, 20):
            sy = y0 + gy * scale
            major = (gy % 40 == 0)
            col = (255, 208, 67, 165) if major else (255, 255, 255, 65)
            draw.line((x0, sy, x0 + tw, sy), fill=col, width=1)
            if major and 0 < gy < native_h:
                draw.rectangle((x0 + 2, sy + 1, x0 + 28, sy + 13), fill=(*INK_COLOR, 210))
                draw.text((x0 + 3, sy + 2), str(gy), fill=(255, 208, 67, 255), font=f_tick)
        draw.rectangle((x0 + 6, y0 + th - 30, x0 + 130, y0 + th - 6), fill=(*INK_COLOR, 230), outline=(*CYAN, 255), width=2)
        draw.text((x0 + 12, y0 + th - 26), f"f{fn:03d} ({native_w}x{native_h})", fill=CYAN, font=f_lbl)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out_path, format="PNG")
    print(f"OK  GRID_QA: {out_path} ({sheet.width}x{sheet.height}, {len(frame_nums)} frame(s))")
    return 0


def build_props_qa(plates_dir: Path, out_path: Path, prop_lock_json: Path | None = None) -> int:
    """v4.3 side-by-side 0-cr Nano Banana Start/End prop-continuity strip BEFORE spending Veo credits."""
    imgs = sorted(p for p in plates_dir.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"))
    if not imgs:
        print(f"FAIL: no plate images in {plates_dir}")
        return 1
    tw, th = 270, 480
    cols = min(6, len(imgs))
    rows = (len(imgs) + cols - 1) // cols
    swatch_h = 0
    outfit_note = ""
    swatches: list[tuple[str, str]] = []
    if prop_lock_json and prop_lock_json.is_file():
        data = json.loads(prop_lock_json.read_text(encoding="utf-8"))
        ol = data.get("outfit_lock")
        if isinstance(ol, dict):
            outfit_note = f"OUTFIT_LOCK: {str(ol.get('preset', ol.get('name', '')))[:24]} | {str(ol.get('summary', ol.get('colors', '')))[:58]}"
        elif isinstance(ol, str) and ol.strip():
            outfit_note = f"OUTFIT_LOCK: {ol.strip()[:80]}"
        pl = data.get("prop_lock", data)
        if isinstance(pl, dict):
            for k, v in pl.items():
                if isinstance(v, str) and v.startswith("#") and len(v) == 7:
                    swatches.append((k, v))
                elif isinstance(v, dict):
                    for sk, sv in v.items():
                        if isinstance(sv, str) and sv.startswith("#") and len(sv) == 7:
                            swatches.append((f"{k}.{sk}", sv))
    if swatches or outfit_note:
        swatch_h = (58 if swatches else 0) + (28 if outfit_note else 0)

    sheet = Image.new("RGB", (cols * tw, rows * (th + 30) + swatch_h), INK_COLOR)
    draw = ImageDraw.Draw(sheet)
    f_lbl = get_font(12)

    if outfit_note:
        draw.rectangle((0, 0, sheet.width, 26), fill=BG_COLOR, outline=GOLD, width=1)
        draw.text((12, 7), outfit_note, fill=GOLD, font=f_lbl)

    if swatches:
        sy = 28 if outfit_note else 0
        sx = 12
        for name, hx in swatches[:8]:
            rgb = tuple(int(hx[i : i + 2], 16) for i in (1, 3, 5))
            draw.rectangle((sx, sy + 10, sx + 34, sy + 44), fill=rgb, outline=WHITE, width=2)
            draw.text((sx + 40, sy + 14), name[:14], fill=GOLD, font=f_lbl)
            draw.text((sx + 40, sy + 28), hx, fill=WHITE, font=f_lbl)
            sx += 196

    for idx, p in enumerate(imgs):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.NEAREST)
        r, c = divmod(idx, cols)
        x0, y0 = c * tw, swatch_h + r * (th + 30)
        sheet.paste(im, (x0, y0))
        draw.rectangle((x0, y0 + th, x0 + tw, y0 + th + 29), fill=BG_COLOR, outline=CYAN, width=1)
        draw.text((x0 + 6, y0 + th + 8), p.name[:24], fill=GOLD, font=f_lbl)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG")
    print(f"OK  PROPS_QA: {out_path} ({sheet.width}x{sheet.height}, {len(imgs)} plate(s), {len(swatches)} swatch(es))")
    return 0


def build_transitions_qa(frames_dir: Path, cuts: list[int], out_path: Path, native_w: int, native_h: int) -> int:
    """v4.3 transition-edge strip showing [cut-1, cut, cut+1, cut+2, cut+3] per row."""
    offsets = [-1, 0, 1, 2, 3]
    tw, th = native_w, native_h
    sheet = Image.new("RGB", (len(offsets) * tw, max(1, len(cuts)) * (th + 26)), INK_COLOR)
    draw = ImageDraw.Draw(sheet)
    f_lbl = get_font(12)

    for row_idx, cut in enumerate(cuts):
        for col_idx, off in enumerate(offsets):
            fn = max(0, cut + off)
            src = frames_dir / f"kf_{fn:03d}.png"
            x0, y0 = col_idx * tw, row_idx * (th + 26)
            if src.exists():
                im = Image.open(src).convert("RGB").resize((tw, th), Image.Resampling.NEAREST)
                sheet.paste(im, (x0, y0))
            draw.rectangle((x0, y0 + th, x0 + tw, y0 + th + 25), fill=BG_COLOR, outline=CYAN if off == 0 else WHITE, width=1)
            tag = f"CUT {cut} f{fn:03d} ({off:+d})"
            draw.text((x0 + 6, y0 + th + 6), tag, fill=GOLD if off == 0 else CYAN, font=f_lbl)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, format="PNG")
    print(f"OK  TRANSITIONS_QA: {out_path} ({sheet.width}x{sheet.height}, {len(cuts)} cut(s))")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["sprites", "keyframes", "grid", "props", "transitions"], required=True)
    parser.add_argument("--ep", required=True)
    parser.add_argument("--sprite-dir", default="assets/sprites_clean/ep02_v3")
    parser.add_argument("--frames-dir", default="tmp/kf_v3")
    parser.add_argument("--plates-dir", default=None, help="Directory of 0-cr Nano Banana Start/End plates for --mode props")
    parser.add_argument("--prop-lock", default=None, help="Optional script.json path to render prop_lock hex swatches")
    parser.add_argument("--from-mp4", default=None, help="Extract frames directly from final encoded MP4")
    parser.add_argument("--native", default="270x480", help="Native grid WxH (default v4.3: 270x480)")
    parser.add_argument("--frames", default="0,20,40,60,80,100,120,140")
    parser.add_argument("--cuts", default="24,48,72", help="Comma-separated cut frame indices for --mode transitions")
    parser.add_argument("--out", default=None, help="Optional explicit output PNG path")
    args = parser.parse_args()

    suffix_map = {
        "sprites": "sprite_qa.png",
        "keyframes": "keyframe_qa.png",
        "grid": "grid_qa.png",
        "props": "props_qa.png",
        "transitions": "transitions_qa.png",
    }
    out_path = Path(args.out) if args.out else (ROOT / "tmp" / f"{args.ep}_{suffix_map[args.mode]}")

    if args.mode == "sprites":
        return build_sprite_qa(ROOT / args.sprite_dir, out_path)
    if args.mode == "props":
        pdir = Path(args.plates_dir) if args.plates_dir else (ROOT / args.frames_dir)
        pl = Path(args.prop_lock) if args.prop_lock else None
        return build_props_qa(pdir, out_path, prop_lock_json=pl)

    nw, nh = [int(x) for x in args.native.lower().split("x")]
    if args.mode == "transitions":
        cuts = [int(x.strip()) for x in args.cuts.split(",") if x.strip()]
        nums = sorted({max(0, c + off) for c in cuts for off in (-1, 0, 1, 2, 3)})
        if args.from_mp4:
            with tempfile.TemporaryDirectory(prefix="trmp4_") as td:
                extract_frames_from_mp4(Path(args.from_mp4), nums, Path(td), nw, nh)
                return build_transitions_qa(Path(td), cuts, out_path, nw, nh)
        return build_transitions_qa(ROOT / args.frames_dir, cuts, out_path, nw, nh)

    nums = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
    if args.mode == "grid":
        if args.from_mp4:
            with tempfile.TemporaryDirectory(prefix="grmp4_") as td:
                extract_frames_from_mp4(Path(args.from_mp4), nums, Path(td), nw, nh)
                return build_grid_qa(Path(td), nums, out_path, nw, nh)
        return build_grid_qa(ROOT / args.frames_dir, nums, out_path, nw, nh)

    if args.from_mp4:
        with tempfile.TemporaryDirectory(prefix="qamp4_") as td:
            extract_frames_from_mp4(Path(args.from_mp4), nums, Path(td), nw, nh)
            rc = build_keyframe_qa(Path(td), nums, out_path, nw, nh)
            if rc == 0:
                build_safe_qa(Path(td), nums, out_path)
            return rc
    rc = build_keyframe_qa(ROOT / args.frames_dir, nums, out_path, nw, nh)
    if rc == 0:
        build_safe_qa(ROOT / args.frames_dir, nums, out_path)
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
