"""Zero-bloat audio normalizer and pluggable TTS adapter CLI for Elite Ball Knowledge."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

FALLBACK_FFMPEG_BIN = Path(
    r"C:\Users\Asus\AppData\Local\Microsoft\WinGet\Packages"
    r"\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
    r"\ffmpeg-9.1-full_build\bin"
)


def resolve_binary(name: str) -> str:
    """Resolve ffmpeg or ffprobe in order: PATH -> WinGet 9.1 bin -> WinGet glob."""
    found = shutil.which(name)
    if found:
        return found

    exe_name = f"{name}.exe"
    candidate = FALLBACK_FFMPEG_BIN / exe_name
    if candidate.is_file():
        return str(candidate)

    local_app = os.environ.get("LOCALAPPDATA", "")
    if local_app:
        pkg_root = Path(local_app) / "Microsoft" / "WinGet" / "Packages"
        if pkg_root.is_dir():
            matches = sorted(pkg_root.glob(f"Gyan.FFmpeg*/*/bin/{exe_name}"), reverse=True)
            for match in matches:
                if match.is_file():
                    return str(match)

    raise FileNotFoundError(
        f"Could not locate '{name}'. Install FFmpeg via WinGet (Gyan.FFmpeg) or add it to PATH."
    )


def probe_audio(ffprobe_bin: str, audio_path: Path) -> dict[str, Any]:
    """Probe audio stream metadata (duration_sec, sample_rate, channels) via ffprobe."""
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-select_streams",
        "a:0",
        "-show_entries",
        "stream=sample_rate,channels",
        "-show_entries",
        "format=duration",
        "-of",
        "json",
        str(audio_path),
    ]
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed for {audio_path}: {proc.stderr.strip()}")

    data = json.loads(proc.stdout)
    streams = data.get("streams") or []
    fmt = data.get("format") or {}
    if not streams or "duration" not in fmt:
        raise RuntimeError(f"No valid audio stream found in {audio_path}")

    stream0 = streams[0]
    return {
        "duration_sec": float(fmt["duration"]),
        "sample_rate": int(stream0["sample_rate"]),
        "channels": int(stream0["channels"]),
    }


def parse_lufs(ffmpeg_stderr: str) -> float | None:
    """Parse Output Integrated (or fallback Input Integrated) LUFS from FFmpeg loudnorm stderr."""
    for pattern in (
        r"Output Integrated:\s*([+-]?\d+(?:\.\d+)?)\s*LUFS",
        r"Input Integrated:\s*([+-]?\d+(?:\.\d+)?)\s*LUFS",
    ):
        match = re.search(pattern, ffmpeg_stderr)
        if match:
            return float(match.group(1))
    return None


def build_filter_chain(
    duration_sec: float,
    skip_trim: bool,
    skip_loudnorm: bool,
) -> tuple[list[str], list[str]]:
    """Build conservative -af filter chain and any user warnings."""
    filters: list[str] = []
    warnings: list[str] = []

    if not skip_trim:
        if duration_sec >= 2.5:
            # Note: areverse buffers the entire clip in RAM; safe for short 30-120s reels.
            filters.append(
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
                "areverse,"
                "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,"
                "areverse"
            )
        else:
            warnings.append(
                f"Input duration ({duration_sec:.2f}s < 2.50s): auto-bypassing silenceremove."
            )

    if not skip_loudnorm:
        filters.append("loudnorm=I=-16:TP=-1.5:LRA=11:print_format=summary")

    return filters, warnings


def normalize_input_audio(args: argparse.Namespace) -> int:
    """Normalize an offline voice/audio file into 44.1 kHz stereo WAV and optional JSON manifest."""
    in_path = Path(args.input_audio)
    if not in_path.is_file():
        print(f"Error: Input audio not found: {in_path}", file=sys.stderr)
        return 2

    if not args.out:
        print("Error: --out is required when --input-audio is specified.", file=sys.stderr)
        return 2
    out_path = Path(args.out)

    if in_path.resolve() == out_path.resolve():
        print(
            f"Error: --input-audio and --out resolve to the same file ({in_path.resolve()}). "
            "Refusing to overwrite input in-place.",
            file=sys.stderr,
        )
        return 2

    ffmpeg_bin = resolve_binary("ffmpeg")
    ffprobe_bin = resolve_binary("ffprobe")

    in_meta = probe_audio(ffprobe_bin, in_path)
    filters, warnings = build_filter_chain(
        duration_sec=in_meta["duration_sec"],
        skip_trim=args.skip_trim,
        skip_loudnorm=args.skip_loudnorm,
    )
    for warn in warnings:
        print(f"Warning: {warn}", file=sys.stderr)

    cmd = [ffmpeg_bin, "-y", "-hide_banner", "-i", str(in_path)]
    if filters:
        cmd.extend(["-af", ",".join(filters)])
    # loudnorm resamples internally to 192 kHz, so explicit output format flags are mandatory.
    cmd.extend(["-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2", str(out_path)])

    if args.dry_run:
        print("[dry-run] Command:", " ".join(cmd))
        return 0

    out_path.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        print(f"Error: FFmpeg exited with {proc.returncode}:\n{proc.stderr}", file=sys.stderr)
        return proc.returncode or 1

    if not out_path.is_file() or out_path.stat().st_size == 0:
        print(f"Error: Output file missing or empty: {out_path}", file=sys.stderr)
        return 1

    final_meta = probe_audio(ffprobe_bin, out_path)
    lufs = None if args.skip_loudnorm else parse_lufs(proc.stderr)

    manifest: dict[str, Any] = {
        "path": str(out_path).replace("\\", "/"),
        "sample_rate": final_meta["sample_rate"],
        "channels": final_meta["channels"],
        "duration_sec": round(final_meta["duration_sec"], 4),
        "lufs": lufs,
    }

    if args.manifest_out:
        manifest_path = Path(args.manifest_out)
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(manifest, indent=2))
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Elite Ball Knowledge offline audio normalizer & pluggable TTS adapter."
    )
    parser.add_argument("--input-audio", help="Path to existing voiceover audio file to normalize.")
    parser.add_argument("--out", help="Output 44.1kHz stereo WAV file path.")
    parser.add_argument(
        "--manifest-out",
        help="Optional path to write UTF-8 JSON audio manifest matching script.schema.json.",
    )
    parser.add_argument(
        "--skip-trim",
        action="store_true",
        help="Skip leading/trailing silence removal.",
    )
    parser.add_argument(
        "--skip-loudnorm",
        action="store_true",
        help="Skip EBU R128 loudnorm (keep original levels on short clips).",
    )
    parser.add_argument(
        "--engine",
        help="Optional local TTS adapter name (manual install only; never auto-downloads weights).",
    )
    parser.add_argument(
        "--ref-audio",
        help="Optional reference voice audio for pluggable zero-shot TTS adapters.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print resolved command/plan without executing FFmpeg or writing files.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)

    if args.input_audio:
        return normalize_input_audio(args)

    if args.engine:
        if args.dry_run:
            print(
                f"[dry-run] Adapter '{args.engine}' requested (ref={args.ref_audio}, out={args.out}). "
                "No automatic model downloads are performed."
            )
            return 0
        print(
            f"TTS engine '{args.engine}' is not bundled. "
            "Local TTS adapter and model weight installation is strictly manual (zero-bloat policy).",
            file=sys.stderr,
        )
        return 2

    if args.dry_run:
        print("[dry-run] No --input-audio or --engine specified. Nothing to execute.")
        return 0

    print("tts_cli.py ready. Pass --input-audio <in> --out <out.wav> or --help for options.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
