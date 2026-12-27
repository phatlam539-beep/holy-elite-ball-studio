"""Broadcast-hype voiceover generator and masterer (edge-tts + custom audio drop-in)."""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import edge_tts

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tts_cli import parse_lufs, probe_audio, resolve_binary  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
DEFAULT_RATE = "+14%"
DEFAULT_PITCH = "+5Hz"
DEFAULT_VOLUME = "+10%"

HYPE_EQ_COMP_CHAIN = (
    "highpass=f=80,"
    "equalizer=f=130:t=q:w=1.2:g=2,"
    "equalizer=f=3200:t=q:w=1.2:g=3,"
    "acompressor=threshold=0.125:ratio=4:attack=5:release=60:makeup=1.58"
)
LOUDNORM_FILTER = "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=summary"


async def synthesize_edge(
    text: str,
    voice: str,
    rate: str,
    pitch: str,
    volume: str,
    mp3_path: Path,
) -> list[dict[str, float | str]]:
    """Synthesize edge-tts audio and capture WordBoundary timestamps in seconds."""
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(
        text,
        voice=voice,
        rate=rate,
        volume=volume,
        pitch=pitch,
        boundary="WordBoundary",
    )
    words: list[dict[str, float | str]] = []
    with mp3_path.open("wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_sec = chunk["offset"] / 10_000_000.0
                dur_sec = chunk["duration"] / 10_000_000.0
                words.append(
                    {
                        "word": chunk["text"],
                        "start": round(start_sec, 4),
                        "end": round(start_sec + dur_sec, 4),
                    }
                )
    return words


def detect_leading_silence(ffmpeg_bin: str, audio_path: Path) -> float:
    """Return duration of initial silence (< -45 dB) if clip starts with silence."""
    proc = subprocess.run(
        [
            ffmpeg_bin,
            "-hide_banner",
            "-i",
            str(audio_path),
            "-af",
            "silencedetect=noise=-45dB:d=0.04",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    start_match = re.search(r"silence_start:\s*([0-9.]+)", proc.stderr)
    end_match = re.search(r"silence_end:\s*([0-9.]+)", proc.stderr)
    if start_match and end_match and float(start_match.group(1)) <= 0.02:
        return float(end_match.group(1))
    return 0.0


def build_hype_filter(duration_sec: float, skip_trim: bool) -> str:
    """Build conservative silence-trim + broadcast hype EQ/comp/loudnorm filter chain."""
    parts: list[str] = []
    if not skip_trim and duration_sec >= 1.5:
        parts.append(
            "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04,"
            "areverse,"
            "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,"
            "areverse"
        )
    parts.append(HYPE_EQ_COMP_CHAIN)
    parts.append(LOUDNORM_FILTER)
    return ",".join(parts)


def run_ffmpeg(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    """Execute FFmpeg subprocess with UTF-8 output decoding."""
    proc = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg failed ({proc.returncode}):\n{proc.stderr}")
    return proc


def codec_args_for_path(out_path: Path) -> list[str]:
    """Select output codec flags based on target extension."""
    if out_path.suffix.lower() == ".mp3":
        return ["-c:a", "libmp3lame", "-b:a", "192k", "-ar", "44100", "-ac", "2"]
    return ["-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2"]


def master_audio(
    ffmpeg_bin: str,
    ffprobe_bin: str,
    src_path: Path,
    out_path: Path,
    skip_trim: bool,
    sfx_path: Path | None,
    sfx_gain: float,
    sfx_delay_ms: int,
) -> tuple[dict[str, Any], float]:
    """Master voiceover and optionally mix SFX bed without distorting voice dynamics."""
    in_meta = probe_audio(ffprobe_bin, src_path)
    lead_silence = 0.0 if skip_trim or in_meta["duration_sec"] < 1.5 else detect_leading_silence(ffmpeg_bin, src_path)
    lead_shift = max(0.0, lead_silence - 0.04)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    af_chain = build_hype_filter(in_meta["duration_sec"], skip_trim)

    if sfx_path is None:
        cmd = [
            ffmpeg_bin,
            "-y",
            "-hide_banner",
            "-i",
            str(src_path),
            "-af",
            af_chain,
            *codec_args_for_path(out_path),
            str(out_path),
        ]
        proc = run_ffmpeg(cmd)
        lufs = parse_lufs(proc.stderr)
    else:
        # Master voice first into temp WAV so loudnorm targets speech, then overlay SFX cleanly.
        voice_tmp = Path(".cache") / f"{out_path.stem}_voice_master.wav"
        voice_tmp.parent.mkdir(parents=True, exist_ok=True)
        proc = run_ffmpeg(
            [
                ffmpeg_bin,
                "-y",
                "-hide_banner",
                "-i",
                str(src_path),
                "-af",
                af_chain,
                "-c:a",
                "pcm_s16le",
                "-ar",
                "44100",
                "-ac",
                "2",
                str(voice_tmp),
            ]
        )
        lufs = parse_lufs(proc.stderr)
        delay_part = f"adelay={sfx_delay_ms}|{sfx_delay_ms}," if sfx_delay_ms > 0 else ""
        filter_complex = (
            f"[1:a]{delay_part}aresample=44100,aformat=channel_layouts=stereo,volume={sfx_gain:.3f}[sfx];"
            "[0:a][sfx]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
            "alimiter=limit=0.89[mix]"
        )
        run_ffmpeg(
            [
                ffmpeg_bin,
                "-y",
                "-hide_banner",
                "-i",
                str(voice_tmp),
                "-i",
                str(sfx_path),
                "-filter_complex",
                filter_complex,
                "-map",
                "[mix]",
                *codec_args_for_path(out_path),
                str(out_path),
            ]
        )

    final_meta = probe_audio(ffprobe_bin, out_path)
    manifest: dict[str, Any] = {
        "path": str(out_path).replace("\\", "/"),
        "sample_rate": final_meta["sample_rate"],
        "channels": final_meta["channels"],
        "duration_sec": round(final_meta["duration_sec"], 4),
        "lufs": lufs,
    }
    return manifest, lead_shift


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Generate/master hype 44.1 kHz stereo voiceovers (edge-tts or custom drop-in audio)."
    )
    parser.add_argument("--engine", choices=("edge",), help="TTS engine ('edge' for edge-tts).")
    parser.add_argument("--input-audio", help="Path to custom voiceover (.mp3/.wav, e.g. AI Studio).")
    parser.add_argument("--text", help="Narration text for --engine edge.")
    parser.add_argument("--text-file", help="UTF-8 text file for --engine edge.")
    parser.add_argument("--voice", default=DEFAULT_VOICE, help=f"Edge voice (default {DEFAULT_VOICE}).")
    parser.add_argument("--rate", default=DEFAULT_RATE, help=f"Speech rate (default {DEFAULT_RATE}).")
    parser.add_argument("--pitch", default=DEFAULT_PITCH, help=f"Speech pitch (default {DEFAULT_PITCH}).")
    parser.add_argument("--volume", default=DEFAULT_VOLUME, help=f"Speech volume (default {DEFAULT_VOLUME}).")
    parser.add_argument("--out", required=True, help="Output .wav or .mp3 path.")
    parser.add_argument("--manifest-out", help="Optional UTF-8 JSON manifest/timestamps output path.")
    parser.add_argument("--sfx", help="Optional SFX WAV to layer under voiceover.")
    parser.add_argument("--sfx-gain", type=float, default=0.35, help="SFX mix gain (default 0.35).")
    parser.add_argument("--sfx-delay-ms", type=int, default=0, help="SFX delay in ms (default 0).")
    parser.add_argument("--skip-trim", action="store_true", help="Disable leading/trailing silence trim.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    if bool(args.engine) == bool(args.input_audio):
        print("Error: Specify exactly one of --engine edge or --input-audio <path>.", file=sys.stderr)
        return 2

    out_path = Path(args.out)
    sfx_path = Path(args.sfx) if args.sfx else None
    if sfx_path is not None and not sfx_path.is_file():
        print(f"Error: SFX file not found: {sfx_path}", file=sys.stderr)
        return 2

    ffmpeg_bin = resolve_binary("ffmpeg")
    ffprobe_bin = resolve_binary("ffprobe")

    words: list[dict[str, float | str]] = []
    text_value: str | None = None

    if args.engine == "edge":
        text_value = args.text
        if not text_value and args.text_file:
            text_value = Path(args.text_file).read_text(encoding="utf-8").strip()
        if not text_value:
            print("Error: --text or --text-file is required with --engine edge.", file=sys.stderr)
            return 2

        raw_mp3 = Path(".cache") / f"{out_path.stem}_edge_raw.mp3"
        words = asyncio.run(
            synthesize_edge(
                text=text_value,
                voice=args.voice,
                rate=args.rate,
                pitch=args.pitch,
                volume=args.volume,
                mp3_path=raw_mp3,
            )
        )
        src_path = raw_mp3
    else:
        src_path = Path(args.input_audio)
        if not src_path.is_file():
            print(f"Error: Input audio not found: {src_path}", file=sys.stderr)
            return 2
        if src_path.resolve() == out_path.resolve():
            print("Error: --input-audio and --out must be different files.", file=sys.stderr)
            return 2

    manifest, lead_shift = master_audio(
        ffmpeg_bin=ffmpeg_bin,
        ffprobe_bin=ffprobe_bin,
        src_path=src_path,
        out_path=out_path,
        skip_trim=args.skip_trim,
        sfx_path=sfx_path,
        sfx_gain=args.sfx_gain,
        sfx_delay_ms=args.sfx_delay_ms,
    )

    if args.engine == "edge":
        manifest["engine"] = "edge"
        manifest["voice"] = args.voice
        manifest["rate"] = args.rate
        manifest["pitch"] = args.pitch
        manifest["volume"] = args.volume
        manifest["text"] = text_value
        manifest["lead_trim_shift_sec"] = round(lead_shift, 4)
        shifted_words = []
        for w in words:
            st = max(0.0, float(w["start"]) - lead_shift)
            en = max(st + 0.04, float(w["end"]) - lead_shift)
            shifted_words.append({"word": w["word"], "start": round(st, 4), "end": round(en, 4)})
        manifest["words"] = shifted_words
    else:
        manifest["engine"] = "custom"
        manifest["source"] = str(src_path).replace("\\", "/")

    if args.manifest_out:
        m_path = Path(args.manifest_out)
        m_path.parent.mkdir(parents=True, exist_ok=True)
        m_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
