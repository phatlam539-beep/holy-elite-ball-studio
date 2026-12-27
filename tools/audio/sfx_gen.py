"""Pure-stdlib deterministic 8-bit/HUD SFX synthesizer for Elite Ball Knowledge."""

from __future__ import annotations

import argparse
import math
import random
import struct
import sys
import wave
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SAMPLE_RATE = 44100
CHANNELS = 2
MAX_PEAK = 0.85  # Strictly below -1 dBFS (~ -1.4 dBFS)
PRESETS = ("pop", "whoosh", "click", "success", "alert", "tick")


def envelope_fade(idx: int, total: int, fade_in_sec: float = 0.005, fade_out_sec: float = 0.015) -> float:
    """Smooth raised-cosine fade-in and fade-out envelope to prevent DC clicks."""
    fade_in_samples = max(1, min(total // 2, int(fade_in_sec * SAMPLE_RATE)))
    fade_out_samples = max(1, min(total // 2, int(fade_out_sec * SAMPLE_RATE)))

    gain = 1.0
    if idx < fade_in_samples:
        gain *= 0.5 * (1.0 - math.cos(math.pi * idx / fade_in_samples))
    if idx >= total - fade_out_samples:
        rem = total - 1 - idx
        gain *= 0.5 * (1.0 - math.cos(math.pi * max(0, rem) / fade_out_samples))
    return gain


def synthesize_samples(preset: str, duration: float, seed: int) -> list[float]:
    """Generate mono float samples in [-1, 1] for the requested SFX preset."""
    total = max(1, int(round(duration * SAMPLE_RATE)))
    rng = random.Random(seed)
    samples: list[float] = [0.0] * total

    phase = 0.0
    lp_state = 0.0

    for i in range(total):
        t = i / SAMPLE_RATE
        prog = i / max(1, total - 1)
        env = envelope_fade(i, total)

        if preset == "pop":
            freq = 280.0 + 520.0 * math.exp(-prog * 10.0)
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            val = math.sin(phase) * math.exp(-prog * 8.0) * env

        elif preset == "whoosh":
            noise = rng.uniform(-1.0, 1.0)
            cutoff = 0.04 + 0.25 * math.sin(math.pi * prog)
            lp_state += cutoff * (noise - lp_state)
            bell = math.sin(math.pi * prog) ** 1.2
            val = lp_state * bell * env

        elif preset == "click":
            freq = 1600.0 - 900.0 * prog
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            burst = math.sin(phase) + 0.35 * rng.uniform(-1.0, 1.0)
            val = burst * math.exp(-prog * 18.0) * env

        elif preset == "success":
            if prog < 0.45:
                freq = 523.25  # C5
            elif prog < 0.75:
                freq = 659.25  # E5
            else:
                freq = 783.99  # G5
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            tone = 0.75 * math.sin(phase) + 0.25 * math.sin(2.0 * phase)
            val = tone * (1.0 - 0.35 * prog) * env

        elif preset == "alert":
            step = int(prog * 4) % 2
            freq = 880.0 if step == 0 else 660.0
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            sq = 1.0 if math.sin(phase) >= 0.0 else -1.0
            val = 0.65 * sq * env

        elif preset == "tick":
            freq = 2200.0
            phase += 2.0 * math.pi * freq / SAMPLE_RATE
            val = math.sin(phase) * math.exp(-prog * 24.0) * env

        else:
            raise ValueError(f"Unsupported preset: {preset}")

        samples[i] = val

    peak = max((abs(s) for s in samples), default=0.0)
    if peak > 0.0:
        scale = MAX_PEAK / peak
        samples = [s * scale for s in samples]

    return samples


def write_stereo_wav(out_path: Path, mono_samples: list[float]) -> None:
    """Write 44.1 kHz 16-bit stereo PCM WAV file."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames = bytearray()
    for s in mono_samples:
        clamped = max(-1.0, min(1.0, s))
        pcm = int(round(clamped * 32767.0))
        frames.extend(struct.pack("<hh", pcm, pcm))

    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(frames))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(
        description="Pure-stdlib deterministic SFX generator (44.1 kHz stereo WAV, <= -1 dBFS)."
    )
    parser.add_argument("--type", required=True, choices=PRESETS, help="SFX preset type.")
    parser.add_argument("--duration", type=float, default=0.25, help="Duration in seconds (> 0).")
    parser.add_argument("--out", required=True, help="Output WAV file path.")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic PRNG seed.")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = parse_args(argv)
    if args.duration <= 0:
        print(f"Error: --duration must be > 0 (got {args.duration}).", file=sys.stderr)
        return 2

    out_path = Path(args.out)
    samples = synthesize_samples(args.type, args.duration, args.seed)
    write_stereo_wav(out_path, samples)
    print(f"Generated {args.type} SFX ({args.duration:.3f}s, seed={args.seed}) -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
