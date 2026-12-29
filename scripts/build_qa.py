#!/usr/bin/env python3
"""Reusable QA sheet builder for Holy Elite Ball (v3.0 270x480 @ 24fps + legacy 180x320).

Modes:
  --mode sprites   : stitch cleaned sprites on #131D33
  --mode keyframes : stitch 8 stills into mandatory 4x2 grid (auto 2x for 270x480 -> 540x960, 3x for 180x320)
Use --from-mp4 <path> to extract the 8 frames directly from the final encoded MP4.
"""

from __future__ import annotations

import argparse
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
    expr = "+".join(f"eq(n\\,{f})" for f in sorted(frame_nums))
    pattern = str(out_dir / "_ex_%02d.png")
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
    for idx, f in enumerate(sorted(frame_nums), start=1):
        (out_dir / f"_ex_{idx:02d}.png").replace(out_dir / f"kf_{f:03d}.png")


def build_keyframe_qa(frames_dir: Path, frame_nums: list[int], out_path: Path, native_w: int, native_h: int) -> int:
    if len(frame_nums) < 8:
        print(f"WARN: expected 8 keyframes for 4x2 QA sheet, got {len(frame_nums)}")
    tw, th = 540, 960  # Uniform crisp 4x2 grid (2x for 270x480, 3x for 180x320)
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
        # Subtle outer safe-zone ticks: top 15%, bottom 76%, right 86%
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
    """Polarity-aware check: verify >=4.5:1 contrast inside caption band for BOTH dark & bright anime backdrops."""
    w, h = im.size
    sx0, sx1 = int(round(18 * w / 270)), int(round(224 * w / 270))
    sy0, sy1 = int(round(72 * h / 480)), int(round(140 * h / 480))
    crop = im.crop((sx0, sy0, sx1, sy1)).convert("RGB")
    pixels = crop.get_flattened_data() if hasattr(crop, "get_flattened_data") else crop.getdata()
    lums = sorted(0.2126 * (r / 255.0) + 0.7152 * (g / 255.0) + 0.0722 * (b / 255.0) for r, g, b in pixels)
    if not lums:
        return None
    # Background proxy = median luminance; check dark ink (p2) on brightBg OR bright glyph (p98) on darkBg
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
    """Save translucent IG UI overlay sheet (*_safe_qa.png) + return contrast warning strings."""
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

        # IG Reels excluded overlays (1080x1920 scaled /2 to 540x960)
        red_fill = (255, 77, 109, 78)
        draw.rectangle((x0, y0, x0 + tw, y0 + 110), fill=red_fill)             # top 0..220 px
        draw.rectangle((x0, y0 + 750, x0 + tw, y0 + th), fill=red_fill)       # bottom 1500..1920 px
        draw.rectangle((x0 + 465, y0 + 110, x0 + tw, y0 + 750), fill=red_fill)  # right 930..1080 px
        draw.rectangle((x0, y0 + 110, x0 + 32, y0 + 750), fill=red_fill)      # left 0..64 px
        # Safe caption band outline (native x:18..224, y:72..140 -> 2x: x:36..448, y:144..280)
        draw.rectangle((x0 + 36, y0 + 144, x0 + 448, y0 + 280), outline=(63, 232, 255, 220), width=3)
        # Impact FX ceiling line (native y=145 -> 2x: y=290)
        draw.line((x0 + 32, y0 + 290, x0 + 465, y0 + 290), fill=(255, 208, 67, 220), width=2)
        tag = f"S{idx + 1} f{fn:03d}" + (" !" if warn else "")
        draw.rectangle((x0 + 8, y0 + 8, x0 + 225, y0 + 38), fill=(*INK_COLOR, 225), outline=(255, 77, 109, 255) if warn else (*CYAN, 255), width=2)
        draw.text((x0 + 16, y0 + 13), tag, fill=(255, 208, 67, 255) if warn else (*CYAN, 255), font=f_lbl)

    safe_path = out_path.with_name(f"{out_path.stem}_safe_qa.png") if "_keyframe_qa" not in out_path.stem else out_path.with_name(out_path.stem.replace("_keyframe_qa", "_safe_qa") + ".png")
    safe_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(safe_path, format="PNG")
    print(f"OK  {safe_path} ({sheet.width}x{sheet.height}, {len(warns)} contrast warn(s))")
    return warns


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["sprites", "keyframes"], required=True)
    parser.add_argument("--ep", required=True)
    parser.add_argument("--sprite-dir", default="assets/sprites_clean/ep02_v3")
    parser.add_argument("--frames-dir", default="tmp/kf_v3")
    parser.add_argument("--from-mp4", default=None, help="Extract frames directly from final encoded MP4")
    parser.add_argument("--native", default="270x480", help="Native grid WxH (default v4.1: 270x480)")
    parser.add_argument("--frames", default="0,20,40,60,80,100,120,140")
    parser.add_argument("--out", default=None, help="Optional explicit output PNG path")
    args = parser.parse_args()

    out_path = Path(args.out) if args.out else (ROOT / "tmp" / f"{args.ep}_{'sprite' if args.mode == 'sprites' else 'keyframe'}_qa.png")
    if args.mode == "sprites":
        return build_sprite_qa(ROOT / args.sprite_dir, out_path)

    nw, nh = [int(x) for x in args.native.lower().split("x")]
    nums = [int(x.strip()) for x in args.frames.split(",") if x.strip()]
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
