#!/usr/bin/env python3
"""Build Ep 04 18.000s (48000 Hz stereo) cinematic audio mix with mandatory phone-speaker hook.

Matches brief audio_mix_spec:
- 58.27 Hz warm sub-bass drone + dark slate pad glue bed (-14 dB RMS bed feel)
- MANDATORY mid-band transient punch (200 Hz - 2.5 kHz) hitting at 0.05s for phone speakers!
- 2.50s muffled hydraulic squeeze whoosh (250-1200 Hz sweep)
- 6.00s rising pressure stall ping -> sharp stop at 7.20s
- 7.60s / 8.90s / 10.40s slowing heartbeat lub-dub knocks (220-600 Hz phone-audible knock + sub body)
- 11.55s relief exhale + warm reverb chime shimmer (800-2400 Hz)
- 16.50s clean resolve swell crossfading cleanly into 0.00s seamless loop
- Blended Flow native foley (Shot 1 + Shot 2 trimmed cleanly & gently tucked)
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth_audio as sa

ROOT = Path(__file__).resolve().parent.parent
DURATION_S = 18.0
SR = sa.SR


def cue_pipe_clank_hook(dur_s: float = 0.42, seed: int = 101) -> np.ndarray:
    """Crisp mid-band (350-1600 Hz) metallic pipe clank + strained pressure thud at 0.05s for phone speakers."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)

    # Sharp metallic pipe knock (inharmonic resonant modes inside 350-1600 Hz!)
    modes = [(412.0, 12.5, 0.85), (768.0, 15.0, 0.72), (1184.0, 21.0, 0.56), (1540.0, 28.0, 0.36)]
    clank = np.zeros(n, dtype=np.float64)
    for f, dec, a in modes:
        clank += a * np.sin(2.0 * np.pi * f * t) * np.exp(-t * dec)
    # Tight crisp transient snap noise inside 400-2200 Hz
    snap = sa._bp(rng.standard_normal((n, 2)), 420.0, 2200.0, order=3) * np.exp(-t * 24.0)[:, None] * 0.90
    # Low-mid chest/pressure thud (audible on tiny phone drivers via 180-320 Hz harmonic body!)
    f_thud = 78.0 + 195.0 * np.exp(-t * 22.0)
    ph = np.cumsum(f_thud / SR)
    thud = (np.sin(2.0 * np.pi * ph) + 0.55 * np.sin(4.0 * np.pi * ph)) * np.exp(-t * 9.5) * 0.84

    out = np.column_stack([clank + thud, clank * 0.96 + thud]) + snap
    # Micro 2ms attack to avoid DC click while punching at full transient velocity
    fi = int(0.002 * SR)
    out[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    return out


def cue_hydraulic_squeeze(dur_s: float = 2.6, seed: int = 202) -> np.ndarray:
    """Muffled rubbery hydraulic squeeze whoosh sweeping 250-1200 Hz."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal((n, 2))
    lo = sa._bp(raw, 250.0, 560.0, order=2)
    hi = sa._bp(raw, 560.0, 1200.0, order=2)
    # Sweep from mid down to constricted tight hose then pinch click!
    w_lo = np.clip(u * 1.4, 0.0, 1.0)[:, None]
    w_hi = np.clip(1.0 - u * 1.25, 0.0, 1.0)[:, None]
    freq = 620.0 * ((180.0 / 620.0) ** (u ** 0.75))
    ph = np.cumsum(freq / SR)
    rubber = np.column_stack([np.sin(2 * np.pi * ph), np.sin(2 * np.pi * ph * 1.006 + 0.4)]) * 0.22
    env = np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 0.65
    out = (lo * w_lo + hi * w_hi + rubber) * env[:, None] * 0.68
    # Small crisp valve pinch click near peak clamp (~2.15s)
    ci = int(round(min(dur_s - 0.12, 2.15) * SR))
    cn = int(0.09 * SR)
    ct = np.arange(cn, dtype=np.float64) / SR
    click = sa._bp(rng.standard_normal((cn, 2)), 750.0, 2100.0, order=2) * np.exp(-ct * 55.0)[:, None] * 0.55
    out[ci : ci + cn] += click
    return out


def cue_stall_ping(dur_s: float = 1.20, seed: int = 303) -> np.ndarray:
    """Rising pressure stall ping (6.00 -> 7.20s) cutting dead sharply at 7.20s."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    f = 290.0 * (2.0 ** (u * 1.85))
    ph = np.cumsum(f / SR)
    ping = np.column_stack([
        np.sin(2 * np.pi * ph) + 0.3 * np.sin(4 * np.pi * ph),
        np.sin(2 * np.pi * ph * 1.005 + 0.3) + 0.3 * np.sin(4 * np.pi * ph),
    ]) * 0.34
    rush = sa._bp(rng.standard_normal((n, 2)), 480.0, 2400.0, order=2) * 0.35
    env = (u ** 1.35)
    # Hard 12ms sharp cutoff at very end (7.20s stop)
    fo = int(0.012 * SR)
    env[-fo:] *= np.linspace(1.0, 0.0, fo)
    return (ping + rush) * env[:, None]


def cue_heartbeat_knock(weight: float = 1.0, seed: int = 7) -> np.ndarray:
    """Lub-dub knock with BOTH deep sub AND 220-600 Hz phone-speaker knock body."""
    dur = 0.72
    n = int(round(dur * SR))
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)

    for offset_s, f_sub0, f_sub1, f_mid, amp in (
        (0.0, 128.0, 42.0, 285.0, 0.96 * weight),
        (0.185 + (weight - 1.0) * 0.14, 152.0, 50.0, 345.0, 0.72 * weight),
    ):
        cn = int(round(0.36 * SR))
        ct = np.arange(cn, dtype=np.float64) / SR
        freq = f_sub1 + (f_sub0 - f_sub1) * np.exp(-ct * 16.0)
        ph = np.cumsum(freq / SR)
        sub = np.sin(2 * np.pi * ph) * np.exp(-ct * 8.0) * amp
        # Audible mid-band woody knock for iPhone/Android speakers
        knock = (
            np.sin(2 * np.pi * f_mid * ct) * np.exp(-ct * 22.0) * 0.45
            + np.sin(2 * np.pi * f_mid * 1.48 * ct) * np.exp(-ct * 30.0) * 0.25
        ) * amp
        thump = sa._bp(rng.standard_normal((cn, 2)), 140.0, 580.0, order=2) * np.exp(-ct * 22.0)[:, None] * (amp * 0.50)
        clip = np.column_stack([sub + knock, sub + knock]) + thump
        fi = int(0.004 * SR)
        clip[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
        sa._place(out, clip, offset_s, gain=1.0)
    return out


def cue_relief_exhale(dur_s: float = 1.45, seed: int = 505) -> np.ndarray:
    """Crisp soft breath-release exhale air whisper (800-2200 Hz band) at 11.55s."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    air = sa._bp(rng.standard_normal((n, 2)), 620.0, 2250.0, order=2)
    env = (1.0 - np.exp(-u * 14.0)) * np.exp(-u * 3.1)
    return air * env[:, None] * 0.28


def cue_resolve_swell(dur_s: float = 1.50) -> np.ndarray:
    """Clean warm Bb maj9 resolve swell crossfading cleanly into 0.00s drone loop."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    freqs = [116.54, 174.61, 220.00, 261.63, 293.66]
    l = np.zeros(n, dtype=np.float64)
    r = np.zeros(n, dtype=np.float64)
    for i, f in enumerate(freqs):
        a = 0.20 / (1.0 + i * 0.22)
        l += a * (np.sin(2 * np.pi * f * t) + 0.14 * np.sin(4 * np.pi * f * t))
        r += a * (np.sin(2 * np.pi * (f * 1.0025) * t + 0.5) + 0.14 * np.sin(4 * np.pi * f * t))
    chord = sa._lp(np.column_stack([l, r]), 1350.0, order=2)
    env = np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 1.15
    return chord * env[:, None]


def measure_midband_rms(wav_path: Path, t0: float = 0.0, t1: float = 0.5, lo_hz: float = 200.0, hi_hz: float = 2500.0) -> tuple[float, float]:
    data, sr = sf.read(str(wav_path), always_2d=True)
    seg = data[int(round(t0 * sr)) : int(round(t1 * sr))]
    mono = np.mean(seg, axis=1)
    # Apply Butterworth bandpass (200 - 2500 Hz)
    from scipy.signal import butter, sosfilt
    sos = butter(4, [lo_hz / (sr * 0.5), hi_hz / (sr * 0.5)], btype="band", output="sos")
    bp = sosfilt(sos, mono)
    rms = float(np.sqrt(np.mean(bp ** 2)))
    rms_db = 20.0 * np.log10(max(rms, 1e-12))
    peak_db = 20.0 * np.log10(max(float(np.max(np.abs(bp))), 1e-12))
    return rms_db, peak_db


def main() -> int:
    work = ROOT / "tmp" / "ep04_audio"
    work.mkdir(parents=True, exist_ok=True)

    # 1. Warm continuous 58.27 Hz sub-bass drone + slate-dark pad bed across all 18.0s
    # Keep drone gently under -14 dB so transients & cues punch crisply!
    bed = sa.generate_drone_pad(duration_s=DURATION_S, base_hz=58.27, warmth=0.62, seed=404) * 0.34

    # 2. MANDATORY phone-speaker hook at 0.05s (350-1600 Hz pipe clank + pressure thud)
    sa._place(bed, cue_pipe_clank_hook(dur_s=0.52, seed=101), start_s=0.05, gain=0.96)
    # Subtle quick secondary strain pulse hit at 1.20s syncing caption flip ("YOU PINCHED A NERVE.")
    sa._place(bed, cue_pipe_clank_hook(dur_s=0.30, seed=105), start_s=1.20, gain=0.34)

    # 3. Shot 2 hydraulic squeeze whoosh (2.50s -> ~5.10s)
    sa._place(bed, cue_hydraulic_squeeze(dur_s=2.85, seed=202), start_s=2.50, gain=0.68)

    # 4. Shot 3 rising pressure stall ping (6.00 -> 7.20s sharp stop!)
    sa._place(bed, cue_stall_ping(dur_s=1.20, seed=303), start_s=6.00, gain=0.62)
    sa.apply_silence_gap(bed, gap_end_s=7.25, gap_len_s=0.05)

    # 5. Shot 4 slowing heartbeat lub-dub knocks (7.6s, 8.9s, 10.4s brake hit)
    sa._place(bed, cue_heartbeat_knock(weight=0.90, seed=11), start_s=7.60, gain=0.82)
    sa._place(bed, cue_heartbeat_knock(weight=1.02, seed=12), start_s=8.90, gain=0.92)
    sa._place(bed, cue_heartbeat_knock(weight=1.18, seed=13), start_s=10.40, gain=1.00)

    # 6. Shot 5 relief exhale + warm reverb chime shimmer (800-2400 Hz) at 11.55s
    sa._place(bed, cue_relief_exhale(dur_s=1.45, seed=505), start_s=11.55, gain=0.86)
    sa._place(
        bed,
        sa.cue_chime_arpeggio(
            notes_hz=[783.99, 987.77, 1174.66, 1567.98, 1760.00],  # G5-B5-D6-G6-A6 cozy relief shimmer
            step_s=0.14,
            tail_s=1.95,
            reverb_mix=0.48,
        ),
        start_s=11.55,
        gain=0.98,
    )

    # 7. Shot 6 clean resolve swell crossfading cleanly into 0.00s loop
    sa._place(bed, cue_resolve_swell(dur_s=1.50), start_s=16.50, gain=0.64)

    synth_wav = work / "ep04_synth_bed.wav"
    sf.write(str(synth_wav), sa.soft_limit(bed), SR, subtype="PCM_16")

    # 8. Extract & trim Flow native foley for Shot 1 (0..2.50s) and Shot 2 (0..3.50s placed at 2.50s)
    f1_wav = work / "ep04_flow1_foley.wav"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(ROOT / "assets" / "flow_raw" / "ep04_shot1_jay_strain.mp4"),
        "-af", f"atrim=start=0:end=2.500,asetpts=PTS-STARTPTS,highpass=f=120,lowpass=f=3200,volume=0dB,afade=t=out:st=2.25:d=0.25,apad=pad_dur=16.0,atrim=0:{DURATION_S:.3f}",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        str(f1_wav),
    ], check=True)

    f2_wav = work / "ep04_flow2_foley.wav"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(ROOT / "assets" / "flow_raw" / "ep04_shot2_pelvis_squeeze.mp4"),
        "-af", f"atrim=start=0:end=3.500,asetpts=PTS-STARTPTS,highpass=f=110,lowpass=f=3000,volume=-2dB,afade=t=in:st=0:d=0.08,afade=t=out:st=3.20:d=0.30,adelay=2500|2500,apad=pad_dur=14.0,atrim=0:{DURATION_S:.3f}",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        str(f2_wav),
    ], check=True)

    # 9. Blend synth cues+drone with Flow native foley (0 dB synth because drone inside bed is already tucked ~-14 dB!)
    mix_wav = work / "ep04_final_mix.wav"
    sa.mix_with_flow_audio(synth_wav, [f1_wav, f2_wav], mix_wav, drone_db=0.0)

    rms_db, peak_db = measure_midband_rms(mix_wav, 0.0, 0.5, 200.0, 2500.0)
    print(f"MIDBAND_CHECK (0.0-0.5s, 200-2500Hz): RMS={rms_db:.2f} dBFS | PEAK={peak_db:.2f} dBFS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
