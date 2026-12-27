"""Generate edge-tts speech audio (normalized 44.1kHz stereo WAV) and WordBoundary JSON timestamps."""

from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
from pathlib import Path

import edge_tts

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

DEFAULT_VOICE = "en-US-AndrewNeural"


async def synthesize(text: str, voice: str, rate: str, mp3_path: Path) -> list[dict[str, float | str]]:
    """Run edge-tts Communicate and collect WordBoundary timestamps in seconds."""
    mp3_path.parent.mkdir(parents=True, exist_ok=True)
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary")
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


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate edge-tts WAV + word timestamps JSON.")
    parser.add_argument("--text", required=True)
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--rate", default="+0%")
    parser.add_argument("--out-wav", required=True)
    parser.add_argument("--out-json", required=True)
    args = parser.parse_args()

    out_wav = Path(args.out_wav)
    out_json = Path(args.out_json)
    tmp_mp3 = Path(".cache") / f"{out_wav.stem}_raw.mp3"

    words = asyncio.run(synthesize(args.text, args.voice, args.rate, tmp_mp3))
    if not words:
        print("Error: edge-tts returned no WordBoundary events.", file=sys.stderr)
        return 1

    tts_cli = Path(__file__).with_name("tts_cli.py")
    proc = subprocess.run(
        [
            sys.executable,
            str(tts_cli),
            "--input-audio",
            str(tmp_mp3),
            "--out",
            str(out_wav),
            "--skip-trim",
            "--manifest-out",
            str(out_json),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        print(proc.stderr, file=sys.stderr)
        return proc.returncode or 1

    manifest = json.loads(out_json.read_text(encoding="utf-8"))
    manifest["voice"] = args.voice
    manifest["text"] = args.text
    manifest["words"] = words
    out_json.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"OK: {len(words)} words, duration={manifest['duration_sec']}s -> {out_wav}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
