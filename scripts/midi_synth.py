#!/usr/bin/env python3
"""Reusable FluidSynth CLI + GM SoundFont MIDI-to-WAV renderer (zero DLL bindings)."""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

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


def render_midi_to_wav(
    midi_path: Path | str,
    out_wav: Path | str,
    sr: int = 48000,
    gain: float = 0.85,
    soundfont: Path | str | None = None,
    reverb: bool = True,
    chorus: bool = False,
) -> Path:
    """Render a multi-track MIDI file to stereo PCM WAV using FluidSynth CLI."""
    midi_p = Path(midi_path)
    out_p = Path(out_wav)
    if not midi_p.is_file():
        raise FileNotFoundError(f"MIDI file not found: {midi_p}")
    out_p.parent.mkdir(parents=True, exist_ok=True)

    fs_exe = find_fluidsynth()
    sf_path = find_soundfont(Path(soundfont) if soundfont else None)

    cmd = [
        str(fs_exe),
        "-n",
        "-i",
        "-q",
        "-T", "wav",
        "-F", str(out_p),
        "-r", str(sr),
        "-g", f"{gain:.2f}",
        "-R", "1" if reverb else "0",
        "-C", "1" if chorus else "0",
        str(sf_path),
        str(midi_p),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False)
    if res.returncode != 0 or not out_p.is_file() or out_p.stat().st_size == 0:
        raise RuntimeError(
            f"FluidSynth render failed (rc={res.returncode}):\nSTDOUT: {res.stdout.strip()}\nSTDERR: {res.stderr.strip()}"
        )
    print(f"OK  MIDI_SYNTH: {out_p.name} ({out_p.stat().st_size:,} bytes, sf={sf_path.name}, sr={sr}Hz)")
    return out_p
