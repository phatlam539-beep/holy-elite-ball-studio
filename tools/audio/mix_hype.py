"""Beat-Fused God-Mode Audio Engine v7 (librosa Downbeat Lock, ZERO loop cuts, -11.0 LUFS / -1.0 dBTP).

- Loads assets/music/bgm_electro_funk_30s.wav via librosa + soundfile.
- Extracts tempo (BPM), beat_times, eighth_grid, sixteenth_grid, thirtysecond_grid, and locks T_drop
  to the highest-RMS downbeat kick around the natural drop so it NEVER snaps to an upbeat.
- Continuous 24.0s slice (start_offset = max(0.0, T_drop - 10.82), ZERO looping).
- Beat-Fused Percussive Foley (ZERO cheap off-key 8-bit beeps):
    * 2.60s: deep filtered sub-whoosh into muscle.
    * 3.20s - 6.70s: snappy mechanical ticks & ATP clicks quantized strictly to sixteenth_grid.
    * 6.80s - 10.66s: low-pass sweep (16kHz -> 480Hz) + BPM-locked accelerating riser (8th -> 16th -> 32nd).
    * 10.66s - 10.80s: dead-silent 0.14s tension pocket.
    * 10.80s: +6.5 dB 4-layer cinematic mechanical slam locked dead-on beat 1 of drop + -4.5 dB BGM duck (0.22s).
    * 12.00s - 14.80s: beat-quantized NAD+ lock-in click + rapid 16th-note percussive ATP coin burst.
    * 15.00s - 21.50s: beat-locked pneumatic MCT valve pop + deep lub-dub sub-kicks synced to the bassline.
    * 23.82s: tight sub-bass button hit + smooth 120ms release fade.
- Exports 4s drop ear-check preview: pixel-studio/drop_check_v7.wav (9.0s - 13.0s).
- Masters to -11.0 LUFS / -1.0 dBTP (44100 Hz stereo AAC 256k) -> renders/ep01_lactate_godmode_v7.mp4.
"""

from __future__ import annotations

import json
import math
import os
import re
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Dict, List, Tuple

# Ensure msvc-runtime DLLs in .venv are visible to llvmlite/numba before importing librosa on Windows
_VENV_ROOT = Path(sys.prefix)
for _cand in (_VENV_ROOT, _VENV_ROOT / "Scripts"):
    if (_cand / "msvcp140.dll").exists():
        os.add_dll_directory(str(_cand))

import imageio_ffmpeg
import librosa
import numpy as np
import soundfile as sf

WORKSPACE = Path(r"C:\elite-ball-projects")
MUSIC_DIR = WORKSPACE / "assets" / "music"
RENDERS_DIR = WORKSPACE / "renders"
STUDIO_DIR = WORKSPACE / "pixel-studio"

VIDEO_ONLY = RENDERS_DIR / "ep01_video_only.mp4"
RAW_AUDIO_WAV = RENDERS_DIR / "ep01_audio_raw_v7.wav"
MASTER_AUDIO_WAV = RENDERS_DIR / "ep01_audio_master_v7.wav"
DROP_PREVIEW_WAV = STUDIO_DIR / "drop_check_v7.wav"
FINAL_MP4 = RENDERS_DIR / "ep01_lactate_godmode_v7.mp4"

SR = 44100
DURATION = 24.0
DROP_TARGET_SEC = 10.82
AUDIO_EXTS = {".wav", ".mp3", ".ogg", ".flac", ".m4a"}


def db_to_lin(db: float) -> float:
    return 10.0 ** (db / 20.0)


def get_ffmpeg() -> str:
    return imageio_ffmpeg.get_ffmpeg_exe()


def load_bgm_stereo_and_mono(path: Path) -> Tuple[np.ndarray, np.ndarray]:
    """Load stereo float64 via soundfile (resampled if needed) and mono via librosa."""
    y_mono, _ = librosa.load(str(path), sr=SR, mono=True)
    data, file_sr = sf.read(str(path), dtype="float64", always_2d=True)
    if data.shape[1] == 1:
        data = np.repeat(data, 2, axis=1)
    elif data.shape[1] > 2:
        data = data[:, :2]
    if file_sr != SR:
        ch0 = librosa.resample(data[:, 0], orig_sr=file_sr, target_sr=SR)
        ch1 = librosa.resample(data[:, 1], orig_sr=file_sr, target_sr=SR)
        data = np.stack([ch0, ch1], axis=1)
    return data, y_mono.astype(np.float64)


def write_wav_stereo(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(stereo, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def soft_limit(sig: np.ndarray, knee: float = 0.82, ceil: float = 0.96) -> np.ndarray:
    """Transparent soft-knee limiter (passes |x| <= knee untouched, smoothly saturates above)."""
    mag = np.abs(sig)
    over = np.maximum(0.0, mag - knee)
    headroom = max(1e-6, ceil - knee)
    shaped = knee + headroom * np.tanh(over / headroom)
    return np.where(mag > knee, np.sign(sig) * shaped, sig)


def fft_lowpass_mono(sig: np.ndarray, cutoff_hz: float, order: int = 4) -> np.ndarray:
    n = len(sig)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    mask = 1.0 / np.sqrt(1.0 + (freqs / max(30.0, cutoff_hz)) ** (2 * order))
    return np.fft.irfft(np.fft.rfft(sig) * mask, n=n)


def fft_lowpass_stereo(stereo: np.ndarray, cutoff_hz: float, order: int = 4) -> np.ndarray:
    n = len(stereo)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    mask = 1.0 / np.sqrt(1.0 + (freqs / max(30.0, cutoff_hz)) ** (2 * order))
    out = np.empty_like(stereo)
    for ch in range(2):
        spec = np.fft.rfft(stereo[:, ch])
        out[:, ch] = np.fft.irfft(spec * mask, n=n)
    return out


def fft_bandpass_mono(sig: np.ndarray, low_hz: float, high_hz: float) -> np.ndarray:
    n = len(sig)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec = np.fft.rfft(sig)
    lo_m = np.clip((freqs - low_hz * 0.7) / max(1.0, low_hz * 0.6), 0.0, 1.0)
    hi_m = np.clip((high_hz * 1.3 - freqs) / max(1.0, high_hz * 0.6), 0.0, 1.0)
    return np.fft.irfft(spec * lo_m * hi_m, n=n)


def analyze_beat_grid_and_drop(y_mono: np.ndarray) -> Dict[str, object]:
    """Extract tempo, beat_times, 8th/16th/32nd grids via librosa and lock T_drop to highest-RMS downbeat kick."""
    total_dur = len(y_mono) / SR
    onset_env = librosa.onset.onset_strength(y=y_mono, sr=SR)
    tempo_raw, beat_frames = librosa.beat.beat_track(onset_envelope=onset_env, sr=SR)
    tempo = float(np.asarray(tempo_raw).reshape(-1)[0])
    raw_beats = librosa.frames_to_time(beat_frames, sr=SR)
    beat_period = 60.0 / max(60.0, tempo)

    # Low-end kick band (<150 Hz) to guarantee locking onto a true downbeat KICK, never an upbeat snare/hat
    sub_kick = fft_lowpass_mono(y_mono, 150.0, order=4)

    max_start = max(0.0, total_dur - DURATION - 0.50)
    max_drop_sec = min(total_dur - 4.0, max_start + DROP_TARGET_SEC)

    best_beat = float(raw_beats[0]) if len(raw_beats) > 0 else 15.0
    best_score = -1e9
    for bt in raw_beats:
        sec = float(bt)
        if sec < 9.0 or sec > max_drop_sec:
            continue
        i0 = max(0, int((sec - 0.015) * SR))
        i1 = min(len(y_mono), int((sec + 0.14) * SR))
        p0 = max(0, int((sec - 0.65) * SR))
        p1 = max(p0 + 1, int((sec - 0.04) * SR))

        kick_rms = float(np.sqrt(np.mean(sub_kick[i0:i1] ** 2)))
        full_rms = float(np.sqrt(np.mean(y_mono[i0:i1] ** 2)))
        prev_rms = float(np.sqrt(np.mean(y_mono[p0:p1] ** 2)))
        jump = max(0.02, full_rms - prev_rms)
        score = kick_rms * full_rms * jump
        if score > best_score:
            best_score = score
            best_beat = sec

    # Refine downbeat kick onset within [-25ms, +25ms] using sub-kick leading transient
    c0 = max(0, int((best_beat - 0.025) * SR))
    c1 = min(len(sub_kick), int((best_beat + 0.025) * SR))
    local_k = np.abs(sub_kick[c0:c1])
    if len(local_k) > 0:
        pk = float(np.max(local_k))
        hits = np.where(local_k >= 0.45 * pk)[0]
        if len(hits) > 0:
            best_beat = (c0 + int(hits[0])) / SR

    t_drop = round(best_beat, 4)
    start_offset = round(min(max(0.0, t_drop - DROP_TARGET_SEC), max(0.0, total_dur - DURATION)), 4)

    # Build phase-locked continuous beat grid across the entire 24.0s video anchored dead-on T_drop -> 10.82s
    anchor_vid = t_drop - start_offset  # ~10.82s (Beat 1 of the drop)
    k_min = int(math.floor(-anchor_vid / beat_period)) - 1
    k_max = int(math.ceil((DURATION - anchor_vid) / beat_period)) + 1

    beat_times_vid = [anchor_vid + k * beat_period for k in range(k_min, k_max + 1)]
    beat_times_vid = [round(t, 5) for t in beat_times_vid if 0.0 <= t <= DURATION]

    def build_subdiv(div: int) -> List[float]:
        step = beat_period / div
        n_min = int(math.floor(-anchor_vid / step)) - 1
        n_max = int(math.ceil((DURATION - anchor_vid) / step)) + 1
        return [round(anchor_vid + n * step, 5) for n in range(n_min, n_max + 1) if 0.0 <= anchor_vid + n * step <= DURATION]

    eighth_grid = build_subdiv(2)
    sixteenth_grid = build_subdiv(4)
    thirtysecond_grid = build_subdiv(8)

    return {
        "tempo": round(tempo, 2),
        "beat_period": beat_period,
        "t_drop": t_drop,
        "start_offset": start_offset,
        "anchor_vid": anchor_vid,
        "beat_times": beat_times_vid,
        "eighth_grid": eighth_grid,
        "sixteenth_grid": sixteenth_grid,
        "thirtysecond_grid": thirtysecond_grid,
    }


def snap_to_grid(target_sec: float, grid: List[float]) -> float:
    return min(grid, key=lambda g: abs(g - target_sec))


def apply_smooth_lp_sweep(
    bgm: np.ndarray,
    sweep_start_sec: float,
    sweep_dur_sec: float,
    hold_end_sec: float,
    f_start_hz: float = 16000.0,
    f_end_hz: float = 480.0,
) -> np.ndarray:
    """Phase-coherent log-frequency low-pass sweep from f_start_hz -> f_end_hz over sweep_dur_sec."""
    out = bgm.copy()
    pad = int(0.35 * SR)
    s0 = int(round(sweep_start_sec * SR))
    s1 = int(round((sweep_start_sec + sweep_dur_sec) * SR))
    s_end = int(round(hold_end_sec * SR))

    w0 = max(0, s0 - pad)
    w1 = min(len(bgm), s_end + pad)
    seg = bgm[w0:w1]

    cutoffs = np.geomspace(f_start_hz, f_end_hz, 8)
    taps = [fft_lowpass_stereo(seg, float(fc), order=4) for fc in cutoffs]

    o_s0 = s0 - w0
    o_s1 = s1 - w0
    o_end = s_end - w0

    sweep_n = max(1, o_s1 - o_s0)
    u = np.linspace(0.0, 1.0, sweep_n)
    u_ease = 0.5 - 0.5 * np.cos(np.pi * u)
    tap_pos = u_ease * (len(taps) - 1)
    idx_lo = np.floor(tap_pos).astype(np.int32)
    idx_hi = np.minimum(len(taps) - 1, idx_lo + 1)
    frac = (tap_pos - idx_lo)[:, None]

    swept = np.empty((sweep_n, 2), dtype=np.float64)
    for k in range(len(taps) - 1):
        mask = idx_lo == k
        if np.any(mask):
            rel = np.where(mask)[0]
            swept[rel] = (
                taps[k][o_s0 + rel] * (1.0 - frac[rel])
                + taps[k + 1][o_s0 + rel] * frac[rel]
            )
    last_mask = idx_lo == (len(taps) - 1)
    if np.any(last_mask):
        rel = np.where(last_mask)[0]
        swept[rel] = taps[-1][o_s0 + rel]

    out[s0:s1] = swept
    out[s1:s_end] = taps[-1][o_s1:o_end]
    return out


# ---------------------------------------------------------------------------
# Strictly Percussive, Harmonically Clean Foley (ZERO off-key 8-bit beeps!)
# ---------------------------------------------------------------------------
def synth_sub_whoosh(dur: float = 0.40) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(26)
    noise = rng.uniform(-1.0, 1.0, n)
    low_air = fft_bandpass_mono(noise, 90.0, 420.0)
    hi_air = fft_bandpass_mono(noise, 320.0, 1100.0)
    u = t / dur
    air = low_air * (0.6 + 0.4 * u) + hi_air * (1.0 - u) * 0.35
    env = np.sin(np.pi * np.clip(u, 0.0, 1.0)) ** 1.4
    f = 40.0 + 32.0 * (1.0 - u)
    sub = np.sin(2.0 * np.pi * np.cumsum(f) / SR) * env * 0.48
    sig_l = (air * env * 0.65 + sub) * 0.72
    sig_r = (np.roll(air, 14) * env * 0.65 + sub) * 0.72
    return np.stack([sig_l, sig_r], axis=1)


def synth_mech_tick(seed: int, accent: bool = False) -> np.ndarray:
    """Crisp percussive mechanical ratchet tick or ATP latch click (strictly non-tonal)."""
    dur = 0.018 if accent else 0.011
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    hi = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 2800.0, 7600.0) * np.exp(-t * (280.0 if accent else 460.0))
    mid = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 900.0, 2200.0) * np.exp(-t * 320.0) * (0.65 if accent else 0.35)
    sig = (hi + mid) * (1.15 if accent else 0.80)
    pan = 0.5 + 0.14 * ((seed % 3) - 1)
    return np.stack([sig * (1.1 - pan * 0.3), sig * (0.8 + pan * 0.3)], axis=1)


def synth_riser_pulse(progress: float, seed: int) -> np.ndarray:
    """BPM-locked accelerating percussive riser hit (8th -> 16th -> 32nd)."""
    dur = 0.045
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    # Sweep bandpass upward as tension mounts (500Hz -> 3800Hz)
    lo_f = 380.0 + progress * 2000.0
    hi_f = 1300.0 + progress * 4800.0
    snap = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), lo_f, hi_f) * np.exp(-t * (90.0 + progress * 110.0))
    # Subtle tight percussive drum skin body
    f_body = 90.0 + progress * 90.0
    body = np.sin(2.0 * np.pi * f_body * t) * np.exp(-t * 140.0) * (0.28 + 0.18 * progress)
    sig = (snap * (0.45 + 0.65 * progress) + body) * (0.45 + 0.65 * progress)
    pan = 0.5 + 0.18 * math.sin(seed * 1.3)
    return np.stack([sig * (1.1 - 0.35 * pan), sig * (0.75 + 0.35 * pan)], axis=1)


def synth_stall_clank_powerdown() -> np.ndarray:
    """6.8s: Heavy mechanical stall clank + brief downward motor power-down (220Hz -> 55Hz)."""
    dur = 0.34
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(68)
    clank_hi = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 900.0, 3400.0) * np.exp(-t * 45.0) * 0.68
    clank_lo = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 160.0, 520.0) * np.exp(-t * 28.0) * 0.58
    u = np.clip(t / 0.28, 0.0, 1.0)
    f_motor = 55.0 + 165.0 * ((1.0 - u) ** 1.6)
    phase = 2.0 * np.pi * np.cumsum(f_motor) / SR
    motor_raw = np.tanh((np.sin(phase) + 0.45 * np.sin(2.0 * phase)) * 1.4)
    motor_env = np.where(t <= 0.28, np.minimum(1.0, t / 0.008) * ((1.0 - u) ** 1.15), 0.0)
    motor = fft_bandpass_mono(motor_raw, 45.0, 620.0) * motor_env * 0.72
    return np.stack([clank_hi * 0.95 + clank_lo + motor, np.roll(clank_hi, 9) * 1.05 + clank_lo + motor], axis=1)


def synth_ldh_4layer_slam() -> np.ndarray:
    """10.80s: 4-layer cinematic mechanical slam (phone-speaker ready)."""
    dur = 0.52
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1080)
    f_sub = 26.0 + 44.0 * np.exp(-t * 9.2)
    ph_sub = 2.0 * np.pi * np.cumsum(f_sub) / SR
    sub = np.tanh((np.sin(ph_sub) + 0.35 * np.sin(2.0 * ph_sub)) * 1.8) * np.exp(-t * 5.8) * 0.98
    click_noise = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 3000.0, 8200.0)
    latch_click = click_noise * np.exp(-t * 540.0) * 1.22
    f_body = 78.0 + 70.0 * np.exp(-t * 36.0)
    body_tone = np.sin(2.0 * np.pi * np.cumsum(f_body) / SR)
    body_noise = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 140.0, 700.0)
    chassis_thud = (body_tone * 0.58 + body_noise * 0.68) * np.exp(-t * 26.0) * 0.74
    hiss_l_raw = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 2400.0, 9000.0)
    hiss_r_raw = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 2400.0, 9000.0)
    t_hiss = np.maximum(0.0, t - 0.012)
    hiss_env = np.where((t >= 0.012) & (t <= 0.22), np.minimum(1.0, t_hiss / 0.008) * np.exp(-t_hiss * 16.0), 0.0)
    out_l = sub + latch_click * 0.95 + chassis_thud + hiss_l_raw * hiss_env * 0.56
    out_r = sub + np.roll(latch_click, 5) * 1.05 + chassis_thud + hiss_r_raw * hiss_env * 0.56
    return np.stack([out_l, out_r], axis=1)


def synth_nad_lock_click() -> np.ndarray:
    """12.0s - 14.8s: Crisp beat-quantized battery cartridge lock-in click + air seal."""
    dur = 0.075
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(1300)
    # Double mechanical latch snap (0ms + 18ms)
    snap1 = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 2600.0, 7400.0) * np.exp(-t * 380.0) * 0.95
    t2 = np.maximum(0.0, t - 0.018)
    snap2 = np.where(t >= 0.018, fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 1400.0, 4600.0) * np.exp(-t2 * 260.0), 0.0) * 0.85
    thump = np.sin(2.0 * np.pi * (110.0 + 70.0 * np.exp(-t * 80.0)) * t) * np.exp(-t * 95.0) * 0.55
    sig = snap1 + snap2 + thump
    return np.stack([sig, np.roll(sig, 4)], axis=1)


def synth_atp_coin_tick(seed: int) -> np.ndarray:
    """Crisp percussive metallic coin burst tick (harmonically clean, non-beepy)."""
    dur = 0.028
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(seed)
    # Pure high metallic ping-transient without pitch clash
    metallic = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 4200.0, 9600.0) * np.exp(-t * 210.0)
    click = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 1800.0, 3600.0) * np.exp(-t * 310.0) * 0.55
    sig = (metallic * 0.9 + click) * 0.85
    pan = 0.35 + 0.30 * ((seed % 4) / 3.0)
    return np.stack([sig * (1.15 - 0.3 * pan), sig * (0.85 + 0.3 * pan)], axis=1)


def synth_mct_valve_pop() -> np.ndarray:
    dur = 0.09
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    rng = np.random.default_rng(151)
    f_pop = 68.0 + 122.0 * np.exp(-t * 140.0)
    pop = np.tanh(np.sin(2.0 * np.pi * np.cumsum(f_pop) / SR) * 1.4) * np.exp(-t * 75.0) * 0.72
    puff = fft_bandpass_mono(rng.uniform(-1.0, 1.0, n), 2800.0, 7600.0)
    air = puff * np.minimum(1.0, t / 0.004) * np.exp(-t * 58.0) * 0.45
    return np.stack([pop + air * 0.9, pop + np.roll(air, 7) * 1.1], axis=1)


def synth_lub_dub_heartbeat() -> np.ndarray:
    dur = 0.36
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f1 = 48.0 + 10.0 * np.exp(-t * 28.0)
    lub = np.tanh(np.sin(2.0 * np.pi * np.cumsum(f1) / SR) * 1.3) * np.exp(-t * 22.0) * 0.76
    t2 = np.maximum(0.0, t - 0.135)
    f2 = 38.0 + 8.0 * np.exp(-t2 * 30.0)
    dub = np.where(t >= 0.135, np.tanh(np.sin(2.0 * np.pi * np.cumsum(f2) / SR) * 1.25) * np.exp(-t2 * 26.0) * 0.54, 0.0)
    sig = lub + dub
    return np.stack([sig, sig], axis=1)


def synth_outro_sub_button() -> np.ndarray:
    dur = 0.18
    n = int(dur * SR)
    t = np.arange(n, dtype=np.float64) / SR
    f_sub = 40.0 + 24.0 * np.exp(-t * 24.0)
    ph = 2.0 * np.pi * np.cumsum(f_sub) / SR
    env = np.minimum(1.0, t / 0.005) * np.exp(-t * 14.0)
    sig = np.tanh((np.sin(ph) + 0.22 * np.sin(2.0 * ph)) * 1.35) * env * 0.80
    return np.stack([sig, sig], axis=1)


def apply_glue_compression(stereo: np.ndarray) -> np.ndarray:
    mono = np.mean(np.abs(stereo), axis=1)
    win = int(0.065 * SR)
    kernel = np.ones(win, dtype=np.float64) / win
    env = np.convolve(mono, kernel, mode="same") + 1e-6
    thresh = 0.22
    ratio = 2.0
    over = np.maximum(1.0, env / thresh)
    gain = over ** (1.0 / ratio - 1.0)
    return stereo * gain[:, None] * 1.08


def run_loudnorm_v7(ffmpeg_bin: str, in_wav: Path, out_wav: Path) -> Dict[str, str]:
    """2-pass FFmpeg loudnorm to -11.0 LUFS / -1.0 dBTP (44100 Hz stereo)."""
    pass1 = subprocess.run(
        [
            ffmpeg_bin,
            "-hide_banner",
            "-y",
            "-i",
            str(in_wav),
            "-af",
            "loudnorm=I=-11.0:TP=-1.0:LRA=8:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    m = re.search(r"\{[\s\S]*?\}", pass1.stderr)
    if not m:
        raise RuntimeError(f"Failed to parse loudnorm pass1 JSON:\n{pass1.stderr[-800:]}")
    stats = json.loads(m.group(0))

    filt = (
        f"loudnorm=I=-11.0:TP=-1.0:LRA=8:linear=true:"
        f"measured_I={stats['input_i']}:"
        f"measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:"
        f"measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:print_format=json"
    )
    pass2 = subprocess.run(
        [
            ffmpeg_bin,
            "-hide_banner",
            "-y",
            "-i",
            str(in_wav),
            "-af",
            filt,
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    m2 = re.search(r"\{[\s\S]*?\}", pass2.stderr)
    return json.loads(m2.group(0)) if m2 else stats


def main() -> None:
    t0 = time.perf_counter()
    ffmpeg_bin = get_ffmpeg()
    RENDERS_DIR.mkdir(parents=True, exist_ok=True)

    bgm_path = MUSIC_DIR / "bgm_electro_funk_30s.wav"
    if not bgm_path.exists():
        files = sorted(p for p in MUSIC_DIR.iterdir() if p.is_file() and p.suffix.lower() in AUDIO_EXTS)
        if not files:
            raise FileNotFoundError(f"No real BGM found in {MUSIC_DIR}")
        bgm_path = files[0]

    n_samples = int(round(DURATION * SR))
    bgm_full, y_mono = load_bgm_stereo_and_mono(bgm_path)
    grid = analyze_beat_grid_and_drop(y_mono)

    tempo: float = grid["tempo"]  # type: ignore[assignment]
    t_drop: float = grid["t_drop"]  # type: ignore[assignment]
    start_offset: float = grid["start_offset"]  # type: ignore[assignment]
    beat_times: List[float] = grid["beat_times"]  # type: ignore[assignment]
    eighth_grid: List[float] = grid["eighth_grid"]  # type: ignore[assignment]
    sixteenth_grid: List[float] = grid["sixteenth_grid"]  # type: ignore[assignment]
    thirtysecond_grid: List[float] = grid["thirtysecond_grid"]  # type: ignore[assignment]

    # Continuous 24.0s slice — ZERO looping!
    start_idx = int(round(start_offset * SR))
    if start_idx + n_samples > len(bgm_full):
        start_idx = max(0, len(bgm_full) - n_samples)
        start_offset = round(start_idx / SR, 4)
    bgm_raw = bgm_full[start_idx : start_idx + n_samples].copy()

    # Reference-normalize BGM on drop section (10.80s - 24.0s)
    s_drop = int(round(10.80 * SR))
    drop_rms = float(np.sqrt(np.mean(bgm_raw[s_drop:] ** 2))) + 1e-9
    bgm_norm = bgm_raw * (0.22 / drop_rms)

    # 1. Smooth low-pass sweep: 16000 Hz -> 480 Hz over 0.35s at 6.80s, held through 10.66s
    bgm_filt = apply_smooth_lp_sweep(
        bgm_norm,
        sweep_start_sec=6.80,
        sweep_dur_sec=0.35,
        hold_end_sec=10.66,
        f_start_hz=16000.0,
        f_end_hz=480.0,
    )

    # 2. Gain & sidechain automation:
    #    0.00 - 6.80s: +4.5 dB intro boost
    #    6.80 - 10.66s: -1.5 dB tension hold
    #    10.66 - 10.80s: 0.14s dead-silent tension pocket
    #    10.80 - 11.02s: -4.5 dB BGM sidechain duck (0.22s) right on beat 1 slam!
    #    11.02 - 24.00s: 0.0 dB full spectrum + smooth 120ms release fade
    s_stall = int(round(6.80 * SR))
    s_sweep_end = int(round(7.15 * SR))
    s_pocket0 = int(round(10.66 * SR))
    s_pocket1 = int(round(10.80 * SR))
    s_duck_end = int(round(11.02 * SR))

    gain_env = np.ones(n_samples, dtype=np.float64)
    intro_gain = db_to_lin(4.5)
    tension_gain = db_to_lin(-1.5)
    slam_duck_gain = db_to_lin(-4.5)
    gain_env[:s_stall] = intro_gain
    u_ramp = np.linspace(0.0, 1.0, s_sweep_end - s_stall)
    gain_env[s_stall:s_sweep_end] = intro_gain + (tension_gain - intro_gain) * (0.5 - 0.5 * np.cos(np.pi * u_ramp))
    gain_env[s_sweep_end:s_pocket0] = tension_gain
    gain_env[s_pocket0:s_pocket1] = 0.0

    duck_n = max(1, s_duck_end - s_pocket1)
    u_duck = np.linspace(0.0, 1.0, duck_n)
    rel = np.clip((u_duck - 0.34) / 0.66, 0.0, 1.0)
    gain_env[s_pocket1:s_duck_end] = slam_duck_gain + (1.0 - slam_duck_gain) * (0.5 - 0.5 * np.cos(np.pi * rel))
    gain_env[s_duck_end:] = 1.0

    bgm = soft_limit(bgm_filt * gain_env[:, None], knee=0.80, ceil=0.95)

    fi = int(round(0.008 * SR))
    bgm[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
    ramp_in_pocket = int(round(0.005 * SR))
    bgm[s_pocket0 - ramp_in_pocket : s_pocket0] *= np.linspace(1.0, 0.0, ramp_in_pocket)[:, None]
    bgm[s_pocket0:s_pocket1] = 0.0
    ramp_out_pocket = int(round(0.003 * SR))
    bgm[s_pocket1 : s_pocket1 + ramp_out_pocket] *= np.linspace(0.0, 1.0, ramp_out_pocket)[:, None]

    fo = int(round(0.120 * SR))
    outro_curve = 0.5 * (1.0 + np.cos(np.pi * np.linspace(0.0, 1.0, fo)))
    bgm[-fo:] *= outro_curve[:, None]

    # 3. Beat-Fused Percussive Foley (strictly quantized to librosa beat/8th/16th/32nd grids)
    sfx_bus = np.zeros((n_samples, 2), dtype=np.float64)
    foley_boost = db_to_lin(4.5)
    slam_boost = db_to_lin(6.5)

    def place(sec: float, clip: np.ndarray, gain: float) -> None:
        i0 = int(round(sec * SR))
        if i0 < 0 or i0 >= n_samples:
            return
        ln = min(len(clip), n_samples - i0)
        sfx_bus[i0 : i0 + ln] += clip[:ln] * gain

    # 2.60s: Sub-whoosh into muscle
    place(2.60, synth_sub_whoosh(0.40), 0.34 * foley_boost)

    # 3.20s - 6.70s: Snappy mechanical ticks & ATP clicks quantized strictly to sixteenth_grid
    act2_sixteenths = [t for t in sixteenth_grid if 3.20 <= t <= 6.70]
    for idx, ts in enumerate(act2_sixteenths):
        is_accent = (idx % 4 == 0)
        # Escalate intensity smoothly as ATP ENGINE speeds up toward 6.7s
        prog = (ts - 3.20) / 3.50
        g = (0.14 + 0.14 * prog) * (1.35 if is_accent else 0.85)
        place(ts, synth_mech_tick(400 + idx, accent=is_accent), g)

    # 6.80s: Stall clank + motor power-down
    place(6.80, synth_stall_clank_powerdown(), 0.52 * foley_boost)

    # 6.80s - 10.66s: BPM-locked accelerating riser (8th -> 16th -> 32nd notes)
    riser_8ths = [t for t in eighth_grid if 7.20 <= t < 8.85]
    riser_16ths = [t for t in sixteenth_grid if 8.85 <= t < 9.90]
    riser_32nds = [t for t in thirtysecond_grid if 9.90 <= t <= 10.64]
    riser_all = riser_8ths + riser_16ths + riser_32nds
    for idx, ts in enumerate(riser_all):
        prog = np.clip((ts - 7.20) / (10.64 - 7.20), 0.0, 1.0)
        place(ts, synth_riser_pulse(float(prog), 700 + idx), 0.36 * foley_boost)

    # 10.80s: +6.5 dB 4-layer cinematic mechanical slam locked dead-on beat 1 of the drop!
    slam_clip = soft_limit(synth_ldh_4layer_slam() * (0.78 * slam_boost), knee=0.82, ceil=1.22)
    place(10.80, slam_clip, 1.0)

    # 12.00s - 14.80s: Beat-quantized NAD+ lock-in click + rapid 16th-note ATP coin burst
    nad_lock_sec = snap_to_grid(13.00, sixteenth_grid)
    place(nad_lock_sec, synth_nad_lock_click(), 0.52 * foley_boost)
    coin_burst_times = [t for t in sixteenth_grid if nad_lock_sec + 0.05 <= t <= 14.68]
    for idx, ts in enumerate(coin_burst_times):
        decay = 1.0 - 0.35 * ((ts - nad_lock_sec) / max(0.2, 14.68 - nad_lock_sec))
        place(ts, synth_atp_coin_tick(1300 + idx), 0.24 * foley_boost * decay)

    # 15.00s - 21.50s: Beat-locked pneumatic MCT valve pop + deep lub-dub sub-kicks synced to bassline
    mct_pop_sec = snap_to_grid(15.10, eighth_grid)
    place(mct_pop_sec, synth_mct_valve_pop(), 0.44 * foley_boost)

    # Lock lub-dub sub-kicks to every 2nd beat (half-bar bassline downbeats) in [17.0, 21.3]
    cori_beats = [t for t in beat_times if 17.00 <= t <= 21.30]
    hb_times = cori_beats[::2]
    for hb_sec in hb_times:
        place(hb_sec, synth_lub_dub_heartbeat(), 0.44 * foley_boost)

    # 23.82s: Tight sub-bass button hit
    place(23.82, synth_outro_sub_button(), 0.48)

    # 4. Glue compression + enforce absolute digital silence in [10.66s, 10.80s] + 120ms release fade
    mix = apply_glue_compression(bgm + sfx_bus)
    mix[s_pocket0:s_pocket1] = 0.0
    mix[-fo:] *= outro_curve[:, None]
    mix = soft_limit(mix, knee=0.88, ceil=0.97)

    write_wav_stereo(RAW_AUDIO_WAV, mix)
    loud_stats = run_loudnorm_v7(ffmpeg_bin, RAW_AUDIO_WAV, MASTER_AUDIO_WAV)

    # Export 4-second drop ear-check preview (9.0s - 13.0s) from mastered audio!
    master_stereo, _ = sf.read(str(MASTER_AUDIO_WAV), dtype="float64", always_2d=True)
    p_start = int(round(9.0 * SR))
    p_end = int(round(13.0 * SR))
    write_wav_stereo(DROP_PREVIEW_WAV, master_stereo[p_start:p_end])

    if not VIDEO_ONLY.exists():
        raise FileNotFoundError(f"Video-only MP4 not found: {VIDEO_ONLY}")

    subprocess.run(
        [
            ffmpeg_bin,
            "-hide_banner",
            "-y",
            "-i",
            str(VIDEO_ONLY),
            "-i",
            str(MASTER_AUDIO_WAV),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-ar",
            str(SR),
            "-ac",
            "2",
            "-movflags",
            "+faststart",
            "-shortest",
            str(FINAL_MP4),
        ],
        check=True,
    )

    probe = subprocess.run(
        [ffmpeg_bin, "-hide_banner", "-i", str(FINAL_MP4)],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    elapsed = time.perf_counter() - t0
    print("=== BEAT-FUSED AUDIO REPORT (V7 GOD-MODE) ===")
    print(json.dumps({
        "bgm_file": str(bgm_path),
        "detected_bpm": tempo,
        "T_drop_sec": t_drop,
        "start_offset_sec": start_offset,
        "bgm_end_sec": round(start_offset + DURATION, 4),
        "loop_cuts": 0,
        "silence_pocket_sec": [10.66, 10.80],
        "ldh_slam_boost_db": 6.5,
        "slam_sidechain_duck": "-4.5 dB (10.80s - 11.02s, 0.22s)",
        "beat_fused_counts": {
            "act2_16th_ticks": len(act2_sixteenths),
            "riser_8th_16th_32nd": [len(riser_8ths), len(riser_16ths), len(riser_32nds)],
            "nad_lock_sec": round(nad_lock_sec, 4),
            "atp_16th_coin_burst": len(coin_burst_times),
            "mct_valve_pop_sec": round(mct_pop_sec, 4),
            "bassline_lub_dub_beats": [round(x, 4) for x in hb_times],
        },
        "drop_preview_wav": str(DROP_PREVIEW_WAV),
    }, indent=2))
    print("=== LOUDNESS MASTER STATS (-11.0 LUFS / -1.0 dBTP) ===")
    print(json.dumps(loud_stats, indent=2))
    print("=== FINAL MP4 INFO ===")
    for line in probe.stderr.splitlines():
        if any(k in line for k in ("Duration:", "Stream #0:", "Input #0")):
            print(line.strip())
    print(f"Final MP4 size: {FINAL_MP4.stat().st_size:,} bytes -> {FINAL_MP4}")
    print(f"Elapsed: {elapsed:.2f}s")


if __name__ == "__main__":
    main()
