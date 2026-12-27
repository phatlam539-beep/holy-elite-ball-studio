#!/usr/bin/env python3
"""Build Ep 04 v4.0 15.000s (48000 Hz stereo) Anime-Contrast Audio Mix.

ZERO 8-bit chiptune. Matches ep04-poophoria-anime_jay_v4_0_brief.json audio_mix_spec:
- 58.27 Hz tight sub-bass drone (-16 dB) under science shots (2.8-9.4s), ducked on comedy beats
- 0.05s porcelain creak + strained thump (300-1800 Hz phone-speaker hook!)
- 1.35s comedic water PLOP (450-1200 Hz bubble pop) -> heavenly anime harp sparkle swell (900-3200 Hz)
- 2.80s hard-cut bass thump + rubbery colon slide + crisp mechanical switch CLICK at 4.40s
- 6.00s crystalline brain bloom arpeggio + slowing heartbeat lub... dub... (6.6s, 7.8s, 9.0s)
- 9.40s warm angelic anime chime chord + relieved exhale (800-2600 Hz)
- 11.50s abrupt anime record-scratch + dramatic low DON!! boom + 800 Hz LP dizzy muffle (11.5-13.4s)
- 13.50s clean exhale swell crossfading cleanly into 0.00s loop
- Blended with trimmed/speed-matched Flow native foley from all 4 Veo 3.1 - Lite clips
"""

from __future__ import annotations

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


def cue_porcelain_strain_hook(dur_s: float = 0.56, seed: int = 11) -> np.ndarray:
    """Sharp porcelain creak + strained thump (300-1800 Hz phone-speaker transient punch at 0.05s)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)

    # Ceramic seat creak (short resonant chirp + knock modes in 380-1750 Hz)
    f_creak = 420.0 + 380.0 * np.sin(2 * np.pi * 6.5 * t) * np.exp(-t * 5.0)
    ph = np.cumsum(f_creak / SR)
    creak = (np.sin(2 * np.pi * ph) + 0.42 * np.sin(4 * np.pi * ph)) * np.exp(-t * 8.5) * 0.62
    modes = [(520.0, 14.0, 0.78), (940.0, 19.0, 0.64), (1480.0, 26.0, 0.48)]
    knock = np.zeros(n, dtype=np.float64)
    for f, dec, a in modes:
        knock += a * np.sin(2 * np.pi * f * t) * np.exp(-t * dec)
    snap = sa._bp(rng.standard_normal((n, 2)), 380.0, 2200.0, order=3) * np.exp(-t * 20.0)[:, None] * 0.85
    # Low-mid grunt/pressure thud audible on phone speakers
    f_thud = 88.0 + 180.0 * np.exp(-t * 20.0)
    ph_t = np.cumsum(f_thud / SR)
    thud = (np.sin(2 * np.pi * ph_t) + 0.5 * np.sin(4 * np.pi * ph_t)) * np.exp(-t * 8.0) * 0.82
    out = np.column_stack([creak + knock + thud, creak * 0.95 + knock + thud]) + snap
    fi = int(0.002 * SR)
    out[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    return out


def cue_water_plop_and_heaven_harp(dur_s: float = 1.45, seed: int = 22) -> np.ndarray:
    """Crisp comedic water PLOP (450-1200 Hz bubble pop) -> instant heavenly anime harp/chime swell!"""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    out = np.zeros((n, 2), dtype=np.float64)

    # 1. Resonant bubble plop (0.00 - 0.22s): rising chirp 340 -> 1180 Hz!
    pn = int(0.22 * SR)
    pt = np.arange(pn, dtype=np.float64) / SR
    f_plop = 320.0 + 880.0 * (1.0 - np.exp(-pt * 28.0))
    ph = np.cumsum(f_plop / SR)
    plop = np.sin(2 * np.pi * ph) * np.sin(np.pi * np.clip(pt / 0.16, 0, 1)) ** 0.7 * np.exp(-pt * 14.0) * 1.15
    # Second tiny splash echo bubble at 0.085s
    s2 = np.sin(2 * np.pi * np.cumsum((520.0 + 720.0 * (1.0 - np.exp(-pt * 34.0))) / SR)) * np.exp(-pt * 22.0) * 0.55
    sa._place(out, np.column_stack([plop, plop]), 0.0, gain=0.95)
    sa._place(out, np.column_stack([s2, s2 * 0.92]), 0.085, gain=0.65)

    # 2. Heavenly anime harp sparkle glissando (0.09 -> 1.40s, 900-3200 Hz shimmering Fmaj9 arpeggio!)
    harp_notes = [698.46, 880.00, 1046.50, 1318.51, 1396.91, 1760.00, 2093.00, 2637.02]
    harp = sa.cue_chime_arpeggio(notes_hz=harp_notes, step_s=0.055, tail_s=1.05, reverb_mix=0.52)
    sa._place(out, harp, 0.08, gain=0.98)
    return out


def cue_nerve_switch_click(dur_s: float = 0.75, seed: int = 33) -> np.ndarray:
    """Crisp mechanical switch CLICK + bright rising electric energy zip (4.40s)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)

    # Sharp tactile relay click
    cn = int(0.055 * SR)
    ct = np.arange(cn, dtype=np.float64) / SR
    click = sa._bp(rng.standard_normal((cn, 2)), 900.0, 3800.0, order=2) * np.exp(-ct * 68.0)[:, None] * 1.1
    click += np.column_stack([np.sin(2 * np.pi * 1650.0 * ct), np.sin(2 * np.pi * 1920.0 * ct)]) * np.exp(-ct * 55.0)[:, None] * 0.65

    # Rising crystalline electric nerve zip (420 -> 2600 Hz)
    f_zip = 420.0 * (2.0 ** (np.clip(t / 0.55, 0, 1) * 2.6))
    ph = np.cumsum(f_zip / SR)
    zip_sig = np.column_stack([
        np.sin(2 * np.pi * ph) + 0.3 * np.sin(4 * np.pi * ph),
        np.sin(2 * np.pi * ph * 1.008 + 0.4) + 0.3 * np.sin(4 * np.pi * ph),
    ]) * np.exp(-t * 2.9)[:, None] * 0.45
    air = sa._bp(rng.standard_normal((n, 2)), 1100.0, 4200.0, order=2) * np.sin(np.pi * np.clip(t / 0.65, 0, 1))[:, None] * 0.28

    out = zip_sig + air
    sa._place(out, click, 0.0, gain=1.0)
    return out


def cue_rubbery_slide(dur_s: float = 1.45, seed: int = 31) -> np.ndarray:
    """Subtle rubbery descending colon slide (2.85 -> 4.30s)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    f = 340.0 * ((115.0 / 340.0) ** (u ** 0.8))
    ph = np.cumsum(f / SR)
    tone = np.column_stack([np.sin(2 * np.pi * ph), np.sin(2 * np.pi * ph * 1.005)]) * 0.28
    rub = sa._bp(rng.standard_normal((n, 2)), 200.0, 760.0, order=2) * 0.25
    env = np.sin(np.pi * np.clip(u, 0, 1)) ** 0.75
    return (tone + rub) * env[:, None]


def cue_soft_heartbeat(weight: float = 1.0, seed: int = 7) -> np.ndarray:
    """Slowing relaxed heartbeat lub... dub... (sub + warm phone-audible chest knock)."""
    dur = 0.76
    n = int(round(dur * SR))
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)
    for off, f0, f1, fmid, amp in (
        (0.0, 118.0, 40.0, 265.0, 0.90 * weight),
        (0.20 + (weight - 0.85) * 0.22, 134.0, 46.0, 315.0, 0.64 * weight),
    ):
        cn = int(0.36 * SR)
        ct = np.arange(cn, dtype=np.float64) / SR
        freq = f1 + (f0 - f1) * np.exp(-ct * 15.0)
        ph = np.cumsum(freq / SR)
        sub = np.sin(2 * np.pi * ph) * np.exp(-ct * 7.8) * amp
        knock = np.sin(2 * np.pi * fmid * ct) * np.exp(-ct * 22.0) * 0.36 * amp
        thump = sa._bp(rng.standard_normal((cn, 2)), 120.0, 500.0, order=2) * np.exp(-ct * 20.0)[:, None] * (0.35 * amp)
        clip = np.column_stack([sub + knock, sub + knock]) + thump
        fi = int(0.004 * SR)
        clip[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
        sa._place(out, clip, off, gain=1.0)
    return out


def cue_record_scratch_and_don(dur_s: float = 0.95, seed: int = 77) -> np.ndarray:
    """Abrupt anime vinyl record-scratch + dramatic low DON!! boom at 11.50s."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)

    # 1. Rapid zipper-zip record scratch (0.00 - 0.24s)
    sn = int(0.24 * SR)
    st = np.arange(sn, dtype=np.float64) / SR
    su = st / 0.24
    # Classic fast pitch zip down -> up -> dead stop!
    f_scr = 1850.0 * np.exp(-su * 4.5) + 520.0 * np.sin(2 * np.pi * 16.0 * st) * np.exp(-su * 2.5)
    ph = np.cumsum(np.maximum(80.0, f_scr) / SR)
    tone = np.tanh(np.sin(2 * np.pi * ph) * 2.4) * 0.55
    grit = sa._bp(rng.standard_normal((sn, 2)), 700.0, 3600.0, order=2) * 0.72
    env_s = np.sin(np.pi * np.clip(su, 0, 1)) ** 0.45
    scr = (np.column_stack([tone, tone * 0.92]) + grit) * env_s[:, None]
    sa._place(out, scr, 0.0, gain=0.98)

    # 2. Dramatic low DON!! taiko/sub boom at +0.06s
    boom = sa.cue_bass_drop(dur_s=0.88, seed=88)
    # Add crisp mid-band woody taiko snap so phone speakers feel DON!!
    bn = int(0.32 * SR)
    bt = np.arange(bn, dtype=np.float64) / SR
    taiko = (np.sin(2 * np.pi * (95.0 + 185.0 * np.exp(-bt * 16.0)) * bt) * np.exp(-bt * 8.5)) * 0.78
    sa._place(out, boom, 0.05, gain=1.05)
    sa._place(out, np.column_stack([taiko, taiko]), 0.05, gain=0.82)
    return out


def cue_exhale_wash(dur_s: float = 1.50, seed: int = 91) -> np.ndarray:
    """Warm relieved breath exhale wash (800-2600 Hz)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    air = sa._bp(rng.standard_normal((n, 2)), 650.0, 2600.0, order=2)
    env = (1.0 - np.exp(-u * 12.0)) * np.exp(-u * 2.8)
    return air * env[:, None] * 0.34


def apply_lp_segment(buf: np.ndarray, t0: float, t1: float, cutoff_hz: float = 800.0) -> None:
    """Apply smooth 800 Hz low-pass dizzy muffle strictly between [t0, t1] (with 40ms crossfade)."""
    i0 = max(0, int(round(t0 * SR)))
    i1 = min(buf.shape[0], int(round(t1 * SR)))
    if i1 <= i0:
        return
    seg = buf[i0:i1].copy()
    muffled = sa._lp(seg, cutoff_hz, order=4) * 0.88
    fade = min(int(0.04 * SR), (i1 - i0) // 4)
    w = np.ones(i1 - i0, dtype=np.float64)
    if fade > 0:
        w[:fade] = np.linspace(0.0, 1.0, fade)
        w[-fade:] = np.linspace(1.0, 0.0, fade)
    buf[i0:i1] = seg * (1.0 - w[:, None]) + muffled * w[:, None]


def measure_midband(wav_path: Path, t0: float, t1: float, lo: float = 200.0, hi: float = 2500.0) -> tuple[float, float]:
    d, sr = sf.read(str(wav_path), always_2d=True)
    seg = np.mean(d[int(t0 * sr) : int(t1 * sr)], axis=1)
    sos = butter(4, [lo / (sr * 0.5), hi / (sr * 0.5)], btype="band", output="sos")
    bp = sosfilt(sos, seg)
    rms = 20.0 * np.log10(max(float(np.sqrt(np.mean(bp ** 2))), 1e-12))
    pk = 20.0 * np.log10(max(float(np.max(np.abs(bp))), 1e-12))
    return rms, pk


def main() -> int:
    work = ROOT / "tmp" / "ep04v4_audio"
    work.mkdir(parents=True, exist_ok=True)
    raw = ROOT / "assets" / "flow_raw"

    # 1. Tight 58.27 Hz sub-bass drone bed (-16 dB feel) under science shots (2.8 - 9.4s), gently ducked on comedy beats!
    bed = sa.generate_drone_pad(duration_s=DURATION_S, base_hz=58.27, warmth=0.60, seed=4040) * 0.25
    # Dynamic automation envelope: quiet under comedy opening/plop, full under 2.8-9.4s science, ducked at 11.5s DON!
    t = np.arange(bed.shape[0], dtype=np.float64) / SR
    env = np.where((t >= 2.75) & (t <= 9.55), 1.0, 0.35)
    # Smooth envelope lightly
    k = int(0.18 * SR)
    kernel = np.ones(k) / k
    env_s = np.convolve(env, kernel, mode="same")
    bed *= env_s[:, None]

    # 2. Shot 1 (0.0 - 2.8s): 0.05s porcelain/strain punch + 1.35s water PLOP -> heavenly anime harp swell!
    sa._place(bed, cue_porcelain_strain_hook(dur_s=0.56, seed=11), start_s=0.05, gain=0.95)
    sa._place(bed, cue_water_plop_and_heaven_harp(dur_s=1.45, seed=22), start_s=1.35, gain=0.96)

    # 3. Shot 2 (2.8 - 6.0s): hard-cut bass thump + rubbery colon slide + crisp switch CLICK at 4.40s!
    sa._place(bed, sa.cue_bass_drop(dur_s=0.55, seed=28), start_s=2.80, gain=0.65)
    sa._place(bed, cue_rubbery_slide(dur_s=1.45, seed=31), start_s=2.92, gain=0.68)
    sa._place(bed, cue_nerve_switch_click(dur_s=0.80, seed=33), start_s=4.40, gain=0.96)

    # 4. Shot 3 (6.0 - 9.4s): crystalline brain bloom arpeggio + slowing heartbeat lub... dub... (6.6s, 7.8s, 9.0s)
    sa._place(
        bed,
        sa.cue_chime_arpeggio(
            notes_hz=[523.25, 659.25, 783.99, 1046.50, 1318.51, 1567.98],
            step_s=0.14,
            tail_s=1.90,
            reverb_mix=0.46,
        ),
        start_s=6.00,
        gain=0.82,
    )
    sa._place(bed, cue_soft_heartbeat(weight=0.88, seed=41), start_s=6.60, gain=0.80)
    sa._place(bed, cue_soft_heartbeat(weight=1.00, seed=42), start_s=7.80, gain=0.88)
    sa._place(bed, cue_soft_heartbeat(weight=1.12, seed=43), start_s=9.00, gain=0.92)

    # 5. Shot 4 (9.4 - 13.5s): warm angelic chord + exhale -> abrupt anime record-scratch + DON!! boom at 11.50s
    sa._place(
        bed,
        sa.cue_chime_arpeggio(notes_hz=[587.33, 739.99, 880.00, 1174.66], step_s=0.10, tail_s=1.45, reverb_mix=0.50),
        start_s=9.40,
        gain=0.82,
    )
    sa._place(bed, cue_exhale_wash(dur_s=1.45, seed=91), start_s=9.45, gain=0.80)
    sa.apply_silence_gap(bed, gap_end_s=11.50, gap_len_s=0.10)
    sa._place(bed, cue_record_scratch_and_don(dur_s=0.95, seed=77), start_s=11.50, gain=1.02)

    # 6. Apply 800 Hz low-pass dizzy muffle on 11.65 - 13.40s (leaving DON!! transient attack crisp!)
    apply_lp_segment(bed, t0=11.72, t1=13.42, cutoff_hz=800.0)

    # 7. Shot 5 (13.5 - 15.0s): clean exhale swell crossfading cleanly into 0.00s loop!
    sa._place(bed, cue_exhale_wash(dur_s=1.50, seed=99), start_s=13.50, gain=0.68)

    synth_wav = work / "ep04v4_synth_bed.wav"
    sf.write(str(synth_wav), sa.soft_limit(bed), SR, subtype="PCM_16")

    # 8. Extract trimmed, speed-matched Flow native foley for all 4 clips (tamed gently -6 to -10 dB so synth cues stay razor-crisp!)
    foley_specs = [
        ("f1", raw / "ep04v4_shot1_jay_strain_to_heaven.mp4",
         "atrim=0.00:4.20,asetpts=PTS-STARTPTS,atempo=1.50,highpass=f=140,lowpass=f=3600,volume=-6dB,afade=t=out:st=2.55:d=0.25,apad=pad_dur=13,atrim=0:15.000"),
        ("f2", raw / "ep04v4_shot2_colon_vagus_switch.mp4",
         "atrim=0.50:4.50,asetpts=PTS-STARTPTS,atempo=1.25,highpass=f=120,lowpass=f=3400,volume=-8dB,afade=t=in:st=0:d=0.06,afade=t=out:st=2.95:d=0.25,adelay=2800|2800,apad=pad_dur=10,atrim=0:15.000"),
        ("f3", raw / "ep04v4_shot3_brain_heart_melt.mp4",
         "atrim=0.40:4.50,asetpts=PTS-STARTPTS,atempo=1.205882,highpass=f=120,lowpass=f=3200,volume=-10dB,afade=t=in:st=0:d=0.06,afade=t=out:st=3.15:d=0.25,adelay=6000|6000,apad=pad_dur=7,atrim=0:15.000"),
        ("f4a", raw / "ep04v4_shot4_jay_bliss_to_shock.mp4",
         "atrim=0.00:2.15,asetpts=PTS-STARTPTS,atempo=1.032,highpass=f=140,lowpass=f=3200,volume=-8dB,afade=t=in:st=0:d=0.05,afade=t=out:st=1.90:d=0.18,adelay=9400|9400,apad=pad_dur=5,atrim=0:15.000"),
        ("f4b", raw / "ep04v4_shot4_jay_bliss_to_shock.mp4",
         "atrim=3.00:5.30,asetpts=PTS-STARTPTS,atempo=1.15,highpass=f=100,lowpass=f=800,volume=-9dB,afade=t=in:st=0:d=0.05,afade=t=out:st=1.75:d=0.25,adelay=11500|11500,apad=pad_dur=3,atrim=0:15.000"),
    ]
    foley_paths: list[Path] = []
    for tag, src, af in foley_specs:
        out_w = work / f"{tag}.wav"
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(out_w),
        ], check=True)
        foley_paths.append(out_w)

    mix_wav = work / "ep04v4_final_mix.wav"
    sa.mix_with_flow_audio(synth_wav, foley_paths, mix_wav, drone_db=-1.0)
    # Trim -0.6 dB ceiling so bandpass transient overshoot stays strictly below -0.5 dBFS
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(mix_wav), "-af", "alimiter=limit=0.88:level=false",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(work / "ep04v4_final_mix_lim.wav"),
    ], check=True)
    (work / "ep04v4_final_mix_lim.wav").replace(mix_wav)

    r_hook, p_hook = measure_midband(mix_wav, 0.0, 1.6, 200.0, 2500.0)
    r_all, p_all = measure_midband(mix_wav, 0.0, 15.0, 200.0, 2500.0)
    print(f"MIDBAND_0_1.6s (200-2500Hz): RMS={r_hook:.2f} dBFS | PEAK={p_hook:.2f} dBFS")
    print(f"MIDBAND_FULL (0-15s):        RMS={r_all:.2f} dBFS | PEAK={p_all:.2f} dBFS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
