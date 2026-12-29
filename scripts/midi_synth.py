#!/usr/bin/env python3
"""FluidSynth CLI + GM SoundFont MIDI-to-WAV renderer with v4.2 Studio Polish Chain.

Upgrades over v4.1:
  - Disables dry/metallic built-in FluidSynth reverb/chorus by default.
  - Generates a deterministic stereo studio plate/hall Impulse Response (zero downloads).
  - Applies FFmpeg de-box EQ + `afir` convolution reverb + gentle stereo widening +
    analog soft-saturation (`tanh`) warmth glue so scores sound like anime OSTs, not GM games.
"""

from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT = Path(__file__).resolve().parent.parent


def find_fluidsynth() -> Path:
    """Locate portable tools/fluidsynth/**/fluidsynth.exe or system fluidsynth on PATH."""
    local_root = ROOT / "tools" / "fluidsynth"
    if local_root.is_dir():
        for exe in sorted(local_root.rglob("fluidsynth.exe")):
            if exe.is_file():
                return exe
        for exe in sorted(local_root.rglob("fluidsynth")):
            if exe.is_file():
                return exe
    which = shutil.which("fluidsynth")
    if which:
        return Path(which)
    raise FileNotFoundError(
        "FluidSynth CLI not found. Install portable Windows x64 FluidSynth into tools/fluidsynth/ or onto PATH."
    )


def find_soundfont(preferred: Path | None = None) -> Path:
    """Locate an installed .sf2/.sf3 SoundFont under tools/audio/soundfonts/."""
    if preferred is not None and preferred.is_file():
        return preferred
    sf_dir = ROOT / "tools" / "audio" / "soundfonts"
    if sf_dir.is_dir():
        for name in ("MuseScore_General.sf2", "FluidR3_GM.sf2", "GeneralUser_GS.sf2", "GeneralUser GS v1.471.sf2"):
            cand = sf_dir / name
            if cand.is_file():
                return cand
        for ext in ("*.sf2", "*.sf3"):
            hits = sorted(sf_dir.glob(ext))
            if hits:
                return hits[0]
    raise FileNotFoundError(
        f"No .sf2/.sf3 SoundFont found in {sf_dir}. Download a free MIT/royalty-free GM SoundFont first."
    )


def generate_studio_ir_wav(
    out_wav: Path,
    sr: int = 48000,
    rt60_s: float = 0.92,
    tail_lp_hz: float = 4800.0,
    seed: int = 4202,
) -> Path:
    """Generate a warm deterministic stereo studio plate/hall Impulse Response (zero downloads)."""
    dur_s = max(0.35, min(2.2, rt60_s * 1.25))
    n = int(round(dur_s * sr))
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(seed)

    # Decorrelated stereo velvet-ish noise with smooth exponential decay
    decay = np.exp(-6.91 * t / max(0.25, rt60_s))
    ir_l = rng.standard_normal(n) * decay
    ir_r = rng.standard_normal(n) * decay

    # Subtle attack ramp (pre-delay feel = 14ms) so direct dry transients punch cleanly
    pd = int(0.014 * sr)
    ramp = int(0.012 * sr)
    env = np.ones(n, dtype=np.float64)
    env[:pd] = 0.0
    env[pd : pd + ramp] = np.linspace(0.0, 1.0, ramp)
    ir_l *= env
    ir_r *= env

    # Early studio reflections (clean asymmetric taps for stereo width)
    for delay_ms, gain_l, gain_r in (
        (17, 0.42, 0.14),
        (29, 0.16, 0.38),
        (43, 0.28, 0.12),
        (61, 0.12, 0.26),
        (83, 0.19, 0.15),
    ):
        idx = int(delay_ms * 0.001 * sr)
        if idx < n:
            ir_l[idx] += gain_l
            ir_r[idx] += gain_r

    # Filter tail warm (HP 160Hz to avoid muddy low-end boom, LP tail_lp_hz to avoid metallic fizz)
    nyq = sr * 0.5
    ir = np.column_stack([ir_l, ir_r])
    ir = sosfilt(butter(2, 160.0 / nyq, btype="high", output="sos"), ir, axis=0)
    ir = sosfilt(butter(3, min(0.92, tail_lp_hz / nyq), btype="low", output="sos"), ir, axis=0)

    # Normalize RMS energy safely for FFmpeg `afir`
    rms = float(np.sqrt(np.mean(ir ** 2))) + 1e-9
    ir = np.clip(ir * (0.14 / rms), -0.95, 0.95)
    sf.write(str(out_wav), ir.astype(np.float32), sr, subtype="PCM_16")
    return out_wav


def polish_fluidsynth_wav(
    in_wav: Path,
    out_wav: Path,
    sr: int = 48000,
    wet_mix: float = 0.24,
    rt60_s: float = 0.92,
    extrastereo_m: float = 1.28,
    drive: float = 1.12,
) -> Path:
    """Apply v4.2 anime OST studio polish: de-box EQ + convolution reverb + stereo widen + warm tanh glue."""
    if not shutil.which("ffmpeg"):
        out_wav.write_bytes(in_wav.read_bytes())
        print("WARN: ffmpeg missing — skipping FluidSynth studio polish chain.")
        return out_wav

    with tempfile.TemporaryDirectory(prefix="fspol_") as td:
        ir_path = generate_studio_ir_wav(Path(td) / "studio_ir.wav", sr=sr, rt60_s=rt60_s)
        conv_wav = Path(td) / "conv.wav"
        lavfi = (
            f"[0:a]highpass=f=42:poles=2,"
            f"equalizer=f=110:t=q:w=0.8:g=1.2,"
            f"equalizer=f=260:t=q:w=1.1:g=-2.5,"
            f"equalizer=f=3200:t=q:w=0.9:g=1.8,"
            f"treble=g=1.2:f=8500,"
            f"extrastereo=m={extrastereo_m:.2f}[dry];"
            f"[dry]asplit=2[sig][for_rev];"
            f"[for_rev][1:a]afir=dry=0:wet=1[rev];"
            f"[rev]highpass=f=180,lowpass=f=4800[revf];"
            f"[sig][revf]amix=inputs=2:weights='1 {wet_mix:.2f}':normalize=0[mix];"
            f"[mix]alimiter=limit=0.95:level=false,aresample={sr},aformat=channel_layouts=stereo[aout]"
        )
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(in_wav), "-i", str(ir_path),
            "-filter_complex", lavfi,
            "-map", "[aout]", "-ar", str(sr), "-ac", "2", "-c:a", "pcm_s16le",
            str(conv_wav),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if res.returncode != 0 or not conv_wav.is_file():
            raise RuntimeError(f"FluidSynth studio polish failed: {res.stderr.strip()}")

        # Subtle analog warmth glue via tanh soft-saturation blend
        data, read_sr = sf.read(str(conv_wav), always_2d=True)
        arr = data.astype(np.float64)
        warm = np.tanh(arr * drive) / math.tanh(drive)
        blended = arr * 0.65 + warm * 0.35
        pk = float(np.max(np.abs(blended))) + 1e-9
        if pk > 0.92:
            blended *= 0.92 / pk
        out_wav.parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out_wav), blended.astype(np.float32), read_sr, subtype="PCM_16")
    return out_wav


def render_midi_to_wav(
    midi_path: Path | str,
    out_wav: Path | str,
    sr: int = 48000,
    gain: float = 0.85,
    soundfont: Path | str | None = None,
    reverb: bool = False,
    chorus: bool = False,
    polish: bool = True,
    wet_mix: float = 0.24,
) -> Path:
    """Render multi-track MIDI to stereo PCM WAV using FluidSynth CLI (+ v4.2 studio polish by default)."""
    midi_p = Path(midi_path)
    out_p = Path(out_wav)
    if not midi_p.is_file():
        raise FileNotFoundError(f"MIDI file not found: {midi_p}")
    out_p.parent.mkdir(parents=True, exist_ok=True)

    fs_exe = find_fluidsynth()
    sf_path = find_soundfont(Path(soundfont) if soundfont else None)

    with tempfile.TemporaryDirectory(prefix="fsraw_") as td:
        target = Path(td) / "fs_dry.wav" if polish else out_p
        cmd = [
            str(fs_exe),
            "-n", "-i", "-q",
            "-T", "wav",
            "-F", str(target),
            "-r", str(sr),
            "-g", f"{gain:.2f}",
            "-R", "1" if reverb else "0",
            "-C", "1" if chorus else "0",
            str(sf_path),
            str(midi_p),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
        if res.returncode != 0 or not target.is_file() or target.stat().st_size == 0:
            raise RuntimeError(
                f"FluidSynth render failed (rc={res.returncode}):\nSTDOUT: {res.stdout.strip()}\nSTDERR: {res.stderr.strip()}"
            )
        if polish:
            polish_fluidsynth_wav(target, out_p, sr=sr, wet_mix=wet_mix)

    tag = "POLISHED" if polish else "DRY"
    print(f"OK  MIDI_SYNTH[{tag}]: {out_p.name} ({out_p.stat().st_size:,} bytes, sf={sf_path.name}, sr={sr}Hz)")
    return out_p
