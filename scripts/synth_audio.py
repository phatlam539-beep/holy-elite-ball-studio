#!/usr/bin/env python3
"""Cinematic Ambient Synth & Audio Glue Engine (v3.0 Pixel-Cinema).

Synthesizes warm 48kHz stereo sub-bass drones, atmospheric synth pads,
pressure rumbles, crystalline chime arpeggios, tunnel risers, and bass drops
using numpy/scipy/soundfile — zero 8-bit chiptune!
Also provides an FFmpeg helper to blend Flow clips' native foley with the drone bed.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SR = 48000


def _lp(sig: np.ndarray, cutoff_hz: float, order: int = 3) -> np.ndarray:
    nyq = SR * 0.5
    sos = butter(order, min(0.95, cutoff_hz / nyq), btype="low", output="sos")
    return sosfilt(sos, sig, axis=0)


def _hp(sig: np.ndarray, cutoff_hz: float, order: int = 2) -> np.ndarray:
    nyq = SR * 0.5
    sos = butter(order, max(1e-4, cutoff_hz / nyq), btype="high", output="sos")
    return sosfilt(sos, sig, axis=0)


def _bp(sig: np.ndarray, lo_hz: float, hi_hz: float, order: int = 2) -> np.ndarray:
    nyq = SR * 0.5
    lo = max(1e-4, lo_hz / nyq)
    hi = min(0.95, max(lo + 1e-3, hi_hz / nyq))
    sos = butter(order, [lo, hi], btype="band", output="sos")
    return sosfilt(sos, sig, axis=0)


def _place(buf: np.ndarray, clip: np.ndarray, start_s: float, gain: float = 1.0) -> None:
    i0 = max(0, int(round(start_s * SR)))
    if i0 >= buf.shape[0]:
        return
    n = min(clip.shape[0], buf.shape[0] - i0)
    buf[i0 : i0 + n] += clip[:n] * gain


def generate_drone_pad(
    duration_s: float,
    base_hz: float = 58.27,  # Bb1 / warm cinema fundamental inside 55-65Hz
    warmth: float = 0.65,
    seed: int = 42,
) -> np.ndarray:
    """Continuous stereo sub-bass drone (55-65Hz) + evolving detuned synth pad."""
    n = int(round(duration_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)

    # Sub-bass anchor with gentle breathing pulse
    lfo = 0.85 + 0.15 * np.sin(2.0 * np.pi * 0.22 * t)
    sub = np.sin(2.0 * np.pi * base_hz * t) * 0.52
    sub += np.sin(2.0 * np.pi * (base_hz * 1.003) * t + 0.4) * 0.14
    sub_st = np.column_stack([sub, sub * (0.98 + 0.02 * np.sin(2.0 * np.pi * 0.11 * t))]) * lfo[:, None]

    # Atmospheric pad chord (root, fifth, octave, minor ninth/add2 shimmer)
    freqs_l = [base_hz * 2.0, base_hz * 3.0 * 0.9985, base_hz * 4.0 * 1.0012, base_hz * 4.5 * 0.999]
    freqs_r = [base_hz * 2.0 * 1.002, base_hz * 3.0 * 1.0015, base_hz * 4.0 * 0.9988, base_hz * 4.5 * 1.001]
    pad_l = np.zeros(n, dtype=np.float64)
    pad_r = np.zeros(n, dtype=np.float64)
    amps = [0.22, 0.16, 0.11, 0.08]
    for i, (fl, fr, a) in enumerate(zip(freqs_l, freqs_r, amps)):
        ph0 = rng.uniform(0, 2 * np.pi)
        sw = 0.65 + 0.35 * np.sin(2.0 * np.pi * (0.14 + 0.05 * i) * t + ph0)
        # Soft triangle-rich tone (sin + gentle 2nd/3rd harmonics)
        pad_l += a * sw * (np.sin(2 * np.pi * fl * t + ph0) + 0.22 * np.sin(4 * np.pi * fl * t))
        pad_r += a * sw * (np.sin(2 * np.pi * fr * t + ph0 + 0.7) + 0.22 * np.sin(4 * np.pi * fr * t))

    pad = np.column_stack([pad_l, pad_r])
    pad = _lp(pad, 380.0 + 480.0 * warmth, order=3)

    # Subtle filtered air texture
    air = _bp(rng.standard_normal((n, 2)), 240.0, 1400.0, order=2) * 0.012
    out = sub_st + pad * 0.72 + air

    # Smooth 0.18s fade-in and 0.25s tail fade so clips loop/glue cleanly
    fi = min(int(0.18 * SR), n // 4)
    fo = min(int(0.25 * SR), n // 4)
    out[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    out[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    return out


def cue_pressure_rumble(dur_s: float = 2.0, seed: int = 11) -> np.ndarray:
    """Rising low-end atmospheric pressure rumble."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    noise = _lp(rng.standard_normal((n, 2)), 135.0, order=4) * 0.9
    sub = np.sin(2 * np.pi * (42.0 + 18.0 * (t / dur_s)) * t)[:, None] * 0.35
    env = np.sin(np.pi * np.clip(t / dur_s, 0, 1)) ** 0.85
    return (noise + sub) * env[:, None]


def cue_chime_arpeggio(
    notes_hz: list[float] | None = None,
    step_s: float = 0.14,
    tail_s: float = 1.85,
    reverb_mix: float = 0.42,
) -> np.ndarray:
    """Warm crystalline stereo chime arpeggio with soft low-passed multi-tap reverb tail."""
    notes = notes_hz or [523.25, 659.25, 783.99, 1046.50, 1174.66]
    dur = step_s * len(notes) + tail_s + 0.6
    n = int(round(dur * SR))
    dry = np.zeros((n, 2), dtype=np.float64)
    for i, f in enumerate(notes):
        cn = int(round(tail_s * SR))
        ct = np.arange(cn, dtype=np.float64) / SR
        # Softer attack + warmer decay (less clinical FM bite)
        env = (1.0 - np.exp(-ct * 65.0)) * np.exp(-ct * 2.65)
        mod = np.sin(2 * np.pi * f * 2.0 * ct) * np.exp(-ct * 8.0) * 0.24
        tone = (
            np.sin(2 * np.pi * f * ct + mod) * 0.78
            + np.sin(2 * np.pi * (f * 2.0) * ct) * np.exp(-ct * 5.2) * 0.18
            + np.sin(2 * np.pi * (f * 0.5) * ct) * np.exp(-ct * 3.8) * 0.12
        ) * env
        pan = -0.50 + 1.0 * (i / max(1, len(notes) - 1))
        gl = np.sqrt(0.5 * (1.0 - pan))
        gr = np.sqrt(0.5 * (1.0 + pan))
        _place(dry, np.column_stack([tone * gl, tone * gr]), i * step_s, gain=0.44)

    # Soft multi-tap stereo reverb tail (filtered warm so upper harmonics bloom smoothly)
    taps = [
        (0.085, 0.34, 0, 1),
        (0.145, 0.30, 1, 0),
        (0.235, 0.24, 0, 0),
        (0.310, 0.20, 1, 1),
        (0.440, 0.15, 0, 1),
        (0.590, 0.11, 1, 0),
        (0.760, 0.08, 0, 0),
    ]
    wet = np.zeros_like(dry)
    for delay_s, gain, src_ch, dst_ch in taps:
        d = int(round(delay_s * SR))
        if d < n:
            wet[d:, dst_ch] += dry[:-d, src_ch] * gain
    wet = _lp(_hp(wet, 190.0), 2200.0, order=2)
    return dry + wet * reverb_mix


def cue_tunnel_riser(dur_s: float = 2.6, seed: int = 23) -> np.ndarray:
    """Smooth swept wind riser + rising fifth shimmer for warp transitions."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal((n, 2))
    # Cross-fade 3 bandpass bands to emulate a smooth rising wind sweep
    lo_band = _bp(raw, 180.0, 620.0, order=2)
    mid_band = _bp(raw, 520.0, 1800.0, order=2)
    hi_band = _bp(raw, 1400.0, 4200.0, order=2)
    w_lo = np.clip(1.0 - u * 1.6, 0.0, 1.0)[:, None]
    w_mid = np.sin(np.pi * np.clip(u, 0, 1))[:, None]
    w_hi = np.clip((u - 0.35) * 1.6, 0.0, 1.0)[:, None]
    wind = (lo_band * w_lo + mid_band * w_mid + hi_band * w_hi) * 0.52

    f_sweep = 110.0 * (2.0 ** (u * 2.0))
    ph = np.cumsum(f_sweep / SR)
    shimmer = np.column_stack([
        np.sin(2 * np.pi * ph),
        np.sin(2 * np.pi * (ph * 1.004) + 0.5),
    ]) * 0.14
    env = (u ** 1.45) * np.minimum(1.0, (1.0 - u) * 18.0)
    return (wind + shimmer) * env[:, None]


def cue_bass_drop(dur_s: float = 1.15, seed: int = 77) -> np.ndarray:
    """Deep cinematic sub-bass drop (96Hz -> 34Hz) + warm impact air punch."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    freq = 34.0 + 62.0 * np.exp(-t * 8.5)
    ph = np.cumsum(freq / SR)
    sub = np.sin(2 * np.pi * ph) * np.exp(-t * 2.8) * 0.90
    body = np.sin(2 * np.pi * ph * 2.0) * np.exp(-t * 7.5) * 0.22
    punch = _lp(rng.standard_normal((n, 2)), 420.0, order=2) * np.exp(-t * 16.0)[:, None] * 0.55
    hit = np.column_stack([sub + body, sub + body]) + punch
    fi = min(int(0.004 * SR), n // 4)
    hit[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    return hit


def apply_silence_gap(buf: np.ndarray, gap_end_s: float, gap_len_s: float = 0.14) -> None:
    """Clean short silence dip right before a climax bass drop."""
    i_end = min(buf.shape[0], int(round(gap_end_s * SR)))
    i_start = max(0, int(round((gap_end_s - gap_len_s) * SR)))
    if i_end <= i_start:
        return
    fade_n = min(int(0.03 * SR), (i_end - i_start) // 2)
    if fade_n > 0:
        buf[i_start : i_start + fade_n] *= np.linspace(1.0, 0.0, fade_n)[:, None]
        buf[i_start + fade_n : i_end] = 0.0
    else:
        buf[i_start:i_end] = 0.0


def soft_limit(buf: np.ndarray, ceiling: float = 0.92) -> np.ndarray:
    peak = float(np.max(np.abs(buf))) if buf.size else 1.0
    if peak > ceiling:
        buf = np.tanh(buf * (1.25 / peak)) * ceiling
    return buf.astype(np.float32)


def build_smoketest_audio(duration_s: float = 6.0, out_wav: Path = Path("tmp/v3_smoketest_audio.wav")) -> Path:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    mix = generate_drone_pad(duration_s=duration_s, base_hz=58.27, warmth=0.7)
    _place(mix, cue_tunnel_riser(dur_s=2.65), start_s=0.15, gain=0.62)
    _place(mix, cue_pressure_rumble(dur_s=1.8), start_s=1.0, gain=0.35)
    apply_silence_gap(mix, gap_end_s=2.98, gap_len_s=0.16)
    _place(mix, cue_bass_drop(dur_s=1.25), start_s=2.98, gain=0.92)
    _place(mix, cue_chime_arpeggio(step_s=0.16, tail_s=1.4), start_s=3.20, gain=0.70)
    # Soft fade-out last 0.28s
    fo = min(int(0.28 * SR), mix.shape[0] // 4)
    mix[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
    sf.write(str(out_wav), soft_limit(mix), SR, subtype="PCM_16")
    print(f"OK  AUDIO: {out_wav} ({duration_s:.2f}s @ {SR}Hz stereo, {out_wav.stat().st_size:,} bytes)")
    return out_wav


def mix_with_flow_audio(
    drone_wav: Path,
    flow_inputs: list[Path],
    out_path: Path,
    drone_db: float = -14.0,
    video_in: Path | None = None,
) -> Path:
    """Blend continuous drone/pad glue bed with Flow native foley audio into 48kHz AAC/WAV."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd: list[str] = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
    idx = 0
    v_idx = None
    if video_in is not None:
        cmd.extend(["-i", str(video_in)])
        v_idx = idx
        idx += 1

    cmd.extend(["-i", str(drone_wav)])
    d_idx = idx
    idx += 1

    filters: list[str] = [
        f"[{d_idx}:a]aresample={SR},aformat=channel_layouts=stereo,volume={drone_db:.1f}dB[drone]"
    ]
    mix_labels = ["[drone]"]
    for fp in flow_inputs:
        cmd.extend(["-i", str(fp)])
        filters.append(f"[{idx}:a]aresample={SR},aformat=channel_layouts=stereo[f{idx}]")
        mix_labels.append(f"[f{idx}]")
        idx += 1

    filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
        f"alimiter=limit=0.95[aout]"
    )
    cmd.extend(["-filter_complex", ";".join(filters)])
    if v_idx is not None:
        cmd.extend(["-map", f"{v_idx}:v:0", "-c:v", "copy"])
    cmd.extend(["-map", "[aout]"])
    if out_path.suffix.lower() == ".wav":
        cmd.extend(["-c:a", "pcm_s16le", "-ar", str(SR), "-ac", "2", str(out_path)])
    else:
        cmd.extend(["-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2", "-movflags", "+faststart", str(out_path)])

    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg glue mix failed: {res.stderr.strip()}")
    print(f"OK  MIX: {out_path} ({out_path.stat().st_size:,} bytes)")
    return out_path


def ensure_bed_floor(buf: np.ndarray, floor_db: float = -30.0, base_hz: float = 58.27, seed: int = 99) -> np.ndarray:
    """Keep a subtle filtered harmonic bed under muffle beats so audio never dips below -35 dB dead air."""
    n = buf.shape[0]
    if n == 0:
        return buf
    floor_lin = 10.0 ** (floor_db / 20.0)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    # Warm 116Hz/233Hz harmonics audible on phone speakers + gentle sub anchor
    bed = (
        0.50 * np.sin(2.0 * np.pi * base_hz * t)
        + 0.35 * np.sin(2.0 * np.pi * base_hz * 2.0 * t)
        + 0.25 * np.sin(2.0 * np.pi * base_hz * 4.0 * t)
    )[:, None]
    air = _bp(rng.standard_normal((n, 2)), 180.0, 900.0, order=2) * 0.15
    return buf + (bed + air) * floor_lin


def master_audio(
    in_path: Path,
    out_path: Path,
    target_lufs: float = -14.0,
    target_lra: float = 2.5,
    tp_db: float = -1.5,
    limiter_limit: float = 0.80,
    mid_lift_db: float = 7.5,
    sub_trim_db: float = -6.0,
) -> Path:
    """Master WAV/MP4 audio to v4.1 ref target (-14 LUFS, LRA 1.5-2.5 LU, TP <= -1.5 dBFS, punchy 200-2500Hz)."""
    import json
    import re

    out_path.parent.mkdir(parents=True, exist_ok=True)
    # Trim excessive sub-120Hz bloat so loudnorm reserves headroom for phone-audible 200-2500Hz transients
    pre_chain = (
        f"highpass=f=45:poles=2,"
        f"equalizer=f=90:t=q:w=0.7:g={sub_trim_db:.1f},"
        f"equalizer=f=850:t=q:w=0.55:g={mid_lift_db:.1f},"
        f"acompressor=threshold=-22dB:ratio=3.2:attack=6:release=90:makeup=2:knee=4"
    )
    p1 = subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-nostats", "-i", str(in_path),
            "-af", f"{pre_chain},loudnorm=I={target_lufs:.1f}:LRA={target_lra:.1f}:TP={tp_db:.1f}:print_format=json",
            "-vn", "-f", "null", "-",
        ],
        capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.DOTALL)
    if p1.returncode != 0 or not m:
        raise RuntimeError(f"loudnorm pass 1 failed: {p1.stderr.strip()[-400:]}")
    stats = json.loads(m.group(0))
    ln2 = (
        f"loudnorm=I={target_lufs:.1f}:LRA={target_lra:.1f}:TP={tp_db:.1f}"
        f":measured_I={stats['input_i']}:measured_LRA={stats['input_lra']}"
        f":measured_TP={stats['input_tp']}:measured_thresh={stats['input_thresh']}"
        f":offset={stats['target_offset']}:linear=true"
    )
    af_final = f"{pre_chain},{ln2},alimiter=limit={limiter_limit:.2f}:level=false,aresample={SR},aformat=channel_layouts=stereo"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(in_path), "-af", af_final]
    if out_path.suffix.lower() == ".wav":
        cmd.extend(["-vn", "-c:a", "pcm_s16le", "-ar", str(SR), "-ac", "2", str(out_path)])
    else:
        cmd.extend(["-map", "0:v:0?", "-c:v", "copy", "-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-ac", "2", "-movflags", "+faststart", str(out_path)])
    p2 = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if p2.returncode != 0:
        raise RuntimeError(f"mastering pass 2 failed: {p2.stderr.strip()}")
    print(f"OK  MASTER: {out_path} (target {target_lufs:.1f} LUFS / TP<={tp_db:.1f} dBFS / lim={limiter_limit:.2f})")
    return out_path


def main() -> int:
    parser = argparse.ArgumentParser(description="v4.1 Cinematic Ambient Synth, Flow Audio Glue & Mastering Engine.")
    parser.add_argument("--preset", choices=["drone", "smoketest", "master"], default="smoketest")
    parser.add_argument("--duration", type=float, default=6.0)
    parser.add_argument("--base-hz", type=float, default=58.27)
    parser.add_argument("--master-in", default=None, help="Input WAV/MP4 for --preset master")
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--tp-db", type=float, default=-1.5)
    parser.add_argument("--mid-lift-db", type=float, default=7.5)
    parser.add_argument("--out", "-o", default="tmp/v3_smoketest_audio.wav")
    args = parser.parse_args()

    out = Path(args.out)
    if args.preset == "master":
        if not args.master_in:
            parser.error("--master-in is required for --preset master")
        master_audio(Path(args.master_in), out, target_lufs=args.target_lufs, tp_db=args.tp_db, mid_lift_db=args.mid_lift_db)
    elif args.preset == "drone":
        out.parent.mkdir(parents=True, exist_ok=True)
        buf = generate_drone_pad(args.duration, base_hz=args.base_hz)
        sf.write(str(out), soft_limit(buf), SR, subtype="PCM_16")
        print(f"OK  DRONE: {out} ({args.duration:.2f}s @ {SR}Hz stereo, {out.stat().st_size:,} bytes)")
    else:
        build_smoketest_audio(duration_s=args.duration, out_wav=out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
