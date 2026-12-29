#!/usr/bin/env python3
"""Build Ep 05 v4.1 15.000s (48000 Hz stereo) Cute-Anime Vibrant JP Audio Mix.

ZERO 8-bit chiptune. Follows 04_brain/STYLE.md v4.1 + ep05 brief audio_mastering_spec_v4_1:
- 58.27 Hz warm drone bed + ensure_bed_floor() (no dead-air dips < -35 dB > 0.2s)
- Chord-swap +3 to +5 dB harmonic lifts on normal transitions (zero jarring jump-scares)
- 0.08s comical muffled couch squeak-toot (300-1800 Hz crisp phone-speaker hook)
- 1.15s curious sniff + 1.35s sparkling shoujo-anime harp chime bloom
- 2.80s diagonal manga whoosh + playful effervescent bubble pops (2.85-4.35s)
- 4.40s crystalline <1% sulfur spotlight ping
- 6.00s shutter chime + soothing music-box safe-filter chord (6.0-9.3s)
- 9.40s warm hum + creepy comedic spring-boing sniff at 11.10s
- 11.40s anime record-scratch + taiko DON boom + comedic ghost whistle (bed floor preserved!)
- 13.50s clean resolve chord crossfading cleanly into 0.00s loop
- Blends trimmed/speed-matched Flow native foley when assets/flow_raw/ep05*.mp4 exist
- Masters via synth_audio.master_audio() targeting -14.0 LUFS, LRA 1.5-2.5 LU, TP <= -1.5 dBFS,
  200-2500 Hz mid-band -21..-22 dBFS, alimiter=limit=0.80:level=false
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import synth_audio as sa

ROOT = Path(__file__).resolve().parent.parent
DURATION_S = 15.0
SR = sa.SR


def cue_couch_squeak_toot(dur_s: float = 0.65, seed: int = 15) -> np.ndarray:
    """Comical muffled couch squeak-toot (300-1800 Hz crisp phone-speaker hook transient at 0.08s)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)

    # Short soft couch-fabric creak (0.00 - 0.16s)
    cn = int(0.16 * SR)
    ct = np.arange(cn, dtype=np.float64) / SR
    creak_f = 580.0 + 360.0 * np.sin(2 * np.pi * 11.0 * ct) * np.exp(-ct * 9.0)
    creak = np.sin(2 * np.pi * np.cumsum(creak_f / SR)) * np.exp(-ct * 14.0) * 0.42

    # Cheeks-puff muffled bubbly toot (0.05 - 0.44s, strongly audible in 300-1800 Hz)
    tn = int(0.39 * SR)
    tt = np.arange(tn, dtype=np.float64) / SR
    tu = tt / 0.39
    wob = 165.0 + 52.0 * np.sin(2 * np.pi * 19.0 * tt) * np.exp(-tu * 2.2) - 48.0 * tu
    ph = np.cumsum(np.maximum(75.0, wob) / SR)
    buzz = np.tanh((np.sin(2 * np.pi * ph) + 0.55 * np.sin(4 * np.pi * ph) + 0.35 * np.sin(6 * np.pi * ph)) * 1.6)
    buzz = sa._bp(np.column_stack([buzz, buzz * 0.96]), 240.0, 1450.0, order=3)
    b_env = np.sin(np.pi * np.clip(tu, 0, 1)) ** 0.55 * (0.75 + 0.25 * np.sin(2 * np.pi * 22.0 * tt))
    puff = sa._bp(rng.standard_normal((tn, 2)), 380.0, 1850.0, order=2) * np.exp(-tu * 4.2)[:, None] * 0.45

    out = np.zeros((n, 2), dtype=np.float64)
    sa._place(out, np.column_stack([creak, creak * 0.9]), 0.0, gain=0.9)
    sa._place(out, buzz * b_env[:, None] * 0.85 + puff, 0.05, gain=1.0)
    fi = int(0.003 * SR)
    out[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    return out


def cue_sniff_short(dur_s: float = 0.22, pitch_scale: float = 1.0, seed: int = 21) -> np.ndarray:
    """Quick curious nose sniff (band-passed air chirp in 550-2400 Hz)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    air = sa._bp(rng.standard_normal((n, 2)), 580.0 * pitch_scale, min(4200.0, 2350.0 * pitch_scale), order=3)
    env = (np.sin(np.pi * np.clip(u, 0, 1)) ** 1.2) * (0.7 + 0.3 * np.sin(2 * np.pi * 12.0 * t))
    return air * env[:, None] * 0.58


def cue_manga_whoosh(dur_s: float = 0.34, seed: int = 28) -> np.ndarray:
    """Snappy diagonal manga-panel wipe whoosh."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal((n, 2))
    lo = sa._bp(raw, 280.0, 950.0, order=2) * (1.0 - u)[:, None]
    hi = sa._bp(raw, 1100.0, 3200.0, order=2) * u[:, None]
    env = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.75
    return (lo + hi) * env[:, None] * 0.55


def cue_bubble_pops(dur_s: float = 1.45, seed: int = 32) -> np.ndarray:
    """Playful effervescent gas bubble pops (99% odorless bubbles)."""
    n = int(round(dur_s * SR))
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)
    times = [0.06, 0.19, 0.31, 0.48, 0.62, 0.79, 0.94, 1.12, 1.27]
    for i, ts in enumerate(times):
        pn = int(0.085 * SR)
        pt = np.arange(pn, dtype=np.float64) / SR
        f0 = 360.0 + (i % 4) * 140.0 + float(rng.uniform(-35, 35))
        f_pop = f0 + 680.0 * (1.0 - np.exp(-pt * 38.0))
        sig = np.sin(2 * np.pi * np.cumsum(f_pop / SR)) * np.exp(-pt * 30.0) * 0.48
        pan = -0.45 + 0.9 * (i / max(1, len(times) - 1))
        gl, gr = np.sqrt(0.5 * (1.0 - pan)), np.sqrt(0.5 * (1.0 + pan))
        sa._place(out, np.column_stack([sig * gl, sig * gr]), ts, gain=0.9)
    return out


def cue_sulfur_spotlight_ping(dur_s: float = 1.15) -> np.ndarray:
    """Crystalline <1% sulfur spotlight ping + subtle warm tension harmonic."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    ping = (
        np.sin(2 * np.pi * 1174.66 * t) * np.exp(-t * 3.8) * 0.62
        + np.sin(2 * np.pi * 2349.32 * t) * np.exp(-t * 6.5) * 0.30
        + np.sin(2 * np.pi * 1760.00 * t) * np.exp(-t * 5.2) * 0.24
    )
    attack = 1.0 - np.exp(-t * 180.0)
    sig = ping * attack
    return np.column_stack([sig, sig * 0.97])


def cue_spring_boing(dur_s: float = 0.46) -> np.ndarray:
    """Creepy comical anime spring-boing anticipation before friend's fart hits."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    freq = 210.0 + 360.0 * u + 145.0 * np.sin(2 * np.pi * 18.0 * t) * (1.0 - 0.55 * u)
    ph = np.cumsum(freq / SR)
    sig = (np.sin(2 * np.pi * ph) + 0.32 * np.sin(4 * np.pi * ph)) * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.5 * 0.58
    return np.column_stack([sig, sig * 0.94])


def cue_scratch_taiko_ghost(dur_s: float = 1.65, seed: int = 77) -> np.ndarray:
    """Anime record-scratch + taiko DON boom + comedic wobbling pixel-ghost whistle."""
    n = int(round(dur_s * SR))
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)

    # 1. Rapid vinyl scratch (0.00 - 0.19s)
    sn = int(0.19 * SR)
    st = np.arange(sn, dtype=np.float64) / SR
    su = st / 0.19
    f_scr = 1950.0 * np.exp(-su * 4.4) + 560.0 * np.sin(2 * np.pi * 18.0 * st) * np.exp(-su * 2.4)
    ph = np.cumsum(np.maximum(90.0, f_scr) / SR)
    tone = np.tanh(np.sin(2 * np.pi * ph) * 2.3) * 0.48
    grit = sa._bp(rng.standard_normal((sn, 2)), 750.0, 3400.0, order=2) * 0.62
    scr = (np.column_stack([tone, tone * 0.92]) + grit) * (np.sin(np.pi * np.clip(su, 0, 1)) ** 0.45)[:, None]
    sa._place(out, scr, 0.0, gain=0.92)

    # 2. Taiko DON boom (0.06s) with crisp phone-audible wood transient
    boom = sa.cue_bass_drop(dur_s=0.72, seed=88)
    bn = int(0.30 * SR)
    bt = np.arange(bn, dtype=np.float64) / SR
    taiko = (np.sin(2 * np.pi * (102.0 + 195.0 * np.exp(-bt * 16.0)) * bt) * np.exp(-bt * 8.0)) * 0.72
    sa._place(out, boom, 0.06, gain=0.88)
    sa._place(out, np.column_stack([taiko, taiko]), 0.06, gain=0.78)

    # 3. Comedic wobbling translucent ghost whistle (0.28 - 1.55s)
    gn = int(1.27 * SR)
    gt = np.arange(gn, dtype=np.float64) / SR
    gu = gt / 1.27
    gf = 880.0 + 520.0 * gu + 68.0 * np.sin(2 * np.pi * 7.5 * gt)
    gph = np.cumsum(gf / SR)
    ghost = (np.sin(2 * np.pi * gph) + 0.16 * np.sin(4 * np.pi * gph)) * (np.sin(np.pi * np.clip(gu, 0, 1)) ** 0.7) * 0.30
    sa._place(out, np.column_stack([ghost * 0.95, ghost]), 0.28, gain=0.95)
    return out


def apply_chord_bed(duration_s: float) -> np.ndarray:
    """Warm continuous 58.27 Hz sub + soft pad with +3 to +5 dB harmonic chord-swap transitions."""
    bed = sa.generate_drone_pad(duration_s=duration_s, base_hz=58.27, warmth=0.68, seed=5050) * 0.32
    # Gentle chord swaps matching emotional shifts (normal cuts use +3..+5 dB harmony lift, NOT jump scares!)
    swaps = [
        # Shot 1 bliss bloom (+4 dB bright major add9 chord)
        (1.35, [523.25, 659.25, 783.99, 1046.50, 1318.51, 1567.98], 0.055, 1.30, 0.80),
        # Shot 2 gut science cutaway (cool suspended fourth)
        (2.80, [349.23, 466.16, 523.25, 698.46], 0.09, 1.60, 0.62),
        # Shot 3 brain safe-filter soothing music-box chord
        (6.00, [587.33, 739.99, 880.00, 1108.73, 1479.98], 0.10, 2.20, 0.68),
        # Shot 4 calm pre-shock hum lift
        (9.40, [440.00, 554.37, 659.25, 880.00], 0.08, 1.45, 0.56),
        # Shot 5 clean resolve chord crossfading smoothly to 0.0s
        (13.50, [466.16, 587.33, 698.46, 932.33], 0.09, 1.35, 0.58),
    ]
    for ts, notes, step_s, tail_s, gain in swaps:
        sa._place(bed, sa.cue_chime_arpeggio(notes_hz=notes, step_s=step_s, tail_s=tail_s, reverb_mix=0.48), ts, gain=gain)
    # Keep a subtle phone-audible harmonic floor across the entire 15s (zero < -35 dB dead-air dips!)
    return sa.ensure_bed_floor(bed, floor_db=-26.0, base_hz=58.27, seed=55)


def apply_lp_segment(buf: np.ndarray, t0: float, t1: float, cutoff_hz: float = 950.0) -> None:
    i0 = max(0, int(round(t0 * SR)))
    i1 = min(buf.shape[0], int(round(t1 * SR)))
    if i1 <= i0:
        return
    seg = buf[i0:i1].copy()
    muffled = sa._lp(seg, cutoff_hz, order=4) * 0.90
    fade = min(int(0.04 * SR), (i1 - i0) // 4)
    w = np.ones(i1 - i0, dtype=np.float64)
    if fade > 0:
        w[:fade] = np.linspace(0.0, 1.0, fade)
        w[-fade:] = np.linspace(1.0, 0.0, fade)
    buf[i0:i1] = seg * (1.0 - w[:, None]) + muffled * w[:, None]


def measure_audio(path: Path) -> tuple[str, float, float, float, float]:
    eb = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-vn", "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    ).stderr
    i_lufs = re.findall(r"I:\s*(-?[0-9.]+)\s*LUFS", eb)
    lra = re.findall(r"LRA:\s*([0-9.]+)\s*LU", eb)
    tp = re.findall(r"Peak:\s*(-?[0-9.]+)\s*dBFS", eb)
    summary = f"I={i_lufs[-1] if i_lufs else 'N/A'} LUFS | LRA={lra[-1] if lra else 'N/A'} LU | TP={tp[-1] if tp else 'N/A'} dBFS"

    data, sr = sf.read(str(path), always_2d=True)
    mono = np.mean(data, axis=1)
    sos = butter(4, [200.0 / (sr * 0.5), 2500.0 / (sr * 0.5)], btype="band", output="sos")
    mid = sosfilt(sos, mono)

    def db(x: float) -> float:
        return 20.0 * np.log10(max(float(x), 1e-12))

    h = mid[: int(1.6 * sr)]
    return (
        summary,
        db(np.sqrt(np.mean(h ** 2))),
        db(np.max(np.abs(h))),
        db(np.sqrt(np.mean(mid ** 2))),
        db(np.max(np.abs(mid))),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build & master Ep 05 v4.1 audio mix.")
    parser.add_argument("--out", default=str(ROOT / "tmp" / "ep05_audio" / "ep05_final_mix.wav"))
    parser.add_argument("--mid-lift-db", type=float, default=0.0)
    parser.add_argument("--sub-trim-db", type=float, default=3.0)
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--target-lra", type=float, default=1.8)
    parser.add_argument("--tp-db", type=float, default=-1.5)
    parser.add_argument("--synth-only", action="store_true", help="Build mix without Flow raw MP4 foley")
    args = parser.parse_args()

    out_mix = Path(args.out)
    work = out_mix.parent
    work.mkdir(parents=True, exist_ok=True)
    raw = ROOT / "assets" / "flow_raw"

    bed = apply_chord_bed(DURATION_S)

    # Shot 1 (0.0 - 2.8s): 0.08s couch squeak-toot + 1.15s sniff (bloom chord at 1.35s in bed)
    sa._place(bed, cue_couch_squeak_toot(dur_s=0.65, seed=15), start_s=0.08, gain=0.92)
    sa._place(bed, cue_sniff_short(dur_s=0.22, pitch_scale=1.0, seed=21), start_s=1.15, gain=0.72)

    # Shot 2 (2.8 - 6.0s): manga wipe whoosh + 99% odorless bubbles + 4.40s <1% sulfur ping
    sa._place(bed, cue_manga_whoosh(dur_s=0.34, seed=28), start_s=2.80, gain=0.78)
    sa._place(bed, cue_bubble_pops(dur_s=1.45, seed=32), start_s=2.92, gain=0.80)
    sa._place(bed, cue_sulfur_spotlight_ping(dur_s=1.15), start_s=4.40, gain=0.78)

    # Shot 3 (6.0 - 9.4s): shutter chime + soft breathing/air wash (music-box chord at 6.00s in bed)
    sa._place(bed, cue_manga_whoosh(dur_s=0.22, seed=41), start_s=5.96, gain=0.45)

    # Shot 4 (9.42 - 13.50s): spring-boing sniff anticipation + 10.58s exact impact scratch + taiko DON + ghost whistle
    sa._place(bed, cue_spring_boing(dur_s=0.40), start_s=10.10, gain=0.66)
    sa._place(bed, cue_sniff_short(dur_s=0.20, pitch_scale=1.18, seed=66), start_s=10.30, gain=0.74)
    # Brief 0.08s dip before DON while keeping subtle floor so zero < -35 dB dead-air > 0.2s
    i0, i1 = int(10.50 * SR), int(10.58 * SR)
    bed[i0:i1] *= 0.25
    sa._place(bed, cue_scratch_taiko_ghost(dur_s=1.85, seed=77), start_s=10.58, gain=0.90)
    apply_lp_segment(bed, t0=11.00, t1=13.38, cutoff_hz=1100.0)

    # Smooth 0.06s tail taper only (avoid killing bed floor at loop seam)
    synth_wav = work / "ep05_synth_bed.wav"
    sf.write(str(synth_wav), sa.soft_limit(bed), SR, subtype="PCM_16")

    # Optional trimmed/speed-matched Flow native foley (aligned to exact Ep 05 video trims)
    foley_paths: list[Path] = []
    if not args.synth_only:
        foley_specs = [
            ("f1", raw / "ep05_shot1_jay_own_scent_bliss.mp4",
             "atrim=0.00:4.65,asetpts=PTS-STARTPTS,atempo=1.6657,highpass=f=150,lowpass=f=3600,volume=-7dB,afade=t=out:st=2.55:d=0.24,apad=pad_dur=13,atrim=0:15.000"),
            ("f2", raw / "ep05_shot2_99_vs_1_percent_gas.mp4",
             "atrim=1.30:6.50,asetpts=PTS-STARTPTS,atempo=1.6208,highpass=f=140,lowpass=f=3400,volume=-9dB,afade=t=in:st=0:d=0.06,afade=t=out:st=2.95:d=0.25,adelay=2792|2792,apad=pad_dur=10,atrim=0:15.000"),
            ("f3", raw / "ep05_shot3_brain_familiar_filter.mp4",
             "atrim=0.00:5.80,asetpts=PTS-STARTPTS,atempo=1.6976,highpass=f=140,lowpass=f=3200,volume=-9dB,afade=t=in:st=0:d=0.06,afade=t=out:st=3.15:d=0.25,adelay=6000|6000,apad=pad_dur=7,atrim=0:15.000"),
            ("f4b", raw / "ep05_shot4_friend_fart_anime_shock.mp4",
             "atrim=1.85:6.15,asetpts=PTS-STARTPTS,atempo=1.4743,highpass=f=120,lowpass=f=3400,volume=-7dB,afade=t=in:st=0:d=0.04,afade=t=out:st=2.65:d=0.25,adelay=10583|10583,apad=pad_dur=3,atrim=0:15.000"),
        ]
        for tag, src, af in foley_specs:
            if not src.exists():
                continue
            out_w = work / f"{tag}.wav"
            subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_w),
            ], check=True)
            foley_paths.append(out_w)
        if not foley_paths:
            print("WARN: No assets/flow_raw/ep05*.mp4 found — building synth-only bed.")

    pre_master = work / "ep05_pre_master.wav"
    if foley_paths:
        sa.mix_with_flow_audio(synth_wav, foley_paths, pre_master, drone_db=0.0)
    else:
        pre_master.write_bytes(synth_wav.read_bytes())

    sa.master_audio(
        pre_master,
        out_mix,
        target_lufs=args.target_lufs,
        target_lra=args.target_lra,
        tp_db=args.tp_db,
        limiter_limit=0.80,
        mid_lift_db=args.mid_lift_db,
        sub_trim_db=args.sub_trim_db,
    )

    eb, h_rms, h_pk, f_rms, f_pk = measure_audio(out_mix)
    print(f"EBUR128: {eb}")
    print(f"MIDBAND_0_1.6s (200-2500Hz): RMS={h_rms:.2f} dBFS | PEAK={h_pk:.2f} dBFS")
    print(f"MIDBAND_FULL (0-15s):        RMS={f_rms:.2f} dBFS | PEAK={f_pk:.2f} dBFS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
