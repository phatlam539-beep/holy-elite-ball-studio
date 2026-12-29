#!/usr/bin/env python3
"""DNA-synced CC0 anime SFX loader & procedural fallback engine (v4.2).

Reads `sfx_cue_map` from 04_brain/anime_edit_dna.json, loads verified CC0 1.0 WAVs
from assets/sfx/anime_cc0/ (falling back deterministically to numpy synthesis if any
file is absent), and aligns audio transients to 24fps edit cuts (0f or -1f lead).
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent
DNA_PATH = ROOT / "04_brain" / "anime_edit_dna.json"
SR = 48000

_DNA_CACHE: dict | None = None
_WAV_CACHE: dict[str, np.ndarray] = {}


def load_dna() -> dict:
    global _DNA_CACHE
    if _DNA_CACHE is None:
        _DNA_CACHE = json.loads(DNA_PATH.read_text(encoding="utf-8"))
    return _DNA_CACHE


def _bp(sig: np.ndarray, lo_hz: float, hi_hz: float, order: int = 2) -> np.ndarray:
    nyq = SR * 0.5
    lo = max(1e-4, lo_hz / nyq)
    hi = min(0.95, max(lo + 1e-3, hi_hz / nyq))
    return sosfilt(butter(order, [lo, hi], btype="band", output="sos"), sig)


def _pan_stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    p = float(np.clip(pan, -1.0, 1.0))
    return np.column_stack([mono * math.sqrt(0.5 * (1.0 - p)), mono * math.sqrt(0.5 * (1.0 + p))])


def _fallback_synth(key: str, seed: int = 77) -> np.ndarray:
    """Deterministic procedural fallback if a CC0 WAV file is missing."""
    rng = np.random.default_rng(seed + sum(ord(c) for c in key))
    k = key.lower()
    if k in ("don", "punch", "impact"):
        n = int(0.42 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        f = 42.0 + 165.0 * np.exp(-t * 20.0)
        sig = np.sin(2 * np.pi * np.cumsum(f / SR)) * np.exp(-t * 7.5) * 0.85
        sig += _bp(rng.standard_normal(n), 220, 2600) * np.exp(-t * 36.0) * 0.45
        return sig
    if k in ("gaan", "jan", "sting"):
        n = int(1.1 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        freqs = (146.8, 220.0, 311.1, 440.0, 622.3) if k == "gaan" else (293.7, 440.0, 587.3)
        sig = sum(np.sin(2 * np.pi * fr * t) * np.exp(-t * (2.6 + i * 0.4)) / (i + 1.2) for i, fr in enumerate(freqs))
        sig += _bp(rng.standard_normal(n), 500, 3600) * np.exp(-t * 18.0) * 0.25
        return sig
    if k in ("kiran", "sparkle"):
        n = int(0.75 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        sig = np.zeros(n, dtype=np.float64)
        for i, fr in enumerate((1318.5, 1760.0, 2349.3, 3136.0)):
            i0 = int(i * 0.045 * SR)
            lt = t[: n - i0]
            sig[i0:] += np.sin(2 * np.pi * fr * lt) * np.exp(-lt * 6.5) * 0.26
        return sig
    if k in ("whoosh", "slash"):
        n = int(0.32 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        u = t / 0.32
        hi = _bp(rng.standard_normal(n), 520.0 if k == "whoosh" else 1100.0, 4600.0)
        return hi * (np.sin(np.pi * np.clip(u, 0, 1)) ** 1.3) * 0.72
    if k in ("hyoshigi",):
        n = int(0.18 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        sig = (
            0.55 * np.sin(2 * np.pi * 1360.0 * t) * np.exp(-t * 44.0)
            + 0.42 * np.sin(2 * np.pi * 2210.0 * t) * np.exp(-t * 62.0)
        )
        return sig + _bp(rng.standard_normal(n), 1400, 4600) * np.exp(-t * 140.0) * 0.35
    if k in ("shatter",):
        n = int(0.45 * SR)
        t = np.arange(n, dtype=np.float64) / SR
        return _bp(rng.standard_normal(n), 1200, 6500) * np.exp(-t * 11.0) * 0.75
    # Default plop/pop
    n = int(0.12 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f = 240.0 + 460.0 * (1.0 - np.exp(-t * 36.0))
    return np.sin(2 * np.pi * np.cumsum(f / SR)) * np.exp(-t * 24.0) * 0.75


def _read_mono_48k(wav_path: Path) -> np.ndarray:
    cache_key = str(wav_path.resolve())
    if cache_key in _WAV_CACHE:
        return _WAV_CACHE[cache_key]
    data, sr = sf.read(str(wav_path), always_2d=True)
    mono = np.mean(data.astype(np.float64), axis=1)
    if sr != SR:
        gcd = math.gcd(SR, sr)
        mono = resample_poly(mono, SR // gcd, sr // gcd)
    peak = float(np.max(np.abs(mono))) if mono.size else 1.0
    if peak > 1e-6:
        mono = (mono / peak) * 0.88
    _WAV_CACHE[cache_key] = mono
    return mono


def load_sfx_clip(key: str, pan: float = 0.0) -> tuple[np.ndarray, int, str]:
    """Return (stereo_48k_float64, offset_frames, source_tag) for a DNA sfx_cue_map key."""
    dna = load_dna()
    cmap = dna.get("sfx_cue_map", {})
    spec = cmap.get(key.lower(), {})
    offset_frames = int(spec.get("offset_frames", 0))

    primary_rel = spec.get("wav")
    layer_rel = spec.get("layer_wav")
    used_src = "fallback"

    if primary_rel and (ROOT / primary_rel).is_file():
        mono = _read_mono_48k(ROOT / primary_rel).copy()
        used_src = f"cc0:{Path(primary_rel).name}"
    else:
        mono = _fallback_synth(key)

    if layer_rel and (ROOT / layer_rel).is_file():
        layer = _read_mono_48k(ROOT / layer_rel)
        out_len = max(mono.shape[0], layer.shape[0])
        mixed = np.zeros(out_len, dtype=np.float64)
        mixed[: mono.shape[0]] += mono * 0.78
        mixed[: layer.shape[0]] += layer * 0.56
        mono = mixed
        used_src += f"+{Path(layer_rel).name}"

    peak = float(np.max(np.abs(mono))) if mono.size else 1.0
    if peak > 0.92:
        mono = (mono / peak) * 0.92
    return _pan_stereo(mono, pan), offset_frames, used_src


def place_anime_sfx(
    buf: np.ndarray,
    key: str,
    t_cut_s: float,
    fps: int = 24,
    gain_db: float | None = None,
    pan: float = 0.0,
) -> str:
    """Place a DNA-synced CC0 anime SFX relative to cut time `t_cut_s` (honoring offset_frames)."""
    dna = load_dna()
    spec = dna.get("sfx_cue_map", {}).get(key.lower(), {})
    stereo, offset_frames, src_tag = load_sfx_clip(key, pan=pan)
    g_db = float(spec.get("gain_db", -2.0)) if gain_db is None else float(gain_db)
    gain = 10.0 ** (g_db / 20.0)
    t_place = max(0.0, float(t_cut_s) + offset_frames / max(1, fps))
    i0 = int(round(t_place * SR))
    if i0 < buf.shape[0]:
        n = min(stereo.shape[0], buf.shape[0] - i0)
        buf[i0 : i0 + n] += stereo[:n] * gain
    return src_tag


def list_sfx_status() -> list[dict]:
    dna = load_dna()
    rows = []
    for key, spec in dna.get("sfx_cue_map", {}).items():
        w = ROOT / spec.get("wav", "")
        lw = ROOT / spec["layer_wav"] if spec.get("layer_wav") else None
        rows.append({
            "key": key,
            "jp": spec.get("jp", ""),
            "offset_frames": spec.get("offset_frames", 0),
            "primary_ok": w.is_file(),
            "layer_ok": lw.is_file() if lw else None,
        })
    return rows


if __name__ == "__main__":
    for r in list_sfx_status():
        print(f"{r['key']:10s} {r['jp']:8s} off={r['offset_frames']:+d}f  primary={r['primary_ok']}  layer={r['layer_ok']}")
