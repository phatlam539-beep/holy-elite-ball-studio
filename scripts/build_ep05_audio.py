#!/usr/bin/env python3
"""Build Ep 05 v4.1 15.000s (48000 Hz stereo) Authentic Japanese/Anime Audio Score.

Cells at Work! / Nichijou / Gintama comedy-science feel — ZERO 8-bit chiptune, ZERO sleepy Western pad,
ZERO Western siren!
- Scales: Japanese Yo scale (D4 E4 G4 A4 B4 D5 E5 G5) for playful/bliss/science;
          abrupt switch to Hirajoshi / In scale (D4 Eb4 G4 A4 Bb4 D5) for danger/shock (9.42-13.50s).
- Synthesized Japanese timbres (Karplus-Strong / modal / FM, phone-speaker punchy):
  shamisen (bachi slap + oshide bend), koto, hyoshigi (拍子木 KAN-KAN!), taiko (DON!),
  tsuzumi (PON!), shoujo kira-kira celesta/harp glissando, furin (風鈴) wind chimes,
  temple bell/gong GAAN!!, and subtle breathy shakuhachi undertone.
- Synced transition-for-transition to Ep05OwnFartSmellGood.tsx + trimmed Flow native foley.
- Masters via synth_audio.master_audio() targeting I = -14.0 ± 0.5 LUFS, LRA 1.5-2.5 LU,
  TP <= -1.5 dBFS, 200-2500 Hz mid-band -21..-22 dBFS, alimiter=limit=0.80:level=false.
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

# Japanese Yo scale (D-based) & Hirajoshi / In scale (D-based)
YO = {
    "D4": 293.66, "E4": 329.63, "G4": 392.00, "A4": 440.00, "B4": 493.88,
    "D5": 587.33, "E5": 659.25, "G5": 783.99, "A5": 880.00, "B5": 987.77,
    "D6": 1174.66, "E6": 1318.51, "G6": 1567.98,
}
HIRA = {
    "D3": 146.83, "Eb3": 155.56, "G3": 196.00, "A3": 220.00, "Bb3": 233.08,
    "D4": 293.66, "Eb4": 311.13, "G4": 392.00, "A4": 440.00, "Bb4": 466.16,
    "D5": 587.33, "Eb5": 622.25, "G5": 783.99,
}


def _pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    p = float(np.clip(pan, -1.0, 1.0))
    gl = np.sqrt(0.5 * (1.0 - p))
    gr = np.sqrt(0.5 * (1.0 + p))
    return np.column_stack([mono * gl, mono * gr])


def synth_shamisen(
    freq_hz: float,
    dur_s: float = 0.36,
    bend_semi: float = 0.0,
    bachi_slap: float = 0.42,
    pan: float = 0.0,
    seed: int = 11,
) -> np.ndarray:
    """Snappy Japanese shamisen pluck with crisp bachi plectrum snap, sawari buzz, and optional oshide bend."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)

    # Pitch trajectory (optional oshide slide / scoop)
    if abs(bend_semi) > 1e-4:
        ratio = 2.0 ** (bend_semi / 12.0)
        f_t = freq_hz * (1.0 + (ratio - 1.0) * (1.0 - np.exp(-t * 14.0)))
    else:
        f_t = np.full(n, freq_hz, dtype=np.float64)
    ph = np.cumsum(f_t / SR)

    # Rich bright silk-string harmonics + slight sawari buzz (2nd/3rd/5th)
    sig = (
        0.58 * np.sin(2 * np.pi * ph) * np.exp(-t * 6.8)
        + 0.42 * np.sin(4 * np.pi * ph + 0.3) * np.exp(-t * 9.5)
        + 0.28 * np.sin(6 * np.pi * ph + 0.8) * np.exp(-t * 13.0)
        + 0.16 * np.sin(10 * np.pi * ph) * np.exp(-t * 18.0)
    )
    # Subtle sawari buzz nonlinearity on attack
    sig = np.tanh(sig * 1.45) * (1.0 - np.exp(-t * 550.0))

    # Crisp bachi plectrum slap against cat-skin drum body (800-3600 Hz percussive transient)
    slap_n = min(n, int(0.028 * SR))
    st = np.arange(slap_n, dtype=np.float64) / SR
    noise = rng.standard_normal((slap_n, 1))
    slap = sa._bp(noise, 780.0, 3400.0, order=2)[:, 0] * np.exp(-st * 125.0) * bachi_slap
    sig[:slap_n] += slap

    # Body resonance boost around 400-1800 Hz
    out = _pan_stereo(sig, pan)
    return out * 0.82


def synth_koto(
    freq_hz: float,
    dur_s: float = 0.72,
    bend_semi: float = 0.0,
    pan: float = 0.0,
    seed: int = 23,
) -> np.ndarray:
    """Resonant Japanese koto pluck with crisp tsume fingernail click and warm paulownia-wood ring."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)

    if abs(bend_semi) > 1e-4:
        ratio = 2.0 ** (bend_semi / 12.0)
        # Oshide press & slight release
        u = np.clip(t / max(0.08, dur_s * 0.35), 0.0, 1.0)
        f_t = freq_hz * (1.0 + (ratio - 1.0) * np.sin(np.pi * 0.5 * u))
    else:
        f_t = np.full(n, freq_hz, dtype=np.float64)
    ph = np.cumsum(f_t / SR)

    sig = (
        0.65 * np.sin(2 * np.pi * ph) * np.exp(-t * 3.4)
        + 0.34 * np.sin(4 * np.pi * ph + 0.15) * np.exp(-t * 5.8)
        + 0.18 * np.sin(6 * np.pi * ph + 0.5) * np.exp(-t * 9.0)
        + 0.10 * np.sin(8 * np.pi * ph) * np.exp(-t * 14.0)
    )
    attack = 1.0 - np.exp(-t * 420.0)
    sig *= attack

    # Crisp tsume pick click (1400-4200 Hz)
    cn = min(n, int(0.014 * SR))
    ct = np.arange(cn, dtype=np.float64) / SR
    click = sa._bp(rng.standard_normal((cn, 1)), 1350.0, 4200.0, order=2)[:, 0] * np.exp(-ct * 220.0) * 0.28
    sig[:cn] += click

    return _pan_stereo(sig, pan) * 0.78


def synth_hyoshigi(double: bool = False, pan: float = 0.12, seed: int = 31) -> np.ndarray:
    """Crisp wooden hyoshigi (拍子木) Kabuki/anime clack: 'KAN!' or 'KAN-KAN!'."""
    def _one_clack(s_seed: int, pitch_mul: float = 1.0) -> np.ndarray:
        n = int(0.16 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        rng = np.random.default_rng(s_seed)
        # Modal resonant oak-block frequencies (punchy on phone speakers!)
        modes = [
            (1340.0 * pitch_mul, 42.0, 0.58),
            (2180.0 * pitch_mul, 55.0, 0.44),
            (3420.0 * pitch_mul, 78.0, 0.26),
            (720.0 * pitch_mul, 38.0, 0.22),
        ]
        sig = np.zeros(n, dtype=np.float64)
        for f, dec, amp in modes:
            sig += amp * np.sin(2 * np.pi * f * t) * np.exp(-t * dec)
        snap = sa._bp(rng.standard_normal((n, 1)), 1100.0, 4600.0, order=2)[:, 0] * np.exp(-t * 180.0) * 0.48
        sig = (sig + snap) * (1.0 - np.exp(-t * 900.0))
        return _pan_stereo(sig, pan)

    if not double:
        return _one_clack(seed, 1.0)
    out = np.zeros((int(0.38 * SR), 2), dtype=np.float64)
    sa._place(out, _one_clack(seed, 0.98), 0.0, gain=0.92)
    sa._place(out, _one_clack(seed + 1, 1.04), 0.145, gain=1.0)
    return out


def synth_taiko(pitch_hz: float = 86.0, dur_s: float = 0.62, accent: float = 1.0, seed: int = 41) -> np.ndarray:
    """Resonant Japanese taiko 'DON!' with pitch drop + phone-audible bachi skin transient."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)

    f_drop = pitch_hz + (pitch_hz * 1.65) * np.exp(-t * 19.0)
    ph = np.cumsum(f_drop / SR)
    body = (
        0.78 * np.sin(2 * np.pi * ph) * np.exp(-t * 5.2)
        + 0.36 * np.sin(2 * np.pi * (f_drop * 1.58) * t) * np.exp(-t * 9.8)
        + 0.22 * np.sin(2 * np.pi * (f_drop * 2.42) * t) * np.exp(-t * 16.0)
    )
    # Crisp wood/skin transient (320-1600 Hz so iPhone speakers feel the DON!)
    skin = sa._bp(rng.standard_normal((n, 1)), 280.0, 1650.0, order=2)[:, 0] * np.exp(-t * 48.0) * 0.52
    sig = np.tanh((body + skin) * 1.25) * (1.0 - np.exp(-t * 480.0)) * accent
    return np.column_stack([sig, sig * 0.97])


def synth_tsuzumi(dur_s: float = 0.30, pan: float = -0.10, seed: int = 53) -> np.ndarray:
    """Iconic Kabuki-anime tsuzumi hourglass hand-drum 'PON!' (upward pitch scoop)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)

    # Signature upward tension squeeze scoop: 255 Hz -> 420 Hz
    f_t = 255.0 + 165.0 * (1.0 - np.exp(-t * 22.0))
    ph = np.cumsum(f_t / SR)
    drum = (
        0.72 * np.sin(2 * np.pi * ph) * np.exp(-t * 10.5)
        + 0.30 * np.sin(4 * np.pi * ph) * np.exp(-t * 17.0)
    )
    slap = sa._bp(rng.standard_normal((n, 1)), 600.0, 2600.0, order=2)[:, 0] * np.exp(-t * 95.0) * 0.38
    sig = (drum + slap) * (1.0 - np.exp(-t * 600.0))
    return _pan_stereo(sig, pan) * 0.92


def synth_kira_kira(notes_hz: list[float], step_s: float = 0.044, tail_s: float = 0.75) -> np.ndarray:
    """Explosive shoujo anime kira-kira celesta/harp pentatonic sparkle glissando."""
    dur = step_s * len(notes_hz) + tail_s
    n = int(round(dur * SR))
    out = np.zeros((n, 2), dtype=np.float64)
    for i, f in enumerate(notes_hz):
        ln = int(round(tail_s * SR))
        t = np.arange(ln, dtype=np.float64) / SR
        # Sparkling bell-celesta overtones (1x, 2x, 3x + subtle 4.02x shimmer)
        tone = (
            0.55 * np.sin(2 * np.pi * f * t) * np.exp(-t * 4.5)
            + 0.28 * np.sin(4 * np.pi * f * t) * np.exp(-t * 7.5)
            + 0.14 * np.sin(6 * np.pi * f * t) * np.exp(-t * 12.0)
            + 0.08 * np.sin(2 * np.pi * (f * 4.02) * t) * np.exp(-t * 16.0)
        ) * (1.0 - np.exp(-t * 320.0))
        pan = -0.55 + 1.10 * (i / max(1, len(notes_hz) - 1))
        sa._place(out, _pan_stereo(tone, pan), i * step_s, gain=0.62)
    return out


def synth_furin(dur_s: float = 1.25, seed: int = 61) -> np.ndarray:
    """Delicate Japanese glass wind chime (風鈴) shimmer."""
    n = int(round(dur_s * SR))
    out = np.zeros((n, 2), dtype=np.float64)
    rng = np.random.default_rng(seed)
    strikes = [(0.0, 2349.32, -0.35), (0.14, 2959.96, 0.30), (0.31, 3520.00, -0.15), (0.52, 2637.02, 0.40)]
    for ts, f0, pan in strikes:
        ln = int(0.65 * SR)
        t = np.arange(ln, dtype=np.float64) / SR
        bell = (
            0.50 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 6.0)
            + 0.25 * np.sin(2 * np.pi * (f0 * 1.58) * t + rng.uniform(0, 3)) * np.exp(-t * 9.5)
            + 0.12 * np.sin(2 * np.pi * (f0 * 2.27) * t) * np.exp(-t * 14.0)
        ) * (1.0 - np.exp(-t * 400.0))
        sa._place(out, _pan_stereo(bell, pan), ts, gain=0.30)
    return out


def synth_shakuhachi_breath(freq_hz: float, dur_s: float = 1.8, pan: float = 0.08, seed: int = 71) -> np.ndarray:
    """Very light breathy Japanese bamboo shakuhachi undertone for calm brain section."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    vib = 1.0 + 0.007 * np.sin(2 * np.pi * 4.8 * t) * np.clip(t / 0.4, 0, 1)
    ph = np.cumsum((freq_hz * vib) / SR)
    flute = (0.72 * np.sin(2 * np.pi * ph) + 0.20 * np.sin(4 * np.pi * ph) + 0.08 * np.sin(6 * np.pi * ph))
    breath = sa._bp(rng.standard_normal((n, 1)), freq_hz * 1.4, min(4200.0, freq_hz * 5.2), order=2)[:, 0] * 0.24
    env = np.sin(np.pi * np.clip(t / dur_s, 0, 1)) ** 0.7
    return _pan_stereo((flute + breath) * env, pan) * 0.28


def synth_temple_gong_gaan(dur_s: float = 1.95, seed: int = 89) -> np.ndarray:
    """Iconic Japanese anime shock 'GAAN!!' — heavy temple bell/gong + deep taiko DON + Hirajoshi koto slam."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    out = np.zeros((n, 2), dtype=np.float64)

    # 1. Heavy Japanese bonsho temple bell / bronze gong (inharmonic beating partials)
    partials = [
        (146.83, 1.4, 0.55),   # D3 dark bronze fundamental
        (220.80, 1.9, 0.42),   # slightly detuned 5th beat
        (311.13, 2.3, 0.36),   # Eb4 minor-2nd tension partial!
        (468.50, 3.1, 0.28),   # Bb4 inharmonic shimmer
        (718.00, 4.4, 0.20),
        (1185.0, 6.2, 0.14),
        (1740.0, 8.8, 0.10),
    ]
    gong_l = np.zeros(n, dtype=np.float64)
    gong_r = np.zeros(n, dtype=np.float64)
    for idx, (f, dec, amp) in enumerate(partials):
        beat = 1.0 + 0.18 * np.sin(2 * np.pi * (3.2 + idx * 0.7) * t)
        gong_l += amp * beat * np.sin(2 * np.pi * f * t) * np.exp(-t * dec)
        gong_r += amp * beat * np.sin(2 * np.pi * (f * 1.004) * t + 0.4) * np.exp(-t * dec)
    gong = np.tanh(np.column_stack([gong_l, gong_r]) * 1.35) * (1.0 - np.exp(-t * 280.0))[:, None]
    sa._place(out, gong, 0.0, gain=0.88)

    # 2. Deep resonant taiko 'DON!' right at 0.00s
    sa._place(out, synth_taiko(pitch_hz=76.0, dur_s=0.78, accent=1.05, seed=seed), 0.0, gain=0.95)

    # 3. Rapid downward Hirajoshi koto/shamisen slam (D5 -> Bb4 -> A4 -> G4 -> Eb4 -> D4)
    slam = [HIRA["D5"], HIRA["Bb4"], HIRA["A4"], HIRA["G4"], HIRA["Eb4"], HIRA["D4"]]
    for i, f in enumerate(slam):
        sa._place(out, synth_koto(f, dur_s=0.45, pan=-0.45 + 0.18 * i, seed=seed + i), 0.02 + i * 0.032, gain=0.75)

    return out


def cue_comical_pu_toot(dur_s: float = 0.46, seed: int = 15) -> np.ndarray:
    """Short comical anime 'pu!' muffled couch toot (300-1700 Hz crisp phone-speaker hook)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)

    # Playful descending bubbly 'pu!' squeak-toot
    f_t = 215.0 + 58.0 * np.sin(2 * np.pi * 21.0 * t) * np.exp(-u * 2.4) - 65.0 * u
    ph = np.cumsum(np.maximum(85.0, f_t) / SR)
    buzz = np.tanh((np.sin(2 * np.pi * ph) + 0.55 * np.sin(4 * np.pi * ph) + 0.30 * np.sin(6 * np.pi * ph)) * 1.55)
    buzz = sa._bp(np.column_stack([buzz, buzz * 0.95]), 260.0, 1550.0, order=3)
    env = (np.sin(np.pi * np.clip(u, 0, 1)) ** 0.5) * np.exp(-u * 1.4)
    puff = sa._bp(rng.standard_normal((n, 2)), 420.0, 1900.0, order=2) * np.exp(-u * 5.0)[:, None] * 0.38
    return buzz * env[:, None] * 0.90 + puff


def cue_sniff_short(dur_s: float = 0.20, pitch_scale: float = 1.0, seed: int = 21) -> np.ndarray:
    """Quick anime nose sniff."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    air = sa._bp(rng.standard_normal((n, 2)), 620.0 * pitch_scale, min(4200.0, 2400.0 * pitch_scale), order=3)
    env = np.sin(np.pi * np.clip(u, 0, 1)) ** 1.15
    return air * env[:, None] * 0.56


def cue_bubble_pops(dur_s: float = 1.55, seed: int = 32) -> np.ndarray:
    """Playful Cells-at-Work effervescent gas bubble pops."""
    n = int(round(dur_s * SR))
    rng = np.random.default_rng(seed)
    out = np.zeros((n, 2), dtype=np.float64)
    times = [0.05, 0.22, 0.39, 0.58, 0.77, 0.96, 1.16, 1.35]
    for i, ts in enumerate(times):
        pn = int(0.08 * SR)
        pt = np.arange(pn, dtype=np.float64) / SR
        f0 = 380.0 + (i % 4) * 145.0 + float(rng.uniform(-25, 25))
        f_pop = f0 + 640.0 * (1.0 - np.exp(-pt * 40.0))
        sig = np.sin(2 * np.pi * np.cumsum(f_pop / SR)) * np.exp(-pt * 32.0) * 0.44
        sa._place(out, _pan_stereo(sig, -0.45 + 0.9 * (i / max(1, len(times) - 1))), ts, gain=0.82)
    return out


def build_japanese_anime_score() -> np.ndarray:
    """Compose the full 15.000s Japanese/Anime comedy-science score synced to all 5 transitions."""
    n = int(round(DURATION_S * SR))
    bed = np.zeros((n, 2), dtype=np.float64)

    # ------------------------------------------------------------------
    # 1. 0.00 - 1.40s (ぷっ): Cheeky tiptoeing shamisen/koto + pu! toot + hyoshigi
    # ------------------------------------------------------------------
    sa._place(bed, cue_comical_pu_toot(dur_s=0.42, seed=15), 0.06, gain=0.95)
    tiptoe = [
        (0.02, YO["D4"], 0.24, -0.25),
        (0.28, YO["E4"], 0.24, 0.20),
        (0.52, YO["G4"], 0.24, -0.20),
        (0.76, YO["A4"], 0.24, 0.25),
        (0.98, YO["G4"], 0.26, -0.15),
    ]
    for idx, (ts, f, d, pan) in enumerate(tiptoe):
        sa._place(bed, synth_shamisen(f, dur_s=d, bachi_slap=0.45, pan=pan, seed=100 + idx), ts, gain=0.72)
    sa._place(bed, synth_hyoshigi(double=False, pan=0.22, seed=110), 0.52, gain=0.78)
    sa._place(bed, cue_sniff_short(dur_s=0.20, pitch_scale=1.0, seed=21), 1.15, gain=0.72)

    # ------------------------------------------------------------------
    # 2. 1.40 - 2.79s (キラッ): Explosive shoujo kira-kira + Yo koto arpeggio + furin chimes
    # ------------------------------------------------------------------
    kira_notes = [YO["D5"], YO["E5"], YO["G5"], YO["A5"], YO["B5"], YO["D6"], YO["E6"], YO["G6"]]
    sa._place(bed, synth_kira_kira(kira_notes, step_s=0.042, tail_s=0.82), 1.38, gain=0.95)
    bliss_koto = [
        (1.42, YO["D4"], 0.85, -0.35),
        (1.56, YO["A4"], 0.80, 0.30),
        (1.72, YO["B4"], 0.80, -0.25),
        (1.90, YO["D5"], 0.85, 0.25),
        (2.12, YO["E5"], 0.78, -0.20),
        (2.36, YO["G5"], 0.70, 0.30),
        (2.54, YO["A5"], 0.55, -0.15),
    ]
    for idx, (ts, f, d, pan) in enumerate(bliss_koto):
        sa._place(bed, synth_koto(f, dur_s=d, pan=pan, seed=200 + idx), ts, gain=0.78)
    sa._place(bed, synth_furin(dur_s=1.15, seed=220), 1.52, gain=0.85)
    sa._place(bed, synth_taiko(pitch_hz=110.0, dur_s=0.38, accent=0.55, seed=225), 1.42, gain=0.55)

    # ------------------------------------------------------------------
    # 3. 2.79s (Sakura petal burst cut) -> 4.55s: Koto gliss + hyoshigi + Cells-at-Work science groove
    # ------------------------------------------------------------------
    gliss = [YO["D4"], YO["E4"], YO["G4"], YO["A4"], YO["B4"], YO["D5"], YO["E5"]]
    for i, f in enumerate(gliss):
        sa._place(bed, synth_koto(f, dur_s=0.32, pan=-0.5 + 0.16 * i, seed=250 + i), 2.66 + i * 0.022, gain=0.68)
    sa._place(bed, synth_hyoshigi(double=False, pan=0.15, seed=260), 2.79, gain=0.92)
    sa._place(bed, cue_bubble_pops(dur_s=1.55, seed=32), 2.88, gain=0.76)

    # Bouncy Yo-scale science groove (koto + shamisen + light taiko pulse)
    groove = [
        (2.85, YO["D5"], "koto", -0.30),
        (3.05, YO["A4"], "sham", 0.25),
        (3.25, YO["B4"], "koto", -0.20),
        (3.45, YO["D5"], "sham", 0.30),
        (3.65, YO["E5"], "koto", -0.25),
        (3.85, YO["D5"], "sham", 0.20),
        (4.05, YO["B4"], "koto", -0.30),
        (4.25, YO["A4"], "sham", 0.25),
    ]
    for idx, (ts, f, inst, pan) in enumerate(groove):
        if inst == "koto":
            sa._place(bed, synth_koto(f, dur_s=0.36, pan=pan, seed=300 + idx), ts, gain=0.74)
        else:
            sa._place(bed, synth_shamisen(f, dur_s=0.28, bachi_slap=0.38, pan=pan, seed=320 + idx), ts, gain=0.68)
    for ts in (2.85, 3.25, 3.65, 4.05):
        sa._place(bed, synth_taiko(pitch_hz=96.0, dur_s=0.30, accent=0.62, seed=340), ts, gain=0.58)

    # ------------------------------------------------------------------
    # 4. 4.40 - 6.00s (ビビッ): Sharp shamisen bachi slap + rapid koto tremolo + tight taiko taps
    # ------------------------------------------------------------------
    sa._place(bed, synth_shamisen(YO["D5"], dur_s=0.45, bend_semi=2.0, bachi_slap=0.82, pan=0.0, seed=400), 4.42, gain=0.95)
    sa._place(bed, synth_taiko(pitch_hz=104.0, dur_s=0.35, accent=0.85, seed=405), 4.42, gain=0.78)
    sa._place(bed, synth_kira_kira([YO["A5"], YO["D6"], YO["E6"]], step_s=0.035, tail_s=0.55), 4.44, gain=0.70)

    # Rapid energetic koto tremolo + tight taiko taps building to 6.00s shutter cut
    trem_notes = [YO["A4"], YO["B4"], YO["D5"], YO["E5"], YO["D5"], YO["E5"], YO["G5"], YO["A5"], YO["G5"], YO["A5"]]
    for i, f in enumerate(trem_notes):
        ts = 4.62 + i * 0.125
        sa._place(bed, synth_koto(f, dur_s=0.28, pan=-0.35 if i % 2 == 0 else 0.35, seed=420 + i), ts, gain=0.72)
        if i % 2 == 0:
            sa._place(bed, synth_taiko(pitch_hz=108.0 + i * 3.0, dur_s=0.22, accent=0.58, seed=440 + i), ts, gain=0.56)

    # ------------------------------------------------------------------
    # 5. 6.00 - 9.42s (ふわ〜): Crisp hyoshigi single-clack -> soothing Yo koto + furin + light shakuhachi
    # ------------------------------------------------------------------
    sa._place(bed, synth_hyoshigi(double=False, pan=-0.10, seed=500), 6.00, gain=0.94)
    sa._place(bed, synth_shakuhachi_breath(YO["D5"], dur_s=2.40, pan=0.14, seed=505), 6.18, gain=0.78)
    sa._place(bed, synth_shakuhachi_breath(YO["A4"], dur_s=1.50, pan=-0.14, seed=506), 7.90, gain=0.72)
    sa._place(bed, synth_furin(dur_s=1.35, seed=510), 6.25, gain=0.82)
    sa._place(bed, synth_furin(dur_s=1.25, seed=511), 7.85, gain=0.86)

    calm_melody = [
        (6.08, YO["D5"], 0.95, -0.25),
        (6.48, YO["B4"], 0.90, 0.20),
        (6.88, YO["A4"], 0.95, -0.20),
        (7.28, YO["G4"], 0.95, 0.25),
        (7.70, YO["A4"], 0.95, -0.25),
        (8.10, YO["B4"], 0.90, 0.20),
        (8.52, YO["D5"], 0.95, -0.15),
        (8.94, YO["E5"], 0.72, 0.20),
    ]
    for idx, (ts, f, d, pan) in enumerate(calm_melody):
        sa._place(bed, synth_koto(f, dur_s=d, bend_semi=0.0 if idx % 3 else 1.0, pan=pan, seed=530 + idx), ts, gain=0.82)
        if idx % 2 == 0:
            sa._place(bed, synth_koto(f * 0.5, dur_s=1.05, pan=-pan, seed=560 + idx), ts, gain=0.52)

    # ------------------------------------------------------------------
    # 6. 9.42 - 10.58s (ドキッ, Stink whip-in): Tsuzumi 'PON!' + heartbeat taiko + rising Hirajoshi shamisen
    # ------------------------------------------------------------------
    sa._place(bed, synth_tsuzumi(dur_s=0.30, pan=-0.12, seed=600), 9.42, gain=1.05)
    sa._place(bed, synth_taiko(pitch_hz=78.0, dur_s=0.36, accent=0.86, seed=605), 9.68, gain=0.82)
    sa._place(bed, synth_taiko(pitch_hz=84.0, dur_s=0.34, accent=0.92, seed=606), 10.06, gain=0.88)
    sa._place(bed, cue_sniff_short(dur_s=0.20, pitch_scale=1.22, seed=66), 10.28, gain=0.78)

    # Rising Hirajoshi / In scale shamisen slide (abrupt dark scale shift!)
    hira_rise = [
        (9.50, HIRA["D4"], 1.0),
        (9.72, HIRA["Eb4"], 0.0),
        (9.92, HIRA["G4"], 0.0),
        (10.12, HIRA["A4"], 1.0),
        (10.30, HIRA["Bb4"], 1.5),
    ]
    for idx, (ts, f, bend) in enumerate(hira_rise):
        sa._place(bed, synth_shamisen(f, dur_s=0.28, bend_semi=bend, bachi_slap=0.58, pan=-0.2 + 0.1 * idx, seed=620 + idx), ts, gain=0.84)

    # ------------------------------------------------------------------
    # 7. 10.58 - 13.50s (ガーン!!, Impact cut): Iconic GAAN!! temple gong + taiko DON + Hirajoshi panic + hyoshigi
    #    ZERO Western siren!
    # ------------------------------------------------------------------
    # Tiny 0.06s dramatic inhale tuck right before GAAN!!
    i0, i1 = int(10.51 * SR), int(10.57 * SR)
    bed[i0:i1] *= 0.30

    sa._place(bed, synth_temple_gong_gaan(dur_s=2.10, seed=700), 10.58, gain=0.98)

    # Frantic Hirajoshi shamisen stabs + rapid hyoshigi clacks + taiko punches (10.95 - 13.38s)
    panic_notes = [
        (10.96, HIRA["Eb5"], -0.35),
        (11.16, HIRA["D5"], 0.35),
        (11.36, HIRA["Bb4"], -0.30),
        (11.56, HIRA["A4"], 0.30),
        (11.76, HIRA["G4"], -0.35),
        (11.96, HIRA["Eb4"], 0.35),
        (12.16, HIRA["D4"], -0.25),
        (12.36, HIRA["Eb4"], 0.25),
        (12.56, HIRA["Bb4"], -0.30),
        (12.76, HIRA["A4"], 0.30),
        (12.96, HIRA["Eb4"], -0.20),
        (13.16, HIRA["D4"], 0.20),
    ]
    for idx, (ts, f, pan) in enumerate(panic_notes):
        sa._place(bed, synth_shamisen(f, dur_s=0.24, bend_semi=-1.0 if idx % 3 == 0 else 0.0, bachi_slap=0.65, pan=pan, seed=720 + idx), ts, gain=0.78)
    for idx, ts in enumerate((11.08, 11.48, 11.88, 12.28, 12.68, 13.08)):
        sa._place(bed, synth_hyoshigi(double=False, pan=0.25 if idx % 2 == 0 else -0.25, seed=760 + idx), ts, gain=0.76)
    for idx, ts in enumerate((11.26, 12.06, 12.86)):
        sa._place(bed, synth_taiko(pitch_hz=82.0, dur_s=0.40, accent=0.82, seed=780 + idx), ts, gain=0.74)

    # ------------------------------------------------------------------
    # 8. 13.50 - 15.00s (Match-cut loop): Crisp hyoshigi double-clack + resolving Yo koto turnaround -> 0.00s
    # ------------------------------------------------------------------
    sa._place(bed, synth_hyoshigi(double=True, pan=0.05, seed=800), 13.50, gain=0.96)
    turnaround = [
        (13.68, YO["A4"], 0.55, -0.25),
        (13.86, YO["B4"], 0.55, 0.20),
        (14.04, YO["D5"], 0.62, -0.15),
        (14.24, YO["A4"], 0.52, 0.20),
        (14.44, YO["G4"], 0.50, -0.20),
        (14.64, YO["E4"], 0.45, 0.15),
        (14.82, YO["D4"], 0.28, 0.0),
    ]
    for idx, (ts, f, d, pan) in enumerate(turnaround):
        sa._place(bed, synth_koto(f, dur_s=d, pan=pan, seed=820 + idx), ts, gain=0.82)
    sa._place(bed, synth_furin(dur_s=0.95, seed=840), 13.85, gain=0.58)

    # Warm D2 (73.42 Hz) o-daiko low-end anchor keeps mid-band balanced at -21..-22 dBFS & zero < -35 dB dips
    t_all = np.arange(n, dtype=np.float64) / SR
    sub_daiko = np.sin(2 * np.pi * 73.42 * t_all) * (0.18 + 0.06 * np.sin(2 * np.pi * 1.2 * t_all))
    bed += np.column_stack([sub_daiko, sub_daiko])
    return sa.ensure_bed_floor(bed, floor_db=-26.0, base_hz=73.42, seed=55)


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
    parser = argparse.ArgumentParser(description="Build & master Ep 05 v4.1 Japanese/Anime audio score.")
    parser.add_argument("--out", default=str(ROOT / "tmp" / "ep05_audio" / "ep05_final_mix.wav"))
    parser.add_argument("--mid-lift-db", type=float, default=-2.5)
    parser.add_argument("--sub-trim-db", type=float, default=4.5)
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--target-lra", type=float, default=2.2)
    parser.add_argument("--tp-db", type=float, default=-1.5)
    parser.add_argument("--synth-only", action="store_true", help="Build score without Flow raw MP4 foley")
    args = parser.parse_args()

    out_mix = Path(args.out)
    work = out_mix.parent
    work.mkdir(parents=True, exist_ok=True)
    raw = ROOT / "assets" / "flow_raw"

    bed = build_japanese_anime_score()
    synth_wav = work / "ep05_synth_bed.wav"
    sf.write(str(synth_wav), sa.soft_limit(bed), SR, subtype="PCM_16")

    # Subtle speed-matched Flow native foley underneath the Japanese score
    foley_paths: list[Path] = []
    if not args.synth_only:
        foley_specs = [
            ("f1", raw / "ep05_shot1_jay_own_scent_bliss.mp4",
             "atrim=0.00:4.65,asetpts=PTS-STARTPTS,atempo=1.6657,highpass=f=180,lowpass=f=3400,volume=-11dB,afade=t=out:st=2.55:d=0.24,apad=pad_dur=13,atrim=0:15.000"),
            ("f2", raw / "ep05_shot2_99_vs_1_percent_gas.mp4",
             "atrim=1.30:6.50,asetpts=PTS-STARTPTS,atempo=1.6208,highpass=f=160,lowpass=f=3200,volume=-12dB,afade=t=in:st=0:d=0.06,afade=t=out:st=2.95:d=0.25,adelay=2792|2792,apad=pad_dur=10,atrim=0:15.000"),
            ("f3", raw / "ep05_shot3_brain_familiar_filter.mp4",
             "atrim=0.00:5.80,asetpts=PTS-STARTPTS,atempo=1.6976,highpass=f=160,lowpass=f=3000,volume=-12dB,afade=t=in:st=0:d=0.06,afade=t=out:st=3.15:d=0.25,adelay=6000|6000,apad=pad_dur=7,atrim=0:15.000"),
            ("f4b", raw / "ep05_shot4_friend_fart_anime_shock.mp4",
             "atrim=1.85:6.15,asetpts=PTS-STARTPTS,atempo=1.4743,highpass=f=150,lowpass=f=3200,volume=-11dB,afade=t=in:st=0:d=0.04,afade=t=out:st=2.65:d=0.25,adelay=10583|10583,apad=pad_dur=3,atrim=0:15.000"),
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
