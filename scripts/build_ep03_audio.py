#!/usr/bin/env python3
"""Build Ep 03 21.500s (48000 Hz stereo) cinematic audio bed + synced cues + tamed Shot 1 foley."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth_audio as sa

ROOT = Path(__file__).resolve().parent.parent
DURATION_S = 21.5
SR = sa.SR


def descending_pressure_sweep(dur_s: float = 2.1, start_hz: float = 360.0, end_hz: float = 52.0, seed: int = 19) -> np.ndarray:
    """Descending atmospheric gravity-pull / low-pressure sweep."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal((n, 2))
    lo = sa._bp(raw, 80.0, 260.0, order=2)
    mid = sa._bp(raw, 240.0, 900.0, order=2)
    w_lo = np.clip(u * 1.4, 0.0, 1.0)[:, None]
    w_mid = np.clip(1.0 - u * 1.35, 0.0, 1.0)[:, None]
    wind = (lo * w_lo + mid * w_mid) * 0.42

    freq = start_hz * ((end_hz / start_hz) ** (u ** 0.85))
    ph = np.cumsum(freq / SR)
    tone = np.column_stack([np.sin(2 * np.pi * ph), np.sin(2 * np.pi * ph * 1.003 + 0.4)]) * 0.24
    env = np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 0.75
    return (wind + tone) * env[:, None]


def heartbeat_lub_dub(seed: int = 7) -> np.ndarray:
    """Heavy resonant double heartbeat thump (lub + 145ms + dub)."""
    dur = 0.65
    n = int(round(dur * SR))
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)

    for offset_s, f0, f1, amp in ((0.0, 92.0, 38.0, 0.95), (0.145, 114.0, 46.0, 0.68)):
        cn = int(round(0.32 * SR))
        ct = np.arange(cn, dtype=np.float64) / SR
        freq = f1 + (f0 - f1) * np.exp(-ct * 18.0)
        ph = np.cumsum(freq / SR)
        body = np.sin(2 * np.pi * ph) * np.exp(-ct * 9.0) * amp
        thump = sa._lp(rng.standard_normal((cn, 2)), 180.0, order=3) * np.exp(-ct * 24.0)[:, None] * (amp * 0.55)
        clip = np.column_stack([body, body]) + thump
        fi = int(0.005 * SR)
        clip[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
        sa._place(out, clip, offset_s, gain=1.0)
    return out


def warm_chord_bloom(dur_s: float = 4.6) -> np.ndarray:
    """Warm resolving maj9 synth pad chord blooming open into seamless loop tail."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    # Bb maj9 above 58.27 Hz drone root
    freqs = [116.54, 174.61, 220.00, 261.63, 293.66]
    l = np.zeros(n, dtype=np.float64)
    r = np.zeros(n, dtype=np.float64)
    for i, f in enumerate(freqs):
        a = 0.24 / (1.0 + i * 0.22)
        l += a * (np.sin(2 * np.pi * f * t) + 0.16 * np.sin(4 * np.pi * f * t))
        r += a * (np.sin(2 * np.pi * (f * 1.0025) * t + 0.5) + 0.16 * np.sin(4 * np.pi * f * t))
    chord = sa._lp(np.column_stack([l, r]), 1400.0, order=2)
    env = np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 1.15
    return chord * env[:, None]


def main() -> int:
    work = ROOT / "tmp" / "ep03_full"
    work.mkdir(parents=True, exist_ok=True)

    # 1. Continuous warm 58.27 Hz sub-bass drone + atmospheric pad across full 21.5s
    bed = sa.generate_drone_pad(duration_s=DURATION_S, base_hz=58.27, warmth=0.65, seed=303)
    # 2. Descending pressure sweeps (2.6s gravity drain, 6.4s brain pressure drop)
    sa._place(bed, descending_pressure_sweep(dur_s=2.4, start_hz=310.0, end_hz=48.0, seed=12), start_s=2.6, gain=0.58)
    sa._place(bed, descending_pressure_sweep(dur_s=2.6, start_hz=260.0, end_hz=42.0, seed=24), start_s=6.4, gain=0.66)
    # 3. Heavy resonant double heartbeat thumps (10.2s, 11.1s, 12.0s + soft settle 12.9s)
    sa._place(bed, heartbeat_lub_dub(seed=1), start_s=10.2, gain=0.92)
    sa._place(bed, heartbeat_lub_dub(seed=2), start_s=11.1, gain=0.98)
    sa._place(bed, heartbeat_lub_dub(seed=3), start_s=12.0, gain=0.95)
    sa._place(bed, heartbeat_lub_dub(seed=4), start_s=12.9, gain=0.55)
    # 4. Warm reverb crystalline chime arpeggio as blood reaches eyes (13.4s)
    sa._place(bed, sa.cue_chime_arpeggio(step_s=0.18, tail_s=2.1, reverb_mix=0.46), start_s=13.4, gain=0.72)
    # 5. Warm resolving chord bloom fading smoothly into 21.5s -> 0.0s loop (16.8s)
    sa._place(bed, warm_chord_bloom(dur_s=4.7), start_s=16.8, gain=0.76)

    synth_wav = work / "ep03_synth_bed.wav"
    sf.write(str(synth_wav), sa.soft_limit(bed), SR, subtype="PCM_16")

    # 6. Shot 1 Flow native audio: trim 0..1.25s, slow 0.714x, -9 dB, lowpass 1500 Hz -> muted pressure whoosh
    flow_wav = work / "ep03_shot1_tamed.wav"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(ROOT / "assets" / "flow_raw" / "ep03_shot1_standup.mp4"),
        "-af", f"atrim=start=0:end=1.250,asetpts=PTS-STARTPTS,atempo=0.714286,lowpass=f=1500,volume=-9dB,afade=t=out:st=1.42:d=0.33,apad=pad_dur=20.0,atrim=0:{DURATION_S:.3f}",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        str(flow_wav),
    ], check=True)

    # 7. Blend continuous drone/pad (-2 dB bed level relative to full cues; overall bed sits ~-14 dB RMS) with tamed Flow audio
    mix_wav = work / "ep03_final_mix.wav"
    sa.mix_with_flow_audio(synth_wav, [flow_wav], mix_wav, drone_db=-2.0)
    print(f"OK  EP03_MIX: {mix_wav} ({DURATION_S:.2f}s @ {SR}Hz stereo)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
