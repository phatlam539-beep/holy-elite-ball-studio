#!/usr/bin/env python3
"""Build Ep 05 v4.1 15.000s (48000 Hz stereo) Original Epic Anime OP x Japanese Comedy-Science Score.

100% original synthesis matched to measured 04_brain/anime_op_audio_dna.json acoustic profile:
- Tempo: 156 BPM driving J-Anime OP feel (~4.7 onsets/s, tight rock/anime drums + epic fills)
- Spectral curve: ~17% Sub (20-80Hz) + ~29% Low (80-250Hz) + ~47% Mid (250-2500Hz) + ~7% Presence + ~1% Air
- Harmonic grammar: Japanese Yo pentatonic + J-Anime Odo shinko (IVmaj7 -> V7 -> iii7 -> vi7) for playful/bliss/science;
  violent switch to Epic Anime Minor / Hirajoshi (D-Eb-G-A-Bb) for danger/shock (9.42-13.50s) with Sawano drop at 10.58s.
- ZERO 8-bit chiptune, ZERO sleepy Western lo-fi electric piano pads, ZERO Western siren, ZERO copied melodies.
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
BPM = 156.0
BEAT = 60.0 / BPM        # 0.3846s
EIGHTH = BEAT * 0.5      # 0.1923s
SIXTEENTH = BEAT * 0.25  # 0.0962s

# Notes (D Major / Yo scale + D Minor / Hirajoshi)
N = {
    "D2": 73.42, "Eb2": 77.78, "F#2": 92.50, "G2": 98.00, "A2": 110.00, "Bb2": 116.54, "B2": 123.47,
    "C3": 130.81, "D3": 146.83, "Eb3": 155.56, "E3": 164.81, "F3": 174.61, "F#3": 185.00,
    "G3": 196.00, "A3": 220.00, "Bb3": 233.08, "B3": 246.94,
    "C#4": 277.18, "D4": 293.66, "Eb4": 311.13, "E4": 329.63, "F4": 349.23, "F#4": 369.99,
    "G4": 392.00, "A4": 440.00, "Bb4": 466.16, "B4": 493.88,
    "C5": 523.25, "C#5": 554.37, "D5": 587.33, "Eb5": 622.25, "E5": 659.25, "F5": 698.46,
    "F#5": 739.99, "G5": 783.99, "A5": 880.00, "Bb5": 932.33, "B5": 987.77,
    "D6": 1174.66, "E6": 1318.51, "G6": 1567.98,
}


def _pan(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    p = float(np.clip(pan, -1.0, 1.0))
    return np.column_stack([mono * np.sqrt(0.5 * (1.0 - p)), mono * np.sqrt(0.5 * (1.0 + p))])


# ==================== ROCK / ANIME OP DRUMS ====================
def synth_kick(dur_s: float = 0.24, punch: float = 1.0, seed: int = 1) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    f = 48.0 + 115.0 * np.exp(-t * 36.0)
    ph = np.cumsum(f / SR)
    body = np.sin(2 * np.pi * ph) * np.exp(-t * 14.0) * 0.92
    click = sa._bp(rng.standard_normal((n, 1)), 1800.0, 4600.0, order=2)[:, 0] * np.exp(-t * 140.0) * 0.34
    sig = np.tanh((body + click) * 1.25) * punch
    return np.column_stack([sig, sig])


def synth_snare(dur_s: float = 0.22, accent: float = 1.0, seed: int = 2) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    f_body = 185.0 + 95.0 * np.exp(-t * 48.0)
    body = np.sin(2 * np.pi * np.cumsum(f_body / SR)) * np.exp(-t * 22.0) * 0.52
    wires = sa._bp(rng.standard_normal((n, 2)), 950.0, 6200.0, order=2) * np.exp(-t * 18.0)[:, None] * 0.62
    room = sa._bp(rng.standard_normal((n, 2)), 450.0, 2800.0, order=2) * np.exp(-t * 9.5)[:, None] * 0.20
    sig = np.tanh((np.column_stack([body, body]) + wires + room) * 1.2) * accent
    return sig


def synth_hihat(open_hat: bool = False, pan: float = 0.22, seed: int = 3) -> np.ndarray:
    dur_s = 0.24 if open_hat else 0.065
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    dec = 12.0 if open_hat else 68.0
    sig = sa._bp(rng.standard_normal((n, 1)), 6200.0, 13200.0, order=3)[:, 0] * np.exp(-t * dec) * 0.30
    return _pan(sig, pan)


def synth_crash(dur_s: float = 1.45, seed: int = 4) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal((n, 2))
    shimmer = sa._bp(raw, 3400.0, 12800.0, order=2) * np.exp(-t * 2.6)[:, None] * 0.36
    bite = sa._bp(raw, 1400.0, 4200.0, order=2) * np.exp(-t * 6.5)[:, None] * 0.22
    return (shimmer + bite) * (1.0 - np.exp(-t * 260.0))[:, None]


# ==================== SAWANO ORCHESTRA / ANIME OP INSTRUMENTS ====================
def synth_anime_piano(freq_hz: float, dur_s: float = 0.55, pan: float = 0.0, seed: int = 10) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    sig = (
        0.55 * np.sin(2 * np.pi * freq_hz * t) * np.exp(-t * 3.8)
        + 0.32 * np.sin(4 * np.pi * freq_hz * t + 0.1) * np.exp(-t * 5.6)
        + 0.18 * np.sin(6 * np.pi * freq_hz * t + 0.2) * np.exp(-t * 8.2)
        + 0.10 * np.sin(8 * np.pi * freq_hz * t) * np.exp(-t * 12.0)
        + 0.05 * np.sin(10 * np.pi * freq_hz * t) * np.exp(-t * 16.0)
    )
    hammer = sa._bp(rng.standard_normal((n, 1)), 1200.0, 4500.0, order=2)[:, 0] * np.exp(-t * 160.0) * 0.18
    sig = (sig + hammer) * (1.0 - np.exp(-t * 480.0))
    return _pan(sig, pan) * 0.72


def _saw_osc(freq_hz: float, t: np.ndarray, harmonics: int = 8) -> np.ndarray:
    out = np.zeros_like(t)
    for k in range(1, harmonics + 1):
        if freq_hz * k < SR * 0.42:
            out += (1.0 / k) * np.sin(2 * np.pi * freq_hz * k * t)
    return out * 0.58


def synth_driving_bass(freq_hz: float, dur_s: float = 0.38, grit: float = 1.55) -> np.ndarray:
    """Punchy Sawano / anime-rock synth bass locking Sub 20-80Hz + Low 80-250Hz DNA."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    sub = np.sin(2 * np.pi * freq_hz * t) * 0.72
    saw = (_saw_osc(freq_hz, t, 6) + _saw_osc(freq_hz * 1.004, t, 5)) * 0.45
    raw = np.tanh((sub + saw) * grit)
    flt = sa._lp(np.column_stack([raw, raw * 0.98]), 420.0, order=3)
    env = (1.0 - np.exp(-t * 220.0)) * np.exp(-t * (1.8 / max(dur_s, 0.15)))
    return flt * env[:, None] * 0.78


def synth_sawano_brass_stab(notes_hz: list[float], dur_s: float = 0.75) -> np.ndarray:
    """Massive detuned Sawano-style orchestral brass + supersaw chord stab."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    l_ch = np.zeros(n, dtype=np.float64)
    r_ch = np.zeros(n, dtype=np.float64)
    for f in notes_hz:
        # 3-voice detuned horn/supersaw cluster
        l_ch += _saw_osc(f * 0.996, t, 9) + 0.7 * _saw_osc(f, t, 7)
        r_ch += _saw_osc(f * 1.004, t, 9) + 0.7 * _saw_osc(f * 1.001, t, 7)
    st = np.column_stack([l_ch, r_ch]) / max(1.0, len(notes_hz) * 0.85)
    # Brassy bite + warm low-mid body
    body = sa._lp(st, 2200.0, order=2)
    bite = sa._bp(st, 900.0, 4200.0, order=2) * np.exp(-t * 4.5)[:, None] * 0.55
    env = (1.0 - np.exp(-t * 95.0)) * np.exp(-t * 2.2)
    return np.tanh((body + bite) * 1.35) * env[:, None] * 0.78


def synth_epic_strings(notes_hz: list[float], dur_s: float = 1.2, staccato: bool = False) -> np.ndarray:
    """Lush detuned anime string section (swell or rapid staccato ostinato)."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    l_ch = np.zeros(n, dtype=np.float64)
    r_ch = np.zeros(n, dtype=np.float64)
    for idx, f in enumerate(notes_hz):
        vib = 1.0 + 0.0035 * np.sin(2 * np.pi * (5.2 + 0.3 * idx) * t)
        ph_l = np.cumsum((f * 0.997 * vib) / SR)
        ph_r = np.cumsum((f * 1.003 * vib) / SR)
        for k in range(1, 6):
            l_ch += (1.0 / (k ** 1.15)) * np.sin(2 * np.pi * k * ph_l)
            r_ch += (1.0 / (k ** 1.15)) * np.sin(2 * np.pi * k * ph_r + 0.5)
    st = sa._bp(np.column_stack([l_ch, r_ch]), 180.0, 4200.0, order=2) / max(1.0, len(notes_hz) * 0.9)
    if staccato:
        env = (1.0 - np.exp(-t * 180.0)) * np.exp(-t * 11.0)
    else:
        env = (1.0 - np.exp(-t * 9.0)) * np.sin(np.pi * np.clip(t / dur_s, 0, 1)) ** 0.45
    return st * env[:, None] * 0.56


def synth_sawano_riser(dur_s: float = 1.08, seed: int = 77) -> np.ndarray:
    """Tension noise + rising pitch-bent brass Sawano riser leading into the 10.58s drop."""
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal((n, 2))
    lo = sa._bp(raw, 250.0, 1200.0, order=2) * (1.0 - u)[:, None]
    hi = sa._bp(raw, 1200.0, 5600.0, order=2) * (u ** 1.5)[:, None]
    # Rising detuned brass octave bend D3 -> D4
    f_r = 146.83 * (2.0 ** u)
    ph = np.cumsum(f_r / SR)
    brass = np.tanh((np.sin(2 * np.pi * ph) + 0.5 * np.sin(4 * np.pi * ph) + 0.3 * np.sin(6 * np.pi * ph)) * 1.4)
    env = (u ** 1.8) * (1.0 - np.exp(-(dur_s - t) * 90.0))
    return (lo * 0.35 + hi * 0.55 + np.column_stack([brass, brass * 0.96]) * 0.52) * env[:, None] * 0.78


# ==================== JAPANESE COMEDY-SCIENCE TIMBRES ====================
def synth_shamisen(freq_hz: float, dur_s: float = 0.32, bend_semi: float = 0.0, bachi: float = 0.45, pan: float = 0.0, seed: int = 11) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    f_t = freq_hz * (1.0 + (2.0 ** (bend_semi / 12.0) - 1.0) * (1.0 - np.exp(-t * 14.0))) if abs(bend_semi) > 1e-4 else np.full(n, freq_hz)
    ph = np.cumsum(f_t / SR)
    sig = (
        0.58 * np.sin(2 * np.pi * ph) * np.exp(-t * 7.2)
        + 0.40 * np.sin(4 * np.pi * ph + 0.3) * np.exp(-t * 10.0)
        + 0.26 * np.sin(6 * np.pi * ph + 0.8) * np.exp(-t * 14.0)
    )
    sig = np.tanh(sig * 1.45) * (1.0 - np.exp(-t * 550.0))
    sn = min(n, int(0.025 * SR))
    st = np.arange(sn, dtype=np.float64) / SR
    sig[:sn] += sa._bp(rng.standard_normal((sn, 1)), 820.0, 3600.0, order=2)[:, 0] * np.exp(-st * 130.0) * bachi
    return _pan(sig, pan) * 0.76


def synth_koto(freq_hz: float, dur_s: float = 0.65, pan: float = 0.0, seed: int = 23) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    sig = (
        0.64 * np.sin(2 * np.pi * freq_hz * t) * np.exp(-t * 3.8)
        + 0.32 * np.sin(4 * np.pi * freq_hz * t + 0.15) * np.exp(-t * 6.5)
        + 0.16 * np.sin(6 * np.pi * freq_hz * t) * np.exp(-t * 10.0)
    ) * (1.0 - np.exp(-t * 420.0))
    cn = min(n, int(0.012 * SR))
    ct = np.arange(cn, dtype=np.float64) / SR
    sig[:cn] += sa._bp(rng.standard_normal((cn, 1)), 1400.0, 4400.0, order=2)[:, 0] * np.exp(-ct * 220.0) * 0.25
    return _pan(sig, pan) * 0.72


def synth_hyoshigi(double: bool = False, pan: float = 0.12, seed: int = 31) -> np.ndarray:
    def _one(sd: int, pm: float = 1.0) -> np.ndarray:
        n = int(0.15 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        rng = np.random.default_rng(sd)
        sig = (
            0.55 * np.sin(2 * np.pi * 1340.0 * pm * t) * np.exp(-t * 44.0)
            + 0.42 * np.sin(2 * np.pi * 2180.0 * pm * t) * np.exp(-t * 58.0)
            + 0.24 * np.sin(2 * np.pi * 3420.0 * pm * t) * np.exp(-t * 82.0)
        )
        sig += sa._bp(rng.standard_normal((n, 1)), 1100.0, 4600.0, order=2)[:, 0] * np.exp(-t * 185.0) * 0.45
        return _pan(sig * (1.0 - np.exp(-t * 900.0)), pan)
    if not double:
        return _one(seed, 1.0)
    out = np.zeros((int(0.36 * SR), 2), dtype=np.float64)
    sa._place(out, _one(seed, 0.98), 0.0, gain=0.92)
    sa._place(out, _one(seed + 1, 1.04), 0.14, gain=1.0)
    return out


def synth_taiko(pitch_hz: float = 82.0, dur_s: float = 0.58, accent: float = 1.0, seed: int = 41) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    f_drop = pitch_hz + (pitch_hz * 1.6) * np.exp(-t * 20.0)
    ph = np.cumsum(f_drop / SR)
    body = 0.80 * np.sin(2 * np.pi * ph) * np.exp(-t * 5.2) + 0.34 * np.sin(2 * np.pi * f_drop * 1.58 * t) * np.exp(-t * 10.0)
    skin = sa._bp(rng.standard_normal((n, 1)), 280.0, 1750.0, order=2)[:, 0] * np.exp(-t * 50.0) * 0.48
    sig = np.tanh((body + skin) * 1.25) * (1.0 - np.exp(-t * 480.0)) * accent
    return np.column_stack([sig, sig * 0.97])


def synth_tsuzumi(dur_s: float = 0.28, pan: float = -0.10, seed: int = 53) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    f_t = 255.0 + 165.0 * (1.0 - np.exp(-t * 22.0))
    ph = np.cumsum(f_t / SR)
    sig = 0.72 * np.sin(2 * np.pi * ph) * np.exp(-t * 11.0) + 0.28 * np.sin(4 * np.pi * ph) * np.exp(-t * 18.0)
    sig += sa._bp(rng.standard_normal((n, 1)), 600.0, 2600.0, order=2)[:, 0] * np.exp(-t * 95.0) * 0.36
    return _pan(sig * (1.0 - np.exp(-t * 600.0)), pan) * 0.92


def synth_kira_kira(notes_hz: list[float], step_s: float = 0.042, tail_s: float = 0.72) -> np.ndarray:
    out = np.zeros((int(round((step_s * len(notes_hz) + tail_s) * SR)), 2), dtype=np.float64)
    for i, f in enumerate(notes_hz):
        ln = int(round(tail_s * SR))
        t = np.arange(ln, dtype=np.float64) / SR
        tone = (0.55 * np.sin(2 * np.pi * f * t) * np.exp(-t * 4.6) + 0.26 * np.sin(4 * np.pi * f * t) * np.exp(-t * 8.0)) * (1.0 - np.exp(-t * 320.0))
        sa._place(out, _pan(tone, -0.5 + 1.0 * (i / max(1, len(notes_hz) - 1))), i * step_s, gain=0.58)
    return out


def synth_furin(dur_s: float = 1.15, seed: int = 61) -> np.ndarray:
    out = np.zeros((int(round(dur_s * SR)), 2), dtype=np.float64)
    for ts, f0, pan in [(0.0, 2349.32, -0.32), (0.15, 2959.96, 0.28), (0.33, 3520.00, -0.15)]:
        ln = int(0.60 * SR)
        t = np.arange(ln, dtype=np.float64) / SR
        bell = (0.50 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 6.2) + 0.22 * np.sin(2 * np.pi * f0 * 1.58 * t) * np.exp(-t * 10.0)) * (1.0 - np.exp(-t * 400.0))
        sa._place(out, _pan(bell, pan), ts, gain=0.26)
    return out


def synth_temple_gong(dur_s: float = 2.0) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    l_ch, r_ch = np.zeros(n), np.zeros(n)
    for idx, (f, dec, amp) in enumerate([(146.83, 1.5, 0.52), (220.8, 2.0, 0.38), (311.13, 2.4, 0.32), (468.5, 3.2, 0.24), (718.0, 4.5, 0.16), (1185.0, 6.4, 0.10)]):
        beat = 1.0 + 0.18 * np.sin(2 * np.pi * (3.2 + idx * 0.7) * t)
        l_ch += amp * beat * np.sin(2 * np.pi * f * t) * np.exp(-t * dec)
        r_ch += amp * beat * np.sin(2 * np.pi * f * 1.004 * t + 0.4) * np.exp(-t * dec)
    return np.tanh(np.column_stack([l_ch, r_ch]) * 1.3) * (1.0 - np.exp(-t * 280.0))[:, None] * 0.85


def cue_comical_pu_toot(dur_s: float = 0.42, seed: int = 15) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    u = t / dur_s
    rng = np.random.default_rng(seed)
    f_t = 215.0 + 58.0 * np.sin(2 * np.pi * 21.0 * t) * np.exp(-u * 2.4) - 65.0 * u
    ph = np.cumsum(np.maximum(85.0, f_t) / SR)
    buzz = sa._bp(np.column_stack([np.tanh(np.sin(2 * np.pi * ph) * 1.6)] * 2), 260.0, 1550.0, order=3)
    env = (np.sin(np.pi * np.clip(u, 0, 1)) ** 0.5) * np.exp(-u * 1.4)
    puff = sa._bp(rng.standard_normal((n, 2)), 420.0, 1900.0, order=2) * np.exp(-u * 5.0)[:, None] * 0.36
    return buzz * env[:, None] * 0.88 + puff


def cue_sniff(dur_s: float = 0.19, pitch: float = 1.0, seed: int = 21) -> np.ndarray:
    n = int(round(dur_s * SR))
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    air = sa._bp(rng.standard_normal((n, 2)), 620.0 * pitch, min(4200.0, 2400.0 * pitch), order=3)
    return air * (np.sin(np.pi * np.clip(t / dur_s, 0, 1)) ** 1.15)[:, None] * 0.52


def cue_bubble_pops(dur_s: float = 1.50, seed: int = 32) -> np.ndarray:
    out = np.zeros((int(round(dur_s * SR)), 2), dtype=np.float64)
    rng = np.random.default_rng(seed)
    for i, ts in enumerate([0.06, 0.24, 0.42, 0.62, 0.82, 1.02, 1.24]):
        pn = int(0.08 * SR)
        pt = np.arange(pn, dtype=np.float64) / SR
        f0 = 380.0 + (i % 4) * 140.0 + float(rng.uniform(-20, 20))
        sig = np.sin(2 * np.pi * np.cumsum((f0 + 620.0 * (1.0 - np.exp(-pt * 40.0))) / SR)) * np.exp(-pt * 32.0) * 0.38
        sa._place(out, _pan(sig, -0.4 + 0.8 * (i / 6.0)), ts, gain=0.75)
    return out


def build_epic_anime_op_score() -> np.ndarray:
    """Compose 15.000s original Epic Anime OP x Japanese Comedy-Science score matched to OP DNA."""
    n = int(round(DURATION_S * SR))
    bed = np.zeros((n, 2), dtype=np.float64)

    # ==================================================================
    # 1. 0.00 - 1.40s (ぷっ Sneaky Hook): Tight shamisen/piano pizzicato + pu! toot + hyoshigi
    # ==================================================================
    sa._place(bed, cue_comical_pu_toot(dur_s=0.40, seed=15), 0.06, gain=0.92)
    sa._place(bed, synth_kick(punch=0.72, seed=101), 0.00, gain=0.72)
    sa._place(bed, synth_kick(punch=0.65, seed=102), 0.77, gain=0.65)
    sa._place(bed, synth_hyoshigi(double=False, pan=0.20, seed=110), 0.52, gain=0.78)
    for idx, (ts, f, pan) in enumerate([(0.02, N["D4"], -0.25), (0.26, N["E4"], 0.22), (0.50, N["G4"], -0.20), (0.74, N["A4"], 0.24), (0.98, N["G4"], -0.18)]):
        sa._place(bed, synth_shamisen(f, dur_s=0.22, bachi=0.45, pan=pan, seed=120 + idx), ts, gain=0.65)
        sa._place(bed, synth_anime_piano(f, dur_s=0.24, pan=-pan, seed=130 + idx), ts, gain=0.48)
        sa._place(bed, synth_driving_bass(f * 0.25, dur_s=0.22, grit=1.3), ts, gain=0.58)
    sa._place(bed, cue_sniff(dur_s=0.19, pitch=1.0, seed=21), 1.15, gain=0.68)

    # ==================================================================
    # 2. 1.40 - 2.79s (キラッ Shoujo Bliss): Upward kira-kira + euphoric Odo shinko (IVmaj7-V7-iii7-vi7)
    # ==================================================================
    sa._place(bed, synth_kira_kira([N["D5"], N["E5"], N["G5"], N["A5"], N["B5"], N["D6"], N["E6"], N["G6"]], step_s=0.04, tail_s=0.75), 1.38, gain=0.90)
    sa._place(bed, synth_furin(dur_s=1.15, seed=210), 1.52, gain=0.75)
    # Odo shinko chords in D Major: Gmaj7 (1.40) -> A7 (1.78) -> F#m7 (2.16) -> Bm7 (2.50)
    odo_bliss = [
        (1.40, N["G2"], [N["G3"], N["B3"], N["D4"], N["F#4"]], 0.42),
        (1.78, N["A2"], [N["A3"], N["C#4"], N["E4"], N["G4"]], 0.42),
        (2.16, N["F#2"], [N["F#3"], N["A3"], N["C#4"], N["E4"]], 0.38),
        (2.50, N["B2"], [N["B3"], N["D4"], N["F#4"], N["A4"]], 0.32),
    ]
    for idx, (ts, bass_f, ch, d) in enumerate(odo_bliss):
        sa._place(bed, synth_driving_bass(bass_f, dur_s=d, grit=1.4), ts, gain=0.76)
        sa._place(bed, synth_epic_strings(ch, dur_s=d + 0.12, staccato=False), ts, gain=0.72)
        for j, nf in enumerate(ch):
            sa._place(bed, synth_anime_piano(nf * 2.0, dur_s=0.38, pan=-0.3 + 0.2 * j, seed=230 + idx * 5 + j), ts + j * 0.045, gain=0.58)
    # Mini OP tom/snare fill into 2.79s petal burst cut!
    for k, (ts, pt) in enumerate([(2.54, 155.0), (2.62, 125.0), (2.70, 98.0)]):
        sa._place(bed, synth_taiko(pitch_hz=pt, dur_s=0.16, accent=0.82, seed=260 + k), ts, gain=0.72)
    sa._place(bed, synth_snare(accent=0.88, seed=265), 2.73, gain=0.78)

    # ==================================================================
    # 3. 2.79 - 4.42s (Petal burst cut): Crash + driving 156 BPM Cells-at-Work x Anime OP groove
    # ==================================================================
    sa._place(bed, synth_crash(dur_s=1.25, seed=300), 2.79, gain=0.85)
    sa._place(bed, synth_hyoshigi(double=False, pan=0.15, seed=301), 2.79, gain=0.84)
    sa._place(bed, cue_bubble_pops(dur_s=1.50, seed=32), 2.86, gain=0.68)

    # Driving 156 BPM rock-anime drums + 8th bass + bouncy koto/piano Odo motif (2.79 - 4.40s)
    t_cur = 2.79
    step_i = 0
    bass_seq = [N["G2"], N["G2"], N["A2"], N["A2"], N["F#2"], N["F#2"], N["B2"], N["A2"]]
    mel_seq = [N["D5"], N["E5"], N["G5"], N["A5"], N["F#5"], N["E5"], N["D5"], N["B4"]]
    while t_cur < 4.38:
        if step_i % 2 == 0:
            sa._place(bed, synth_kick(punch=0.92, seed=310 + step_i), t_cur, gain=0.82)
        else:
            sa._place(bed, synth_snare(accent=0.82, seed=320 + step_i), t_cur, gain=0.74)
        sa._place(bed, synth_hihat(open_hat=(step_i % 4 == 3), pan=0.22, seed=330 + step_i), t_cur, gain=0.68)
        sa._place(bed, synth_hihat(open_hat=False, pan=0.22, seed=340 + step_i), t_cur + SIXTEENTH, gain=0.45)
        bf = bass_seq[step_i % len(bass_seq)]
        sa._place(bed, synth_driving_bass(bf, dur_s=EIGHTH * 0.95, grit=1.6), t_cur, gain=0.82)
        mf = mel_seq[step_i % len(mel_seq)]
        sa._place(bed, synth_koto(mf, dur_s=0.30, pan=-0.25 if step_i % 2 == 0 else 0.25, seed=350 + step_i), t_cur, gain=0.66)
        sa._place(bed, synth_anime_piano(mf, dur_s=0.26, pan=0.20 if step_i % 2 == 0 else -0.20, seed=360 + step_i), t_cur, gain=0.52)
        t_cur += EIGHTH
        step_i += 1

    # ==================================================================
    # 4. 4.42 - 6.00s (ビビッ <1% Sulfur): Shamisen bachi slap + staccato strings + tight snare/taiko build
    # ==================================================================
    sa._place(bed, synth_shamisen(N["D5"], dur_s=0.42, bend_semi=2.0, bachi=0.85, pan=0.0, seed=400), 4.42, gain=0.92)
    sa._place(bed, synth_taiko(pitch_hz=96.0, dur_s=0.36, accent=0.90, seed=405), 4.42, gain=0.84)
    sa._place(bed, synth_kira_kira([N["A5"], N["D6"], N["E6"]], step_s=0.032, tail_s=0.50), 4.44, gain=0.65)

    stacc_chords = [
        [N["G4"], N["B4"], N["D5"]],
        [N["A4"], N["C#5"], N["E5"]],
        [N["B4"], N["D5"], N["F#5"]],
        [N["A4"], N["E5"], N["A5"]],
    ]
    t_cur = 4.60
    si = 0
    while t_cur < 5.92:
        ch = stacc_chords[(si // 2) % len(stacc_chords)]
        sa._place(bed, synth_epic_strings(ch, dur_s=0.18, staccato=True), t_cur, gain=0.76)
        sa._place(bed, synth_driving_bass(ch[0] * 0.25, dur_s=0.16, grit=1.65), t_cur, gain=0.78)
        if si % 2 == 0:
            sa._place(bed, synth_kick(punch=0.88, seed=420 + si), t_cur, gain=0.78)
        else:
            sa._place(bed, synth_snare(accent=0.76 + 0.03 * si, seed=430 + si), t_cur, gain=0.74)
        if t_cur >= 5.50:
            sa._place(bed, synth_taiko(pitch_hz=110.0 + si * 4.0, dur_s=0.16, accent=0.75, seed=440 + si), t_cur + SIXTEENTH, gain=0.68)
        t_cur += EIGHTH
        si += 1

    # ==================================================================
    # 5. 6.00 - 9.42s (Shutter flash -> ふわ〜): Hyoshigi snap + soaring half-time anime piano/koto + furin
    # ==================================================================
    sa._place(bed, synth_hyoshigi(double=False, pan=-0.12, seed=500), 6.00, gain=0.92)
    sa._place(bed, synth_crash(dur_s=1.10, seed=501), 6.00, gain=0.55)
    sa._place(bed, synth_furin(dur_s=1.20, seed=510), 6.22, gain=0.72)
    sa._place(bed, synth_furin(dur_s=1.20, seed=511), 7.88, gain=0.76)

    # Half-time Odo shinko soaring progression (6.00 - 9.36s): Gmaj7 -> A7 -> F#m7 -> Bm7
    ht_chords = [
        (6.00, N["G2"], [N["G3"], N["B3"], N["D4"], N["F#4"]], 0.85),
        (6.85, N["A2"], [N["A3"], N["C#4"], N["E4"], N["G4"]], 0.85),
        (7.70, N["F#2"], [N["F#3"], N["A3"], N["C#4"], N["E4"]], 0.85),
        (8.55, N["B2"], [N["B3"], N["D4"], N["F#4"], N["A4"]], 0.82),
    ]
    for idx, (ts, bf, ch, d) in enumerate(ht_chords):
        sa._place(bed, synth_driving_bass(bf, dur_s=d, grit=1.25), ts, gain=0.74)
        sa._place(bed, synth_epic_strings(ch, dur_s=d + 0.15, staccato=False), ts, gain=0.68)
        sa._place(bed, synth_kick(punch=0.78, seed=520 + idx), ts, gain=0.72)
        sa._place(bed, synth_snare(accent=0.62, seed=530 + idx), ts + BEAT, gain=0.58)
    soaring_mel = [
        (6.06, N["D5"], 0.58), (6.46, N["E5"], 0.45), (6.86, N["F#5"], 0.58), (7.28, N["E5"], 0.45),
        (7.70, N["D5"], 0.58), (8.12, N["B4"], 0.45), (8.55, N["D5"], 0.55), (8.96, N["A5"], 0.45),
    ]
    for idx, (ts, f, d) in enumerate(soaring_mel):
        pan = -0.22 if idx % 2 == 0 else 0.22
        sa._place(bed, synth_anime_piano(f, dur_s=d, pan=pan, seed=540 + idx), ts, gain=0.74)
        sa._place(bed, synth_koto(f, dur_s=d + 0.15, pan=-pan, seed=560 + idx), ts, gain=0.64)

    # ==================================================================
    # 6. 9.42 - 10.58s (ドキッ Friend's fart whip-in): Tsuzumi PON! + heartbeat taiko + Sawano riser -> 2f suck
    # ==================================================================
    sa._place(bed, synth_tsuzumi(dur_s=0.28, pan=-0.12, seed=600), 9.42, gain=1.02)
    sa._place(bed, synth_taiko(pitch_hz=76.0, dur_s=0.36, accent=0.88, seed=605), 9.66, gain=0.84)
    sa._place(bed, synth_taiko(pitch_hz=82.0, dur_s=0.34, accent=0.92, seed=606), 10.04, gain=0.88)
    sa._place(bed, cue_sniff(dur_s=0.18, pitch=1.22, seed=66), 10.26, gain=0.72)
    sa._place(bed, synth_sawano_riser(dur_s=1.06, seed=610), 9.44, gain=0.82)

    # Abrupt Hirajoshi / In scale shamisen climb (D4 -> Eb4 -> G4 -> A4 -> Bb4)
    for idx, (ts, f, bend) in enumerate([(9.48, N["D4"], 1.0), (9.70, N["Eb4"], 0.0), (9.90, N["G4"], 0.0), (10.10, N["A4"], 1.0), (10.28, N["Bb4"], 1.5)]):
        sa._place(bed, synth_shamisen(f, dur_s=0.24, bend_semi=bend, bachi=0.62, pan=-0.2 + 0.1 * idx, seed=620 + idx), ts, gain=0.76)

    # Tight 2f (0.08s) breath suck right before the Sawano Drop at 10.58s
    i0, i1 = int(10.50 * SR), int(10.58 * SR)
    bed[i0:i1] *= 0.24

    # ==================================================================
    # 7. 10.58 - 13.50s (ガーン!! SAWANO DROP): Full-band Epic Anime OP drop (+4 dB punch, ZERO Western siren!)
    # ==================================================================
    sa._place(bed, synth_temple_gong(dur_s=2.10), 10.58, gain=0.95)
    sa._place(bed, synth_taiko(pitch_hz=72.0, dur_s=0.78, accent=1.10, seed=700), 10.58, gain=1.00)
    sa._place(bed, synth_crash(dur_s=1.45, seed=701), 10.58, gain=0.95)

    # Massive Sawano Brass + String + Bass chord slams (Epic Minor / Hirajoshi: Dm -> Bb -> Eb/C -> A7b9)
    drop_chords = [
        (10.58, N["D2"], [N["D3"], N["A3"], N["D4"], N["F4"], N["A4"]], 0.74),
        (11.34, N["Bb2"] * 0.5, [N["Bb3"] * 0.5, N["F3"], N["Bb3"], N["D4"], N["G4"]], 0.74),
        (12.10, N["Eb2"], [N["Eb3"], N["G3"], N["Bb3"], N["D4"], N["G4"]], 0.72),
        (12.82, N["A2"] * 0.5, [N["A3"] * 0.5, N["E3"], N["A3"], N["Bb3"], N["Eb4"]], 0.66),
    ]
    for idx, (ts, bf, ch, d) in enumerate(drop_chords):
        sa._place(bed, synth_sawano_brass_stab(ch, dur_s=d), ts, gain=0.96)
        sa._place(bed, synth_epic_strings([f * 2.0 for f in ch[:3]], dur_s=d, staccato=False), ts, gain=0.72)
        sa._place(bed, synth_driving_bass(bf, dur_s=d, grit=1.85), ts, gain=0.95)

    # Frantic 156 BPM full-band rock/anime drums + panicked Hirajoshi shamisen run + hyoshigi accents
    panic_notes = [N["D5"], N["Eb5"], N["D5"], N["Bb4"], N["A4"], N["G4"], N["Eb4"], N["D4"]]
    t_cur = 10.58
    di = 0
    while t_cur < 13.42:
        if di % 2 == 0:
            sa._place(bed, synth_kick(punch=1.05, seed=710 + di), t_cur, gain=0.92)
        else:
            sa._place(bed, synth_snare(accent=0.98, seed=720 + di), t_cur, gain=0.88)
        sa._place(bed, synth_hihat(open_hat=(di % 2 == 1), pan=0.25, seed=730 + di), t_cur, gain=0.72)
        sa._place(bed, synth_shamisen(panic_notes[di % len(panic_notes)], dur_s=0.19, bend_semi=-1.0 if di % 4 == 0 else 0.0, bachi=0.68, pan=-0.32 if di % 2 == 0 else 0.32, seed=740 + di), t_cur, gain=0.72)
        if di > 0 and di % 3 == 0:
            sa._place(bed, synth_hyoshigi(double=False, pan=0.25 if di % 2 == 0 else -0.25, seed=760 + di), t_cur, gain=0.76)
        t_cur += EIGHTH
        di += 1

    # ==================================================================
    # 8. 13.50 - 15.00s (Match-cut loop): Crisp hyoshigi double-clack + resolving Yo/Odo turnaround -> 0.00s
    # ==================================================================
    sa._place(bed, synth_hyoshigi(double=True, pan=0.05, seed=800), 13.50, gain=0.95)
    sa._place(bed, synth_kick(punch=0.80, seed=801), 13.50, gain=0.75)
    sa._place(bed, synth_driving_bass(N["A2"], dur_s=0.72, grit=1.35), 13.50, gain=0.72)
    sa._place(bed, synth_driving_bass(N["D2"], dur_s=0.72, grit=1.35), 14.22, gain=0.72)
    turnaround = [
        (13.66, N["A4"], 0.45), (13.85, N["B4"], 0.45), (14.04, N["D5"], 0.50),
        (14.24, N["A4"], 0.45), (14.44, N["G4"], 0.45), (14.64, N["E4"], 0.40), (14.82, N["D4"], 0.25),
    ]
    for idx, (ts, f, d) in enumerate(turnaround):
        pan = -0.22 if idx % 2 == 0 else 0.22
        sa._place(bed, synth_koto(f, dur_s=d, pan=pan, seed=820 + idx), ts, gain=0.74)
        sa._place(bed, synth_anime_piano(f, dur_s=d, pan=-pan, seed=840 + idx), ts, gain=0.58)
    sa._place(bed, synth_furin(dur_s=0.95, seed=860), 13.85, gain=0.52)

    # Dynamic arc matched to measured Sawano OP DNA (+3.9 dB drop jump -> LRA 1.6-2.2 LU!)
    def _env_seg(t0: float, t1: float, gain: float) -> None:
        a, b = int(round(t0 * SR)), int(round(t1 * SR))
        bed[a:b] *= gain

    _env_seg(0.00, 1.38, 0.80)   # sneaky tiptoe hook
    _env_seg(6.00, 9.40, 0.78)   # soaring calm half-time (creates room for the drop!)
    _env_seg(9.40, 10.50, 0.88)  # rising Sawano tension
    _env_seg(10.58, 13.50, 1.22) # EXPLOSIVE SAWANO DROP (LRA 1.8-2.3 LU!)
    _env_seg(13.50, 15.00, 0.84) # clean match-cut resolve

    # Keep subtle harmonic bed floor (zero < -35 dB silence dips > 0.20s anywhere)
    return sa.ensure_bed_floor(bed, floor_db=-26.0, base_hz=N["D2"], seed=55)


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
    parser = argparse.ArgumentParser(description="Build & master Ep 05 v4.1 Epic Anime OP x Japanese score.")
    parser.add_argument("--out", default=str(ROOT / "tmp" / "ep05_audio" / "ep05_final_mix.wav"))
    parser.add_argument("--mid-lift-db", type=float, default=-2.5)
    parser.add_argument("--sub-trim-db", type=float, default=2.5)
    parser.add_argument("--target-lufs", type=float, default=-14.0)
    parser.add_argument("--target-lra", type=float, default=2.4)
    parser.add_argument("--tp-db", type=float, default=-1.5)
    parser.add_argument("--synth-only", action="store_true", help="Build score without Flow raw MP4 foley")
    args = parser.parse_args()

    out_mix = Path(args.out)
    work = out_mix.parent
    work.mkdir(parents=True, exist_ok=True)
    raw = ROOT / "assets" / "flow_raw"

    bed = build_epic_anime_op_score()
    synth_wav = work / "ep05_synth_bed.wav"
    sf.write(str(synth_wav), sa.soft_limit(bed), SR, subtype="PCM_16")

    # Subtle speed-matched Flow native foley underneath the Epic Anime OP score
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
