#!/usr/bin/env python3
"""Local Pixel-Cinema Video Shader (v3.0): Google Flow raw MP4 -> 270x480 @ 24fps locked-palette pixel art.

Uses 2-pass FFmpeg palettegen (stats_mode=full) + paletteuse (dither=bayer:bayer_scale=2)
so the palette is locked across the entire shot with zero temporal flicker.
Optional --bloom adds soft highlight glow before palette lock to avoid harsh checkerboard artifacts.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )


def has_audio_stream(video_path: Path) -> bool:
    res = run_cmd([
        "ffprobe", "-v", "error", "-select_streams", "a:0",
        "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(video_path),
    ])
    return res.returncode == 0 and bool(res.stdout.strip())


def build_pre_filter(width: int, height: int, fps: int, bloom: bool) -> str:
    base = (
        f"fps={fps},"
        f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos,"
        f"crop={width}:{height}"
    )
    if not bloom:
        return f"{base},format=rgb24"
    # Soft highlight extraction + gentle additive screen glow before palette lock
    return (
        f"{base},format=rgb24,split=2[b0][hi0];"
        f"[hi0]colorlevels=rimin=0.68:gimin=0.68:bimin=0.68,"
        f"gblur=sigma=2.4:steps=2,"
        f"colorchannelmixer=rr=0.52:gg=0.52:bb=0.52[glow];"
        f"[b0][glow]blend=all_mode=screen:all_opacity=0.45,format=rgb24"
    )


def pixelize_video(
    input_path: Path,
    out_dir: Path,
    width: int = 270,
    height: int = 480,
    fps: int = 24,
    max_colors: int | None = None,
    bayer_scale: int = 2,
    bloom: bool = False,
    upscale: int = 4,
) -> tuple[Path, Path]:
    if not input_path.exists():
        raise FileNotFoundError(f"Input video not found: {input_path}")
    out_dir.mkdir(parents=True, exist_ok=True)

    colors = max_colors if max_colors is not None else (80 if bloom else 64)
    colors = max(16, min(256, colors))
    stem = input_path.stem
    native_out = out_dir / f"{stem}_{width}x{height}.mp4"
    preview_out = out_dir / f"{stem}_{width * upscale}x{height * upscale}_preview.mp4"
    keep_audio = has_audio_stream(input_path)
    pre_chain = build_pre_filter(width, height, fps, bloom)

    with tempfile.TemporaryDirectory(prefix="pixvid_") as td:
        palette_png = Path(td) / "palette.png"

        # Pass 1: single locked palette across the ENTIRE shot (zero per-frame shimmer)
        p1_cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(input_path),
            "-vf", f"{pre_chain},palettegen=max_colors={colors}:stats_mode=full:reserve_transparent=0",
            "-frames:v", "1",
            str(palette_png),
        ]
        r1 = run_cmd(p1_cmd)
        if r1.returncode != 0 or not palette_png.exists():
            raise RuntimeError(f"palettegen failed: {r1.stderr.strip()}")

        # Pass 2A: clean native 270x480 intermediate for Remotion embedding
        fc_native = (
            f"[0:v]{pre_chain}[prep];"
            f"[prep][1:v]paletteuse=dither=bayer:bayer_scale={bayer_scale}:diff_mode=none,"
            f"format=yuv420p[vout]"
        )
        p2_cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(input_path), "-i", str(palette_png),
            "-filter_complex", fc_native,
            "-map", "[vout]",
        ]
        if keep_audio:
            p2_cmd.extend(["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"])
        p2_cmd.extend([
            "-c:v", "libx264", "-crf", "12", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-r", str(fps), "-movflags", "+faststart",
            str(native_out),
        ])
        r2 = run_cmd(p2_cmd)
        if r2.returncode != 0:
            raise RuntimeError(f"native encode failed: {r2.stderr.strip()}")

        # Pass 2B: 4x nearest-neighbor 1080x1920 preview (single-pass from raw + locked palette)
        fc_preview = (
            f"[0:v]{pre_chain}[prep];"
            f"[prep][1:v]paletteuse=dither=bayer:bayer_scale={bayer_scale}:diff_mode=none,"
            f"scale={width * upscale}:{height * upscale}:flags=neighbor,"
            f"format=yuv420p[vout]"
        )
        p3_cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(input_path), "-i", str(palette_png),
            "-filter_complex", fc_preview,
            "-map", "[vout]",
        ]
        if keep_audio:
            p3_cmd.extend(["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"])
        p3_cmd.extend([
            "-c:v", "libx264", "-crf", "14", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-r", str(fps), "-movflags", "+faststart",
            str(preview_out),
        ])
        r3 = run_cmd(p3_cmd)
        if r3.returncode != 0:
            raise RuntimeError(f"preview encode failed: {r3.stderr.strip()}")

    return native_out, preview_out


def main() -> int:
    parser = argparse.ArgumentParser(description="Convert raw Flow 9:16 MP4 into locked-palette v3.0 Pixel-Cinema clips.")
    parser.add_argument("--input", "-i", required=True, help="Input raw 9:16 MP4 path")
    parser.add_argument("--out-dir", "-o", default="assets/flow_pixel", help="Output directory")
    parser.add_argument("--width", type=int, default=270)
    parser.add_argument("--height", type=int, default=480)
    parser.add_argument("--fps", type=int, default=24)
    parser.add_argument("--max-colors", type=int, default=None, help="Locked shot colors (default: 64, or 80 with --bloom)")
    parser.add_argument("--bayer-scale", type=int, default=2, help="Bayer dither scale 0..5 (default: 2)")
    parser.add_argument("--bloom", action="store_true", help="Enable soft highlight screen bloom before palette lock")
    parser.add_argument("--upscale", type=int, default=4, help="Nearest-neighbor preview upscale factor (default: 4)")
    args = parser.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("FAIL: ffmpeg/ffprobe not found on PATH")
        return 1

    nat, prv = pixelize_video(
        input_path=Path(args.input),
        out_dir=Path(args.out_dir),
        width=args.width,
        height=args.height,
        fps=args.fps,
        max_colors=args.max_colors,
        bayer_scale=args.bayer_scale,
        bloom=args.bloom,
        upscale=args.upscale,
    )
    print(f"OK  NATIVE:  {nat} ({nat.stat().st_size:,} bytes)")
    print(f"OK  PREVIEW: {prv} ({prv.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
