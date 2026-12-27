#!/usr/bin/env python3
"""Generate crisp, tactile 16-bit mono 48kHz 16-bit PCM WAV SFX into assets/sfx/."""

from __future__ import annotations

import math
import random
import struct
import sys
import wave
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

SAMPLE_RATE = 48000
ROOT = Path(__file__).resolve().parent.parent
SFX_DIR = ROOT / "assets" / "sfx"


def clamp(v: float) -> float:
    return max(-1.0, min(1.0, v))


def apply_fade(samples: list[float], fade_ms: float = 3.0) -> list[float]:
    n = len(samples)
    fade_n = min(int(SAMPLE_RATE * (fade_ms / 1000.0)), n // 2)
    if fade_n <= 0:
        return samples
    out = list(samples)
    for i in range(fade_n):
        g = i / fade_n
        out[i] *= g
        out[n - 1 - i] *= g
    return out


def write_wav(path: Path, samples: list[float]) -> None:
    faded = apply_fade(samples, fade_ms=3.0)
    peak = max((abs(s) for s in faded), default=1.0)
    scale = 0.88 / peak if peak > 0.88 else 1.0
    pcm = bytearray()
    for s in faded:
        val = int(clamp(s * scale) * 32767)
        pcm.extend(struct.pack("<h", val))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(pcm))


def sq(phase: float, duty: float = 0.5) -> float:
    return 1.0 if (phase % 1.0) < duty else -1.0


def tri(phase: float) -> float:
    p = phase % 1.0
    return 4.0 * p - 1.0 if p < 0.5 else 3.0 - 4.0 * p


def gen_hit() -> list[float]:
    dur = 0.18
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(101)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 170.0 * math.exp(-t * 24.0) + 46.0
        ph += freq / SAMPLE_RATE
        env = math.exp(-t * 18.0)
        noise = rng.uniform(-1.0, 1.0) * math.exp(-t * 48.0)
        out.append((0.78 * math.sin(2.0 * math.pi * ph) + 0.38 * noise) * env)
    return out


def gen_slam() -> list[float]:
    """Heavy arcade thud (140Hz -> 38Hz pitch drop + punchy transient)."""
    dur = 0.28
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(202)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 38.0 + 102.0 * math.exp(-t * 22.0)
        ph += freq / SAMPLE_RATE
        env = math.exp(-t * 11.5)
        sub = math.sin(2.0 * math.pi * ph) * 0.85 + tri(ph * 2.0) * 0.18
        transient = rng.uniform(-1.0, 1.0) * math.exp(-t * 65.0) * 0.65
        out.append((sub + transient) * env)
    return out


def _gen_pop(dur: float, f_start: float, f_end: float) -> list[float]:
    """Short, pleasant ASMR water-drop/bubble pixel pop (55-80ms, clean sine/triangle)."""
    n = int(SAMPLE_RATE * dur)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        u = t / dur
        freq = f_start + (f_end - f_start) * (u ** 1.4)
        ph += freq / SAMPLE_RATE
        env = math.sin(math.pi * u) * math.exp(-t * 18.0)
        out.append((0.78 * math.sin(2.0 * math.pi * ph) + 0.22 * tri(ph)) * env)
    return out


def gen_pop_low() -> list[float]:
    return _gen_pop(0.075, 210.0, 420.0)


def gen_pop_mid() -> list[float]:
    return _gen_pop(0.065, 290.0, 560.0)


def gen_pop_high() -> list[float]:
    return _gen_pop(0.058, 360.0, 690.0)


def gen_lock_snap() -> list[float]:
    """Tight mechanical click-clack for shield lock-in."""
    dur = 0.14
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(818)
    out, ph1, ph2 = [], 0.0, 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        s = 0.0
        # First click (0.00-0.04s)
        if t < 0.045:
            ph1 += (950.0 * math.exp(-t * 45.0) + 260.0) / SAMPLE_RATE
            e1 = math.exp(-t * 85.0)
            s += (0.55 * sq(ph1, 0.25) + 0.45 * rng.uniform(-1.0, 1.0)) * e1
        # Second heavier clack (0.045-0.14s)
        if t >= 0.045:
            dt = t - 0.045
            ph2 += (520.0 * math.exp(-dt * 38.0) + 140.0) / SAMPLE_RATE
            e2 = math.exp(-dt * 48.0)
            s += (0.65 * tri(ph2) + 0.35 * sq(ph2, 0.2) + 0.25 * rng.uniform(-1.0, 1.0) * math.exp(-dt * 90.0)) * e2
        out.append(s)
    return out


def gen_crack() -> list[float]:
    """Short dry brittle snap for shield cracks."""
    dur = 0.095
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(909)
    out = []
    hp = 0.0
    prev = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        raw = rng.uniform(-1.0, 1.0)
        hp = 0.82 * (hp + raw - prev)
        prev = raw
        e1 = math.exp(-t * 95.0)
        e2 = math.exp(-max(0.0, t - 0.022) * 110.0) if t >= 0.022 else 0.0
        out.append(hp * (e1 + 0.65 * e2))
    return out


def gen_shatter_boom() -> list[float]:
    """Layered crisp pixel glass shatter + deep sub-bass boom (180Hz -> 36Hz, 450ms)."""
    dur = 0.45
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(707)
    out = []
    sub_ph = 0.0
    glass_freqs = [1680.0, 2240.0, 2980.0, 3820.0]
    g_ph = [0.0] * len(glass_freqs)
    hp = 0.0
    prev = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        sub_f = 36.0 + 144.0 * math.exp(-t * 14.0)
        sub_ph += sub_f / SAMPLE_RATE
        boom = math.sin(2.0 * math.pi * sub_ph) * math.exp(-t * 6.5) * 0.82

        raw = rng.uniform(-1.0, 1.0)
        hp = 0.85 * (hp + raw - prev)
        prev = raw
        crisp = hp * math.exp(-t * 15.0) * 0.55

        spark = 0.0
        for j, f in enumerate(glass_freqs):
            g_ph[j] += (f * (1.0 - 0.14 * t)) / SAMPLE_RATE
            spark += math.sin(2.0 * math.pi * g_ph[j]) * 0.14
        spark *= math.exp(-t * 11.0)

        out.append(boom + crisp + spark)
    return out


def gen_power_down() -> list[float]:
    """Classic 8-bit descending power-off synth (660Hz -> 85Hz stepped glide, 750ms)."""
    dur = 0.75
    n = int(SAMPLE_RATE * dur)
    out, ph = [], 0.0
    steps = 16
    for i in range(n):
        t = i / SAMPLE_RATE
        u = t / dur
        step_u = math.floor(u * steps) / steps
        freq = 660.0 * ((85.0 / 660.0) ** step_u)
        ph += freq / SAMPLE_RATE
        env = (1.0 - 0.85 * (u ** 1.3))
        sig = 0.55 * sq(ph, 0.25) + 0.45 * tri(ph * 0.5)
        out.append(sig * env)
    return out


def gen_warning_beep() -> list[float]:
    dur = 0.22
    n = int(SAMPLE_RATE * dur)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        gate = 1.0 if (t < 0.08 or (0.12 <= t < 0.20)) else 0.0
        ph += 740.0 / SAMPLE_RATE
        out.append(0.55 * tri(ph) * gate)
    return out


def gen_tick() -> list[float]:
    dur = 0.05
    n = int(SAMPLE_RATE * dur)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        ph += (1400.0 * math.exp(-t * 35.0) + 480.0) / SAMPLE_RATE
        out.append(0.65 * tri(ph) * math.exp(-t * 68.0))
    return out


def gen_whoosh() -> list[float]:
    dur = 0.30
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(303)
    out, lp = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        u = t / dur
        env = math.sin(math.pi * u) ** 1.4
        alpha = 0.04 + 0.32 * math.sin(math.pi * u)
        lp = lp + alpha * (rng.uniform(-1.0, 1.0) - lp)
        out.append(lp * env * 1.05)
    return out


def gen_level_clear() -> list[float]:
    notes = [523.25, 659.25, 783.99, 1046.50]
    step = 0.085
    dur = step * len(notes) + 0.16
    n = int(SAMPLE_RATE * dur)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        idx = min(int(t / step), len(notes) - 1)
        local_t = t - idx * step
        ph += notes[idx] / SAMPLE_RATE
        env = math.exp(-local_t * (5.5 if idx == len(notes) - 1 else 12.0))
        out.append((0.55 * sq(ph, 0.5) + 0.35 * tri(ph * 2.0)) * env)
    return out


def gen_bubble_pop() -> list[float]:
    return gen_pop_mid()


def gen_zap() -> list[float]:
    dur = 0.18
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(404)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 1450.0 * math.exp(-t * 16.0) + 190.0 + 70.0 * math.sin(2.0 * math.pi * 60.0 * t)
        ph += freq / SAMPLE_RATE
        env = math.exp(-t * 12.0)
        out.append((0.58 * sq(ph, 0.2) + 0.22 * rng.uniform(-1.0, 1.0)) * env)
    return out


def gen_munch() -> list[float]:
    dur = 0.22
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(505)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        crunch_env = 0.0
        for c in (0.0, 0.10):
            dt = t - c
            if 0.0 <= dt < 0.09:
                crunch_env = max(crunch_env, math.exp(-dt * 36.0))
        ph += (260.0 - 100.0 * (t / dur)) / SAMPLE_RATE
        out.append((0.55 * rng.uniform(-1.0, 1.0) + 0.45 * tri(ph)) * crunch_env)
    return out


def gen_stitch() -> list[float]:
    return gen_lock_snap()


def gen_squish() -> list[float]:
    return gen_pop_low()


def gen_gulp() -> list[float]:
    dur = 0.20
    n = int(SAMPLE_RATE * dur)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        u = t / dur
        freq = 190.0 + 260.0 * math.sin(math.pi * u)
        ph += freq / SAMPLE_RATE
        env = math.sin(math.pi * u)
        out.append(0.75 * math.sin(2.0 * math.pi * ph) * env)
    return out


def gen_shatter() -> list[float]:
    return gen_shatter_boom()


def gen_gulp_zap() -> list[float]:
    """Tight gulp + crisp electric crackle."""
    dur = 0.34
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(414)
    out, ph = [], 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        s = 0.0
        if t < 0.16:
            u = t / 0.16
            ph += (180.0 + 240.0 * math.sin(math.pi * u)) / SAMPLE_RATE
            s += 0.65 * math.sin(2.0 * math.pi * ph) * math.sin(math.pi * u)
        if t >= 0.12:
            dt = t - 0.12
            zf = 1500.0 * math.exp(-dt * 18.0) + 220.0
            ph += zf / SAMPLE_RATE
            s += (0.55 * sq(ph, 0.2) + 0.35 * rng.uniform(-1.0, 1.0)) * math.exp(-dt * 14.0)
        out.append(s)
    return out


def gen_whoosh_xray() -> list[float]:
    """Clean high-tech X-Ray sweep."""
    dur = 0.32
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(313)
    out, lp, ph = [], 0.0, 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        u = t / dur
        env = math.sin(math.pi * u) ** 1.3
        alpha = 0.06 + 0.36 * u
        lp = lp + alpha * (rng.uniform(-1.0, 1.0) - lp)
        ph += (320.0 + 960.0 * u) / SAMPLE_RATE
        out.append((0.75 * lp + 0.25 * math.sin(2.0 * math.pi * ph)) * env)
    return out


def gen_pop_soft() -> list[float]:
    """Subtle short 55ms bubble pop (clean sine, never shrill)."""
    return _gen_pop(0.055, 240.0, 480.0)


def gen_split_swipe() -> list[float]:
    """Crisp anime split-screen horizontal slice."""
    dur = 0.20
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(515)
    out, hp, prev, ph = [], 0.0, 0.0, 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        u = t / dur
        raw = rng.uniform(-1.0, 1.0)
        hp = 0.80 * (hp + raw - prev)
        prev = raw
        ph += (980.0 - 520.0 * u) / SAMPLE_RATE
        env = math.sin(math.pi * u) * math.exp(-t * 8.0)
        out.append((0.65 * hp + 0.35 * tri(ph)) * env)
    return out


def gen_crack_heavy() -> list[float]:
    """Heavy dry structural crack snap."""
    dur = 0.16
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(919)
    out, hp, prev, ph = [], 0.0, 0.0, 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        raw = rng.uniform(-1.0, 1.0)
        hp = 0.84 * (hp + raw - prev)
        prev = raw
        ph += (260.0 * math.exp(-t * 32.0) + 70.0) / SAMPLE_RATE
        e = math.exp(-t * 55.0) + (0.75 * math.exp(-(t - 0.035) * 65.0) if t >= 0.035 else 0.0)
        out.append((0.65 * hp + 0.55 * math.sin(2.0 * math.pi * ph)) * e)
    return out


def gen_desk_thud() -> list[float]:
    """Heavy muted wooden desk impact (zero cheesy slide-whistle)."""
    dur = 0.32
    n = int(SAMPLE_RATE * dur)
    rng = random.Random(616)
    out, lp, ph = [], 0.0, 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        freq = 38.0 + 92.0 * math.exp(-t * 24.0)
        ph += freq / SAMPLE_RATE
        lp = lp + 0.12 * (rng.uniform(-1.0, 1.0) - lp)
        env = math.exp(-t * 11.0)
        out.append((0.88 * math.sin(2.0 * math.pi * ph) + 0.45 * lp * math.exp(-t * 28.0)) * env)
    return out


GENERATORS = {
    "hit.wav": gen_hit,
    "slam.wav": gen_slam,
    "gulp_zap.wav": gen_gulp_zap,
    "whoosh_xray.wav": gen_whoosh_xray,
    "pop_soft.wav": gen_pop_soft,
    "split_swipe.wav": gen_split_swipe,
    "crack_heavy.wav": gen_crack_heavy,
    "desk_thud.wav": gen_desk_thud,
    "pop_low.wav": gen_pop_low,
    "pop_mid.wav": gen_pop_mid,
    "pop_high.wav": gen_pop_high,
    "lock_snap.wav": gen_lock_snap,
    "crack.wav": gen_crack,
    "shatter_boom.wav": gen_shatter_boom,
    "power_down.wav": gen_power_down,
    "warning_beep.wav": gen_warning_beep,
    "tick.wav": gen_tick,
    "whoosh.wav": gen_whoosh,
    "level_clear.wav": gen_level_clear,
    "bubble_pop.wav": gen_bubble_pop,
    "zap.wav": gen_zap,
    "munch.wav": gen_munch,
    "stitch.wav": gen_stitch,
    "squish.wav": gen_squish,
    "gulp.wav": gen_gulp,
    "shatter.wav": gen_shatter,
}


def main() -> int:
    SFX_DIR.mkdir(parents=True, exist_ok=True)
    for name, fn in GENERATORS.items():
        path = SFX_DIR / name
        samples = fn()
        write_wav(path, samples)
        print(f"OK  {path.relative_to(ROOT)} ({len(samples)} samples @ {SAMPLE_RATE} Hz)")
    print(f"Generated {len(GENERATORS)} SFX WAV files in {SFX_DIR.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
